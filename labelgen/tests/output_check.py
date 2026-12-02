"""Test-only helpers to inspect rendered output (no extra package).

- check_pdf_structure(): independent byte-level check of header, xref, startxref, object offsets
  and stream /Length values.
- read_pdf(): parses the PDF with PIL.PdfParser and decodes the embedded image by hand
  (FlateDecode / DeviceGray, or the earlier ASCIIHexDecode + Indexed gray palette).
  It is NOT a PDF renderer.
- read_svg(): parses the SVG with ElementTree, rejects anything outside the expected element set,
  and rebuilds the QR module matrix from the <path> data.
"""

import io
import re
import xml.etree.ElementTree as ET
import zlib

from PIL import Image, PdfParser

SVG_NS = "{http://www.w3.org/2000/svg}"
ALLOWED_SVG_TAGS = {"svg", "rect", "path", "text"}
_PATH_RE = re.compile(r"M([0-9.]+) ([0-9.]+)h([0-9.]+)v([0-9.]+)h-([0-9.]+)z")
NL = b"\n"


def check_pdf_structure(data: bytes) -> dict:
    """Independent byte-level check of a classic-xref PDF (does not trust any PDF library).

    - header %PDF-1.x, file ends with %%EOF
    - startxref points at the 'xref' keyword; the xref table covers objects 0..Size-1
    - every in-use xref offset points exactly at 'N 0 obj'
    - every stream: the bytes between 'stream' + EOL and EOL + 'endstream' are exactly /Length long
    Raises AssertionError with a message on the first problem; returns facts.
    """
    assert data.startswith(b"%PDF-1."), "missing %PDF header"
    assert data.rstrip(b"\r\n").endswith(b"%%EOF"), "missing %%EOF"
    m = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", data)
    assert m, "missing startxref"
    xref = int(m.group(1))
    assert data[xref:xref + 4] == b"xref", "startxref does not point at xref"
    head = re.match(rb"xref\s+0 (\d+)\s+", data[xref:])
    assert head, "bad xref subsection header"
    count = int(head.group(1))
    pos = xref + head.end()
    entries = [data[pos + 20 * i:pos + 20 * i + 20] for i in range(count)]
    assert entries[0] == b"0000000000 65535 f " + NL, "bad free entry 0"
    offsets = {}
    for n, e in enumerate(entries[1:], start=1):
        assert re.fullmatch(rb"\d{10} \d{5} n \n", e), f"bad xref entry {n}"
        off = int(e[:10])
        assert data[off:].startswith(b"%d 0 obj" % n), f"xref offset of object {n} is wrong"
        offsets[n] = off
    trailer = data[pos + 20 * count:m.start()]
    assert re.search(rb"trailer\s*<<.*?/Size " + str(count).encode() + rb"[\s/>]", trailer, re.S), "trailer /Size mismatch"
    assert re.search(rb"/Root 1 0 R", trailer), "trailer without /Root"
    streams = 0
    for n, off in offsets.items():
        obj = data[off:data.index(b"endobj", off)]
        if b"stream" + NL in obj:
            lm = re.search(rb"/Length (\d+)", obj)
            assert lm, f"object {n}: stream without /Length"
            s0 = obj.index(b"stream" + NL) + len(b"stream" + NL)
            s1 = obj.rindex(NL + b"endstream")
            assert s1 - s0 == int(lm.group(1)), f"object {n}: /Length {lm.group(1)} != {s1 - s0}"
            streams += 1
    return {"objects": len(offsets), "streams": streams, "xref": xref}


def read_pdf(data: bytes) -> dict:
    """Read a one-page image PDF: structure via PIL.PdfParser, image decoded by hand.

    Supports the current FlateDecode / DeviceGray output and the earlier Pillow output
    (ASCIIHexDecode + Indexed identity gray palette) so both can be compared.
    It is NOT a PDF renderer: it decodes the embedded image only.
    """
    pp = PdfParser.PdfParser(buf=data)
    pages = pp.pages
    page = pp.read_indirect(pages[0])
    xobjects = page[b"Resources"][b"XObject"]
    image = pp.read_indirect(xobjects[b"image"])
    contents = pp.read_indirect(page[b"Contents"])
    d = image.dictionary
    w, h = d[b"Width"], d[b"Height"]
    filt = d[b"Filter"].name.decode()
    cs = d[b"ColorSpace"]
    if filt == "FlateDecode":
        assert isinstance(cs, PdfParser.PdfName) and cs.name == b"DeviceGray", "expected /DeviceGray"
        raw = zlib.decompress(image.buf)
        img = Image.frombytes("L", (w, h), raw)
        colorspace, gray_palette = ("DeviceGray",), None
    elif filt == "ASCIIHexDecode":
        palette = bytes(cs[3])
        hexdata = re.sub(rb"\s", b"", image.buf)
        if hexdata.endswith(b">"):
            hexdata = hexdata[:-1]
        raw = bytes.fromhex(hexdata.decode("ascii"))
        img = Image.frombytes("P", (w, h), raw)
        img.putpalette(palette)
        img = img.convert("L")
        colorspace = (cs[0].name.decode(), cs[1].name.decode(), cs[2])
        gray_palette = palette == bytes(v for i in range(256) for v in (i, i, i))
    else:
        raise AssertionError(f"unexpected image filter {filt}")
    return {
        "page_count": len(pages),
        "mediabox": [float(v) for v in page[b"MediaBox"]],
        "content": contents.buf.strip(),
        "xobject_names": sorted(k.name.decode() for k in xobjects),
        "filter": filt,
        "colorspace": colorspace,
        "palette_is_gray_identity": gray_palette,
        "decode_parms": d.get(b"DecodeParms"),
        "bits": d[b"BitsPerComponent"],
        "size": (w, h),
        "index_count": len(raw),
        "compressed": len(image.buf),
        "image": img,
        "info": pp.info,
    }


def read_pdf_pages(data: bytes) -> list[dict]:
    """C3-A: read every page of a FlateDecode / DeviceGray image PDF (multi-page batch output).

    Structure via PIL.PdfParser (page tree order), image decoded by hand. NOT a PDF renderer.
    """
    pp = PdfParser.PdfParser(buf=data)
    out = []
    for ref in pp.pages:
        page = pp.read_indirect(ref)
        xobjects = page[b"Resources"][b"XObject"]
        image = pp.read_indirect(xobjects[b"image"])
        contents = pp.read_indirect(page[b"Contents"])
        d = image.dictionary
        w, h = d[b"Width"], d[b"Height"]
        assert d[b"Filter"].name == b"FlateDecode", "expected /FlateDecode"
        assert isinstance(d[b"ColorSpace"], PdfParser.PdfName) and d[b"ColorSpace"].name == b"DeviceGray"
        raw = zlib.decompress(image.buf)
        out.append({
            "mediabox": [float(v) for v in page[b"MediaBox"]],
            "content": contents.buf.strip(),
            "xobject_names": sorted(k.name.decode() for k in xobjects),
            "bits": d[b"BitsPerComponent"],
            "decode_parms": d.get(b"DecodeParms"),
            "size": (w, h),
            "raw_len": len(raw),
            "image": Image.frombytes("L", (w, h), raw),
        })
    return out


def read_svg(data: bytes) -> dict:
    root = ET.fromstring(data)
    tags = set()
    attrs = set()
    for el in root.iter():
        tag = el.tag.replace(SVG_NS, "")
        tags.add(tag)
        attrs.update(el.attrib)
    texts = [(float(t.get("x")), float(t.get("y")), t.text or "", t.get("font-size"), t.get("font-weight"),
              t.get("fill"), float(t.get("textLength"))) for t in root.iter(f"{SVG_NS}text")]
    paths = [p.get("d") for p in root.iter(f"{SVG_NS}path")]
    rects = [tuple(float(r.get(k)) for k in ("x", "y", "width", "height")) + (r.get("fill"),)
             for r in root.iter(f"{SVG_NS}rect")]
    return {"root": root, "tags": tags, "attrs": attrs, "texts": texts, "paths": paths, "rects": rects}


def svg_qr_matrix(d: str, x0: float, y0: float, module: float, n: int) -> list[list[bool]]:
    """Rebuild an n x n module matrix from the run path (every run must sit exactly on the grid)."""
    m = [[False] * n for _ in range(n)]
    if "".join(mm.group(0) for mm in _PATH_RE.finditer(d)) != d:
        raise ValueError("unexpected path syntax")
    for mm in _PATH_RE.finditer(d):
        x, y, w, hv, back = (float(v) for v in mm.groups())
        if abs(w - back) > 1e-6 or abs(hv - module) > 2e-4:
            raise ValueError("run is not one module high or not closed")
        c0, r = (x - x0) / module, (y - y0) / module
        cn = w / module
        if any(abs(v - round(v)) > 1e-2 for v in (c0, r, cn)):
            raise ValueError("run is off the module grid")
        for c in range(round(c0), round(c0) + round(cn)):
            m[round(r)][c] = True
    return m


def png_info(data: bytes) -> tuple[Image.Image, dict]:
    img = Image.open(io.BytesIO(data))
    img.load()
    return img, dict(img.info)
