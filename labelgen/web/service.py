"""Preview / download logic of the Web UI (C2). No layout, QR or rendering code of its own.

- Every request reads the product data again (load_snapshot: V2-B validation, fail-closed) and
  builds the C0 LabelLayout with the accepted templates; images come from the C1 renderers.
- Preview identity: preview_token = HMAC-SHA256(server secret, canonical JSON of
  {settings, data_sha256, font_sha256, layout_sha256}), layout_sha256 = SHA256(repr(LabelLayout)).
  The secret is random per server process, so a token can only come from this server's preview.
- Download: the server rebuilds the layout from the current data with the submitted settings,
  recomputes the token and compares it (constant time). Any change of data, settings, font or
  layout gives a different token -> PREVIEW_STALE (409): the client must preview again.
  A download therefore always equals the last successful preview of exactly these settings.
- 409 reason (only chooses the message; it never allows a download): tokens issued by this process are
  remembered with their data SHA256 (last ISSUED_TOKENS_MAX). Known token: data changed -> data_changed,
  else settings_changed. Unknown token (server restarted, forged, or forgotten): the client's data_sha256
  differs from the current data -> data_changed, else preview_expired.
- QR-only files use tools/gen_qr.make_qr() on the layout's URL with the CLI parameters
  (scale 10, quiet zone 4 modules); nothing is written to disk (gen_qr.generate() is not used).

C3-B batch (uses the accepted C3-A core: batch.plan_batch, bundle.build_zip / build_multipage_pdf):
- One snapshot per request; plan_batch() lays out every product (all-or-nothing, BatchValidationError lists
  every product). Preview images are the real PNG renderer output of each layout.
- batch_token = HMAC-SHA256(batch key, canonical JSON of {"kind": "batch", settings, ordered items,
  data_sha256, font_sha256, [SHA256(repr(layout)) per product]}). The batch key is derived from the process
  secret with a separate label, so a single-label token can never be a batch token and vice versa.
  Any change of products, their order, settings, data, font or any layout gives a different token.
- Packaging options (ZIP formats, multi-page PDF inside the ZIP, ZIP or standalone PDF) change no label, so
  they are not part of the token; every download still rebuilds and re-checks the whole batch first.
- Batch tokens have their own registry (BATCH_TOKENS_MAX) for the 409 reason, same rules as single tokens.
- One Deadline (60 s, monotonic) covers the whole request: layout, preview images or ZIP / PDF output.

C3-C print:
- verify() (single label, before printing): build() + the same token check as download(); returns the SHA256 of the
  PNG rendered again by the accepted renderer, never an image. The client prints its own preview PNG only when the
  SHA256 it computes over those bytes equals both the preview's and this checked png_sha256.
- Batch print uses batch_download(kind "multipage-pdf") unchanged: token check and PDF output come from one snapshot
  and one plan in the same request (no separate batch verify step).
"""

import base64
import hashlib
import hmac
import io
import json
import secrets
import threading
from collections import OrderedDict
from dataclasses import dataclass

from labelgen.app import fields as F
from labelgen.app import i18n as label_i18n
from labelgen.app.batch import BatchPlan, BatchSettings, Deadline, plan_batch
from labelgen.app.bundle import FORMATS as BATCH_FORMATS
from labelgen.app.bundle import BundleOptions, build_multipage_pdf, build_zip
from labelgen.app.config import ALLOWED_DPI, MAX_BATCH_LABELS, LabelGenConfig
from labelgen.app.data import DataSnapshot, load_snapshot
from labelgen.app.errors import FontUnavailableError, InvalidRequestError, LabelGenError
from labelgen.app.fonts import LabelFont
from labelgen.app.layout import LabelLayout, build_layout
from labelgen.app.qr import check_base_url, is_loopback
from labelgen.app.render import MEDIA_TYPES, render
from labelgen.app.templates import TEMPLATES
from tools import gen_qr

from .models import BatchDownloadRequest, BatchSettingsModel, DownloadRequest, LabelSettings, VerifyRequest


class StalePreviewError(LabelGenError):
    code = "PREVIEW_STALE"

    def __init__(self, reason: str):
        self.reason = reason  # "data_changed", "settings_changed" or "preview_expired"
        super().__init__(reason)


@dataclass
class Built:
    settings: dict
    snapshot: DataSnapshot
    layout: LabelLayout
    token: str


ISSUED_TOKENS_MAX = 4096
BATCH_TOKENS_MAX = 256
BATCH_KEY_LABEL = b"fia01-labelgen-batch-token-v1"


@dataclass
class BuiltBatch:
    settings: dict
    items: list
    plan: BatchPlan
    token: str


class LabelService:
    def __init__(self, config: LabelGenConfig):
        self.config = config
        self._secret = secrets.token_bytes(32)
        self._font: LabelFont | None = None
        self._issued: OrderedDict[str, str] = OrderedDict()  # token -> data SHA256 at preview time
        self._issued_lock = threading.Lock()
        # C3-B: batch tokens use a derived key and their own registry (never shared with single tokens)
        self._batch_key = hmac.new(self._secret, BATCH_KEY_LABEL, hashlib.sha256).digest()
        self._batch_issued: OrderedDict[str, str] = OrderedDict()
        self._batch_lock = threading.Lock()

    # --- shared resources ---------------------------------------------------------------
    def font(self) -> LabelFont:
        if self._font is None or not self._font.path.is_file():
            self._font = None
            self._font = LabelFont(self.config.font_path, self.config.font_index)  # FontUnavailableError
        return self._font

    def snapshot(self) -> DataSnapshot:
        return load_snapshot(self.config.data_file)  # DataSnapshotError

    # --- meta -----------------------------------------------------------------------------
    def meta(self) -> dict:
        snap = self.snapshot()
        products = [{"product_type": t, "product_sn": s, "is_mock_data": snap.labels[(t, s)].is_mock_data}
                    for t, s in sorted(snap.labels)]
        field_names = {lang: {k: label_i18n.strings(lang)[k] for k in F.SELECTABLE_FIELDS}
                       for lang in label_i18n.SUPPORTED_LANGS}
        templates = [{"id": t.id, "width_mm": t.width_mm, "height_mm": t.height_mm, "qr_area_mm": t.qr_area.w,
                      "default_fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE[t.id])} for t in TEMPLATES.values()]
        return {"data_sha256": snap.sha256, "products": products, "templates": templates,
                "selectable_fields": list(F.SELECTABLE_FIELDS), "field_names": field_names,
                "dpi": list(ALLOWED_DPI), "default_base_url": self.config.base_url,
                "default_template": "B", "default_dpi": 300,
                # C3-B: batch list in data file order (the UI lists products in this order)
                "batch": {"max_labels": MAX_BATCH_LABELS, "formats": list(BATCH_FORMATS),
                          "product_order": [[t, s] for t, s in snap.keys()]}}

    # --- preview / download ---------------------------------------------------------------
    def _canonical(self, s: LabelSettings) -> dict:
        return {"product_type": s.product_type, "product_sn": s.product_sn, "template": s.template, "dpi": s.dpi,
                "lang": s.lang, "fields": list(s.fields), "show_na": s.show_na, "base_url": check_base_url(s.base_url)}

    def _token(self, settings: dict, data_sha: str, font_sha: str, layout: LabelLayout) -> str:
        payload = json.dumps({"settings": settings, "data_sha256": data_sha, "font_sha256": font_sha,
                              "layout_sha256": hashlib.sha256(repr(layout).encode()).hexdigest()},
                             sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
        return hmac.new(self._secret, payload, hashlib.sha256).hexdigest()

    def build(self, s: LabelSettings) -> Built:
        settings = self._canonical(s)
        font = self.font()
        snap = self.snapshot()
        layout = build_layout(snap, s.product_type, s.product_sn, font=font, template=TEMPLATES[s.template],
                              dpi=s.dpi, lang=s.lang, base_url=settings["base_url"], fields=tuple(s.fields),
                              show_na=s.show_na)
        return Built(settings, snap, layout, self._token(settings, snap.sha256, font.sha256, layout))

    def preview(self, s: LabelSettings) -> dict:
        b = self.build(s)
        png = render(b.layout, self.font(), "png")
        with self._issued_lock:
            self._issued[b.token] = b.snapshot.sha256
            self._issued.move_to_end(b.token)
            while len(self._issued) > ISSUED_TOKENS_MAX:
                self._issued.popitem(last=False)
        qr_png = self.qr_file(b.layout, "qr-png")
        L, qr = b.layout, b.layout.qr
        return {
            "ok": True,
            "preview_token": b.token,
            "data_sha256": b.snapshot.sha256,
            "settings": b.settings,
            "png_sha256": hashlib.sha256(png).hexdigest(),
            "image": "data:image/png;base64," + base64.b64encode(png).decode(),
            "qr_image": "data:image/png;base64," + base64.b64encode(qr_png).decode(),
            "label": {
                "template": L.template_id, "width_mm": L.width_mm, "height_mm": L.height_mm, "dpi": L.dpi,
                "width_px": L.width_px, "height_px": L.height_px, "lang": L.lang,
                "product_type": L.product_type, "product_sn": L.product_sn, "is_mock_data": L.is_mock_data,
                "field_size_mm": L.field_size, "printed_fields": [p.key for p in L.fields],
                "omitted_fields": list(L.omitted_fields),
            },
            "qr": {"url": qr.url, "version": qr.version, "error": qr.error, "modules": len(qr.matrix),
                   "quiet_zone_modules": qr.border, "size_mm": round(qr.box.w, 4), "size_px": qr.size_px,
                   "module_px": qr.module_px, "module_mm": round(qr.module_mm, 4),
                   "loopback": is_loopback(L.base_url)},
            "warnings": [{"code": w.code, "message": w.message} for w in L.warnings],
        }

    def download(self, r: DownloadRequest) -> tuple[bytes, str, str]:
        b = self.build(r)
        if not hmac.compare_digest(b.token, r.preview_token):
            raise StalePreviewError(self._stale_reason(r.preview_token, r.data_sha256, b.snapshot.sha256))
        L = b.layout
        if r.format.startswith("qr-"):
            ext = r.format[3:]
            data = self.qr_file(L, r.format)
            name = f"QR_{L.product_type}_{L.product_sn}.{ext}"
            return data, MEDIA_TYPES[ext], name
        data = render(L, self.font(), r.format)
        name = f"{L.template_id}_{L.product_type}_{L.product_sn}_{L.lang}_{L.dpi}dpi.{r.format}"
        return data, MEDIA_TYPES[r.format], name

    def verify(self, r: VerifyRequest) -> dict:
        """C3-C: check before printing. Same check as download (data, settings, font and layout through the
        token); on a match the PNG is rendered again with the accepted renderer and its SHA256 is returned, so
        the client can prove that the image it prints is byte-identical to the checked preview. No image is
        returned and nothing is written."""
        b = self.build(r)
        if not hmac.compare_digest(b.token, r.preview_token):
            raise StalePreviewError(self._stale_reason(r.preview_token, r.data_sha256, b.snapshot.sha256))
        L = b.layout
        png = render(L, self.font(), "png")
        return {"ok": True, "preview_token": b.token, "data_sha256": b.snapshot.sha256, "settings": b.settings,
                "png_sha256": hashlib.sha256(png).hexdigest(),
                "label": {"template": L.template_id, "width_mm": L.width_mm, "height_mm": L.height_mm, "dpi": L.dpi,
                          "width_px": L.width_px, "height_px": L.height_px, "product_type": L.product_type,
                          "product_sn": L.product_sn, "is_mock_data": L.is_mock_data}}

    def _stale_reason(self, token: str, client_data_sha: str, current_data_sha: str) -> str:
        with self._issued_lock:
            issued_data_sha = self._issued.get(token)
        if issued_data_sha is not None:
            return "data_changed" if issued_data_sha != current_data_sha else "settings_changed"
        return "data_changed" if client_data_sha != current_data_sha else "preview_expired"

    # --- C3-B batch ---------------------------------------------------------------------------
    def _batch_build(self, r: BatchSettingsModel, deadline: Deadline) -> BuiltBatch:
        settings = {"template": r.template, "dpi": r.dpi, "lang": r.lang, "fields": list(r.fields),
                    "show_na": r.show_na, "base_url": check_base_url(r.base_url)}
        items = [[it.product_type, it.product_sn] for it in r.items]
        font = self.font()
        snap = self.snapshot()  # one snapshot for the whole batch
        plan = plan_batch(snap, items, font=font, deadline=deadline,
                          settings=BatchSettings(template=r.template, dpi=r.dpi, lang=r.lang,
                                                 base_url=settings["base_url"], fields=tuple(r.fields),
                                                 show_na=r.show_na))
        payload = json.dumps({"kind": "batch", "settings": settings, "items": items, "data_sha256": plan.data_sha256,
                              "font_sha256": plan.font_sha256,
                              "layout_sha256": [hashlib.sha256(repr(L).encode()).hexdigest() for L in plan.layouts]},
                             sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
        return BuiltBatch(settings, items, plan, hmac.new(self._batch_key, payload, hashlib.sha256).hexdigest())

    def batch_preview(self, r: BatchSettingsModel, deadline: Deadline | None = None) -> dict:
        deadline = deadline or Deadline()
        b = self._batch_build(r, deadline)
        font = self.font()
        out = []
        for i, L in enumerate(b.plan.layouts):
            deadline.check(f"preview image {i + 1}/{len(b.plan.layouts)}")
            png = render(L, font, "png")
            qr = L.qr
            out.append({
                "position": i + 1, "product_type": L.product_type, "product_sn": L.product_sn,
                "is_mock_data": L.is_mock_data,
                "label": {"template": L.template_id, "width_mm": L.width_mm, "height_mm": L.height_mm, "dpi": L.dpi,
                          "width_px": L.width_px, "height_px": L.height_px, "field_size_mm": L.field_size,
                          "printed_fields": [p.key for p in L.fields], "omitted_fields": list(L.omitted_fields)},
                "qr": {"url": qr.url, "version": qr.version, "error": qr.error, "module_mm": round(qr.module_mm, 4),
                       "size_mm": round(qr.box.w, 4)},
                "warnings": [{"code": w.code, "message": w.message} for w in L.warnings],
                "png_sha256": hashlib.sha256(png).hexdigest(),
                "image": "data:image/png;base64," + base64.b64encode(png).decode(),
            })
            del png
        deadline.check("end of batch preview")
        with self._batch_lock:
            self._batch_issued[b.token] = b.plan.data_sha256
            self._batch_issued.move_to_end(b.token)
            while len(self._batch_issued) > BATCH_TOKENS_MAX:
                self._batch_issued.popitem(last=False)
        return {"ok": True, "batch_token": b.token, "data_sha256": b.plan.data_sha256, "settings": b.settings,
                "items_requested": b.items, "count": len(out),
                "summary": {"ok": len(out), "failed": 0, "with_warnings": sum(1 for x in out if x["warnings"])},
                "items": out}

    def batch_download(self, r: BatchDownloadRequest, deadline: Deadline | None = None) -> tuple[bytes, str, str]:
        deadline = deadline or Deadline()
        if r.kind == "zip":
            options = BundleOptions(png="png" in r.formats, svg="svg" in r.formats, pdf="pdf" in r.formats,
                                    multipage_pdf=r.include_multipage)
            if len(set(r.formats)) != len(r.formats):
                raise InvalidRequestError("formats must not repeat")
            options.check()                                  # at least one output, before any work
        elif r.formats or r.include_multipage:
            raise InvalidRequestError("a multi-page PDF download takes no ZIP options")
        b = self._batch_build(r, deadline)
        if not hmac.compare_digest(b.token, r.batch_token):
            with self._batch_lock:
                issued = self._batch_issued.get(r.batch_token)
            cur = b.plan.data_sha256
            if issued is not None:
                reason = "data_changed" if issued != cur else "settings_changed"
            else:
                reason = "data_changed" if r.data_sha256 != cur else "preview_expired"
            raise StalePreviewError(reason)
        font = self.font()
        if r.kind == "zip":
            z = build_zip(b.plan, font, options, deadline=deadline)
            return z.data, "application/zip", z.filename
        data, name = build_multipage_pdf(b.plan, font, deadline=deadline)
        return data, "application/pdf", name

    @staticmethod
    def qr_file(layout: LabelLayout, fmt: str) -> bytes:
        qr = gen_qr.make_qr(layout.qr.url)
        buf = io.BytesIO()
        if fmt == "qr-png":
            qr.save(buf, kind="png", scale=gen_qr.PNG_SCALE, border=gen_qr.QR_BORDER)
        elif fmt == "qr-svg":
            qr.save(buf, kind="svg", scale=gen_qr.SVG_SCALE, border=gen_qr.QR_BORDER)
        else:
            raise ValueError(fmt)
        return buf.getvalue()


__all__ = ["LabelService", "StalePreviewError", "FontUnavailableError"]
