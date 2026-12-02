"""Batch outputs (C3-A): ZIP with manifest.json, multi-page PDF. Standard library only (zipfile, zlib, json).

Input is a complete BatchPlan (labelgen.app.batch): every layout is already validated, so rendering only
starts after ALL products passed. Outputs are built in memory and returned as bytes; nothing is written
to disk (not to output/qr, not next to the product data). Any error (render failure, limit, time limit)
raises and the partly written buffer is discarded: a partial ZIP or PDF is never returned.
C3-B F1: on any failure build_zip closes the ZipFile and then its buffer explicitly (_ZipWriter.discard)
before the original exception propagates unchanged; nothing is left for __del__ / GC to close.

Per label (in plan order):
- PNG / SVG: the existing single-label renderer render(layout, font, fmt), so every file equals the
  single-label download byte for byte.
- PDF: the raster is drawn once and compressed once (render_pdf.pdf_page); the same compressed page is
  used for the single PDF (build_pdf_pages([page]) == build_pdf() == render_pdf(), see tests) and for the
  multi-page PDF. Only compressed data is kept; the raster is released before the next label.

ZIP (reproducible: same plan + options + environment -> same bytes):
- member order: for each label png/<name>.png, svg/<name>.svg, pdf/<name>.pdf (selected formats only),
  then the multi-page PDF (optional), then manifest.json;
- every member has date_time 1980-01-01 00:00:00, create_system 0, external_attr 0o100644 << 16, no comment;
- SVG and manifest.json: ZIP_DEFLATED level 9; PNG and PDF (already compressed): ZIP_STORED;
- names: [A-Za-z0-9._-] only, one folder level, no '..', unique (checked before writing);
- limits: members <= MAX_BATCH_ZIP_MEMBERS (checked before rendering), bytes <= MAX_BATCH_ZIP_BYTES
  (STORED members before they are written, every member right after it is written, both including the
  central directory still to come; the finished ZIP once more),
  multi-page PDF pages <= MAX_BATCH_PDF_PAGES.
manifest.json lists everything except its own SHA256 (it cannot contain itself).
"""

import hashlib
import io
import json
import re
import zipfile
from dataclasses import dataclass

from .batch import BatchPlan, Deadline
from .config import MAX_BATCH_PDF_PAGES, MAX_BATCH_ZIP_BYTES, MAX_BATCH_ZIP_MEMBERS
from .errors import BatchLimitError, InvalidRequestError
from .fonts import LabelFont
from .layout import LabelLayout
from .render import render
from .render_common import RenderError, raster
from .render_pdf import PdfPage, build_pdf_pages, pdf_page

FORMATS = ("png", "svg", "pdf")
ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_FILE_ATTR = 0o100644 << 16  # regular file rw-r--r-- (zipfile would replace 0 by 0o600 << 16)
MANIFEST_NAME = "manifest.json"
MANIFEST_SCHEMA = "fia01-labelgen-batch-manifest"
MANIFEST_VERSION = 1
_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_ZIP_LOCAL_HEADER, _ZIP_CENTRAL_ENTRY, _ZIP_END = 30, 46, 22


@dataclass(frozen=True)
class BundleOptions:
    png: bool = False
    svg: bool = False
    pdf: bool = False
    multipage_pdf: bool = False

    def formats(self) -> tuple[str, ...]:
        return tuple(f for f in FORMATS if getattr(self, f))

    def check(self) -> "BundleOptions":
        for k in ("png", "svg", "pdf", "multipage_pdf"):
            if type(getattr(self, k)) is not bool:
                raise InvalidRequestError(f"option {k} must be true or false")
        if not (self.formats() or self.multipage_pdf):
            raise InvalidRequestError("select at least one output (PNG, SVG, PDF or multi-page PDF)")
        return self


@dataclass(frozen=True)
class ZipBundle:
    data: bytes
    filename: str
    manifest: dict


def _safe(name: str) -> str:
    if not (_NAME_RE.fullmatch(name) and ".." not in name):
        raise InvalidRequestError(f"unsafe output file name: {name!r}")
    return name


def label_filename(layout: LabelLayout, ext: str) -> str:
    """Same name as the single-label download: {T}_{type}_{sn}_{lang}_{dpi}dpi.{ext}."""
    if ext not in FORMATS:
        raise InvalidRequestError(f"format must be one of {FORMATS}")
    return _safe(f"{layout.template_id}_{layout.product_type}_{layout.product_sn}_{layout.lang}_{layout.dpi}dpi.{ext}")


def _stem(plan: BatchPlan) -> str:
    L = plan.layouts[0]
    return f"labels_{L.template_id}_{L.lang}_{L.dpi}dpi_{len(plan.layouts)}items"


def multipage_filename(plan: BatchPlan) -> str:
    return _safe(_stem(plan) + ".pdf")


def zip_filename(plan: BatchPlan) -> str:
    return _safe(f"{_stem(plan)}_{plan.data_sha256[:8]}.zip")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _page(layout: LabelLayout, font: LabelFont) -> PdfPage:
    img = raster(layout, font)
    if img.mode != "L":
        raise RenderError("raster must be 8-bit grayscale")
    page = pdf_page(img.tobytes(), img.width, img.height, layout.dpi)
    del img  # release the raw raster before the next label
    return page


def build_multipage_pdf(plan: BatchPlan, font: LabelFont, *, deadline: Deadline | None = None,
                        max_pages: int = MAX_BATCH_PDF_PAGES) -> tuple[bytes, str]:
    """One page per product in plan order (standalone multi-page PDF download)."""
    if len(plan.layouts) > max_pages:
        raise BatchLimitError(f"a multi-page PDF can have at most {max_pages} pages ({len(plan.layouts)} products)")
    deadline = deadline or Deadline()
    pages = []
    for i, lay in enumerate(plan.layouts):
        deadline.check(f"PDF page {i + 1}/{len(plan.layouts)}")
        pages.append(_page(lay, font))
    deadline.check("multi-page PDF assembly")
    return build_pdf_pages(pages), multipage_filename(plan)


class _ZipWriter:
    """Writes members in order into an in-memory ZIP, enforcing the size limit while writing."""

    def __init__(self, max_bytes: int):
        self.buf = io.BytesIO()
        self.zf = zipfile.ZipFile(self.buf, "w", allowZip64=False)
        self.max_bytes = max_bytes
        self.names: set[str] = set()
        self.central = _ZIP_END  # central directory bytes still to be written at close()
        self._discarded = False

    def add(self, name: str, data: bytes) -> None:
        if name in self.names:
            raise InvalidRequestError(f"duplicate ZIP member {name!r}")
        parts = name.split("/")
        if len(parts) > 2 or any(not p for p in parts) or any(_safe(p) != p for p in parts):
            raise InvalidRequestError(f"unsafe ZIP member name {name!r}")
        deflate = name.endswith((".svg", ".json"))
        entry = _ZIP_CENTRAL_ENTRY + len(name)
        # before writing: a STORED member's size is exact, so a large PNG / PDF is refused before it is copied in;
        # a DEFLATE member (small SVG / manifest) is checked with its real compressed size right after writing.
        stored = 0 if deflate else len(data)
        if self.buf.tell() + _ZIP_LOCAL_HEADER + len(name) + stored + self.central + entry > self.max_bytes:
            raise BatchLimitError(f"the ZIP would exceed {self.max_bytes} bytes (at {name})")
        info = zipfile.ZipInfo(name, date_time=ZIP_DATE_TIME)
        info.create_system = 0
        info.external_attr = ZIP_FILE_ATTR
        info.compress_type = zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED
        self.zf.writestr(info, data, compresslevel=9 if deflate else None)
        self.names.add(name)
        self.central += entry
        if self.buf.tell() + self.central > self.max_bytes:
            raise BatchLimitError(f"the ZIP exceeds {self.max_bytes} bytes (at {name})")

    def close(self) -> bytes:
        self.zf.close()
        data = self.buf.getvalue()  # an independent bytes copy: releasing the buffer below cannot affect it
        self.discard()
        if len(data) > self.max_bytes:
            raise BatchLimitError(f"the ZIP exceeds {self.max_bytes} bytes")
        return data

    def discard(self) -> list[str]:
        """Release the ZipFile first, then the buffer (C3-B F1). Explicit, so nothing is left for __del__ / GC.

        Safe to call more than once (later calls do nothing) and never raises: a failure while closing the
        ZipFile does not stop the buffer from being closed. Returns a description of each cleanup failure so
        the caller can attach it to the original exception (which must not be replaced or hidden)."""
        if self._discarded:
            return []
        self._discarded = True
        problems = []
        try:
            self.zf.close()  # no-op when already closed; on failure zipfile itself drops its file object
        except Exception as e:  # noqa: BLE001 - cleanup must go on; reported to the caller
            problems.append(f"ZIP cleanup: closing the ZipFile failed: {type(e).__name__}: {e}")
            if getattr(self.zf, "fp", None) is not None:
                self.zf.fp = None  # never let ZipFile.__del__ retry on a buffer that is closed next
        try:
            self.buf.close()
        except Exception as e:  # noqa: BLE001
            problems.append(f"ZIP cleanup: closing the buffer failed: {type(e).__name__}: {e}")
        return problems


def _qr_info(lay: LabelLayout) -> dict:
    qr = lay.qr
    return {"version": qr.version, "error": qr.error, "modules": len(qr.matrix), "quiet_zone_modules": qr.border,
            "module_mm": round(qr.module_mm, 4), "module_px": qr.module_px, "size_mm": round(qr.box.w, 4),
            "size_px": qr.size_px}


def build_zip(plan: BatchPlan, font: LabelFont, options: BundleOptions, *, deadline: Deadline | None = None,
              max_bytes: int = MAX_BATCH_ZIP_BYTES, max_members: int = MAX_BATCH_ZIP_MEMBERS,
              max_pages: int = MAX_BATCH_PDF_PAGES) -> ZipBundle:
    options = options.check()
    formats = options.formats()
    n = len(plan.layouts)
    members = n * len(formats) + (1 if options.multipage_pdf else 0) + 1
    if members > max_members:
        raise BatchLimitError(f"the ZIP would have {members} files (limit {max_members})")
    if options.multipage_pdf and n > max_pages:
        raise BatchLimitError(f"a multi-page PDF can have at most {max_pages} pages ({n} products)")
    deadline = deadline or Deadline()
    writer = _ZipWriter(max_bytes)
    try:
        return _write_zip(writer, plan, font, options, formats, members, deadline)
    except BaseException as exc:
        # C3-B F1: close the ZipFile and its buffer now (not later via GC), then re-raise the ORIGINAL
        # exception unchanged; a cleanup failure is only added to it as a note for diagnosis.
        for note in writer.discard():
            exc.add_note(note)
        raise


def _write_zip(writer: _ZipWriter, plan: BatchPlan, font: LabelFont, options: BundleOptions,
               formats: tuple[str, ...], members: int, deadline: Deadline) -> ZipBundle:
    n = len(plan.layouts)
    pages: list[PdfPage] = []
    items = []
    for i, lay in enumerate(plan.layouts):
        deadline.check(f"output of product {i + 1}/{n}")
        files = []
        page = _page(lay, font) if (options.pdf or options.multipage_pdf) else None
        for fmt in formats:
            data = build_pdf_pages([page]) if fmt == "pdf" else render(lay, font, fmt)
            path = f"{fmt}/{label_filename(lay, fmt)}"
            writer.add(path, data)
            files.append({"format": fmt, "path": path, "bytes": len(data), "sha256": _sha(data)})
            del data
        if options.multipage_pdf:
            pages.append(page)
        del page
        items.append({
            "position": i + 1,
            "product_type": lay.product_type,
            "product_sn": lay.product_sn,
            "is_mock_data": lay.is_mock_data,
            "qr_url": lay.qr.url,
            "qr": _qr_info(lay),
            "label": {"width_px": lay.width_px, "height_px": lay.height_px, "field_size_mm": lay.field_size},
            "printed_fields": [f.key for f in lay.fields],
            "omitted_fields": list(lay.omitted_fields),
            "warnings": [{"code": w.code, "message": w.message} for w in lay.warnings],
            "multipage_pdf_page": i + 1 if options.multipage_pdf else None,
            "files": files,
        })
    multipage = None
    if options.multipage_pdf:
        deadline.check("multi-page PDF assembly")
        data = build_pdf_pages(pages)
        pages.clear()
        path = multipage_filename(plan)
        writer.add(path, data)
        multipage = {"path": path, "pages": n, "bytes": len(data), "sha256": _sha(data),
                     "page_order": [{"page": i + 1, "product_type": L.product_type, "product_sn": L.product_sn}
                                    for i, L in enumerate(plan.layouts)]}
        del data
    first = plan.layouts[0]
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "schema_version": MANIFEST_VERSION,
        "generator": "FIA01 V2-C label generator (Demo)",
        "demo_notice": "DEMO - NOT FOR PRODUCTION",
        "data_sha256": plan.data_sha256,
        "font": {"family": plan.font_family, "sha256": plan.font_sha256},
        "settings": {
            "template": {"id": first.template_id, "width_mm": first.width_mm, "height_mm": first.height_mm},
            "dpi": first.dpi,
            "lang": first.lang,
            "fields": list(first.selected_fields),
            "show_na": first.show_na,
            "base_url": first.base_url,
        },
        "outputs": {"png": options.png, "svg": options.svg, "pdf": options.pdf, "multipage_pdf": options.multipage_pdf},
        "count": n,
        "items": items,
        "multipage_pdf": multipage,
        "zip_members": members,
    }
    deadline.check("manifest")
    writer.add(MANIFEST_NAME, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    data = writer.close()
    deadline.check("ZIP close")
    return ZipBundle(data=data, filename=zip_filename(plan), manifest=manifest)
