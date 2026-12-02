"""C1-B: PNG / SVG / PDF output of template B, all drawn from the C0 LabelLayout."""

import dataclasses
import hashlib

import pytest
import zxingcpp
from PIL import Image, ImageDraw

from labelgen.app.errors import LayoutOverflowError, MissingGlyphError, ProductNotFoundError, QrTooDenseError
from labelgen.app.fields import SELECTABLE_FIELDS
from labelgen.app.fonts import LabelFont
from labelgen.app.layout import W_QR_MODULE_SMALL, QrElement, RectElement, TextElement, build_layout
from labelgen.app.render import FORMATS, render, render_label
from labelgen.app.render_common import RenderError, qr_image, raster, rect_px
from labelgen.app.render_pdf import render_pdf
from labelgen.app.render_png import render_png
from labelgen.app.render_svg import render_svg

from .conftest import BASE, KEYS, ROOT, legacy_record
from .output_check import ALLOWED_SVG_TAGS, check_pdf_structure, png_info, read_pdf, read_svg, svg_qr_matrix

LAN = "http://192.168.100.200:8001"
LONG = "https://labels.example.com/fia01/demo-label-service/v2"          # 54 characters, QR version 5
MAX = "https://labels.example.com/" + "a" * 173                           # 200 characters, QR version 11
DEMO = "DEMO — NOT FOR PRODUCTION"
COMBOS = [(k, lang, dpi, na) for k in KEYS for lang in ("en", "zh-TW") for dpi in (203, 300, 600) for na in (False, True)]
IDS = [f"{k[1][-5:]}-{lang}-{dpi}-{'na' if na else 'hide'}" for k, lang, dpi, na in COMBOS]


def layout_of(snapshot, font, key=KEYS[0], **kw):
    kw.setdefault("base_url", BASE)
    return build_layout(snapshot, *key, font=font, **kw)


def decode(img):
    return [r.text for r in zxingcpp.read_barcodes(img)]


def check_raster(layout, img):
    """Pixel checks shared by PNG and the PDF image."""
    assert img.mode == "L" and img.size == (layout.width_px, layout.height_px)
    qr = layout.qr
    region = img.crop((qr.x_px, qr.y_px, qr.x_px + qr.size_px, qr.y_px + qr.size_px))
    assert region.tobytes() == qr_image(qr).tobytes()            # exact module pixels incl. quiet zone
    hist = region.histogram()
    assert sum(hist) == hist[0] + hist[255]                      # only black / white: no interpolation
    q = qr.border * qr.module_px
    inner = region.crop((q, q, qr.size_px - q, qr.size_px - q))
    assert region.getextrema() == (0, 255) and inner.getextrema() == (0, 255)
    blank = region.copy()
    ImageDraw.Draw(blank).rectangle((q, q, qr.size_px - q - 1, qr.size_px - q - 1), fill=255)
    assert blank.getextrema() == (255, 255)                      # quiet zone fully white
    # nothing is drawn outside the element boxes (1 px rounding margin)
    rest = img.copy()
    d = ImageDraw.Draw(rest)
    for e in layout.elements:
        if e.role == "background":
            continue
        if isinstance(e, QrElement):
            d.rectangle((e.x_px, e.y_px, e.x_px + e.size_px - 1, e.y_px + e.size_px - 1), fill=255)
        else:
            x0, y0, x1, y1 = rect_px(e.box, layout.dpi)
            d.rectangle((x0 - 1, y0 - 1, x1, y1), fill=255)
    assert rest.getextrema() == (255, 255)
    # every text element really has ink in its box
    for e in layout.elements:
        if isinstance(e, TextElement):
            lo, hi = img.crop(rect_px(e.box, layout.dpi)).getextrema()
            assert (lo < 128) if e.color == "black" else (hi > 128), e.role
    assert decode(img) == [layout.qr.url]


@pytest.mark.parametrize("key, lang, dpi, show_na", COMBOS, ids=IDS)
def test_png(snapshot, font, key, lang, dpi, show_na):
    layout = layout_of(snapshot, font, key, lang=lang, dpi=dpi, show_na=show_na)
    data = render_png(layout, font)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    img, info = png_info(data)
    assert info["dpi"] == pytest.approx((dpi, dpi), abs=0.01)
    check_raster(layout, img)
    assert render_png(layout, font) == data                       # deterministic


@pytest.mark.parametrize("key, lang, dpi, show_na", COMBOS, ids=IDS)
def test_pdf(snapshot, font, key, lang, dpi, show_na):
    layout = layout_of(snapshot, font, key, lang=lang, dpi=dpi, show_na=show_na)
    data = render_pdf(layout, font)
    assert data.startswith(b"%PDF-1.4") and b"DCTDecode" not in data and b"JPXDecode" not in data
    assert check_pdf_structure(data) == {"objects": 5, "streams": 2, "xref": data.rindex(b"\nxref\n") + 1}
    pdf = read_pdf(data)
    w_pt, h_pt = layout.width_px * 72 / dpi, layout.height_px * 72 / dpi
    assert pdf["page_count"] == 1 and pdf["xobject_names"] == ["image"]
    assert pdf["mediabox"] == pytest.approx([0, 0, w_pt, h_pt], abs=1e-6)
    assert pdf["content"] == (b"q %f 0 0 %f 0 0 cm /image Do Q" % (w_pt, h_pt))  # full page, no offset
    # C1-B optimization: lossless FlateDecode / DeviceGray (was ASCIIHexDecode + Indexed gray palette)
    assert pdf["filter"] == "FlateDecode" and pdf["colorspace"] == ("DeviceGray",) and pdf["decode_parms"] is None
    assert pdf["bits"] == 8 and b"ASCIIHexDecode" not in data
    assert pdf["size"] == (layout.width_px, layout.height_px)
    assert pdf["index_count"] == layout.width_px * layout.height_px
    check_raster(layout, pdf["image"])
    png_img, _ = png_info(render_png(layout, font))
    assert pdf["image"].tobytes() == png_img.tobytes()            # decoded PDF image = PNG pixels


@pytest.mark.parametrize("key, lang, dpi, show_na", COMBOS, ids=IDS)
def test_svg(snapshot, font, key, lang, dpi, show_na):
    layout = layout_of(snapshot, font, key, lang=lang, dpi=dpi, show_na=show_na)
    data = render_svg(layout)
    assert render_svg(layout) == data
    svg = read_svg(data)
    root = svg["root"]
    assert root.get("width") == "100mm" and root.get("height") == "80mm" and root.get("viewBox") == "0 0 100 80"
    assert svg["tags"] <= ALLOWED_SVG_TAGS
    low = data.lower()
    for bad in (b"<script", b"href", b"<image", b"<style", b"@font-face", b"url(", b"<foreignobject",
                b"javascript", b"onload", b"<a "):
        assert bad not in low
    assert not any(a.lower().startswith("on") for a in svg["attrs"])
    # text: exactly the layout lines, positions, sizes and widths
    expected = [(l.x, l.baseline, l.text, e.size, e.weight, e.color, l.width)
                for e in layout.elements if isinstance(e, TextElement) for l in e.lines]
    assert len(svg["texts"]) == len(expected)
    for got, (x, y, text, size, weight, color, width) in zip(svg["texts"], expected):
        assert got[0] == pytest.approx(x, abs=1e-4) and got[1] == pytest.approx(y, abs=1e-4)
        assert got[2] == text and float(got[3]) == size
        assert got[4] == {"Regular": "400", "Bold": "700"}[weight]
        assert got[5] == {"black": "#000", "white": "#fff"}[color]
        assert got[6] == pytest.approx(width, abs=1e-4)
    # rectangles
    rects = [e for e in layout.elements if isinstance(e, RectElement)]
    assert len(svg["rects"]) == len(rects)
    # QR: one vector path on the module grid, equal to the layout matrix incl. quiet zone
    qr = layout.qr
    assert len(svg["paths"]) == 1
    m = qr.module_px * 25.4 / dpi
    rebuilt = svg_qr_matrix(svg["paths"][0], qr.x_px * 25.4 / dpi, qr.y_px * 25.4 / dpi, m, len(qr.matrix))
    assert tuple(tuple(r) for r in rebuilt) == qr.matrix
    assert DEMO in data.decode()


@pytest.mark.parametrize("base, version, warn", [(LAN, 4, False), (LONG, 5, False), (MAX, 11, True)])
@pytest.mark.parametrize("dpi", [300, 600])
def test_base_url_variants(snapshot, font, base, version, warn, dpi):
    layout = layout_of(snapshot, font, base_url=base, dpi=dpi)
    assert layout.qr.version == version and layout.qr.url == f"{base}/FIA01/9875513-04158"
    assert (W_QR_MODULE_SMALL in [w.code for w in layout.warnings]) == warn
    img, _ = png_info(render_png(layout, font))
    check_raster(layout, img)
    check_raster(layout, read_pdf(render_pdf(layout, font))["image"])
    svg = read_svg(render_svg(layout))
    qr = layout.qr
    rebuilt = svg_qr_matrix(svg["paths"][0], qr.x_px * 25.4 / dpi, qr.y_px * 25.4 / dpi, qr.module_px * 25.4 / dpi,
                            len(qr.matrix))
    assert tuple(tuple(r) for r in rebuilt) == qr.matrix


def test_base_url_variants_at_203(snapshot, font):
    for base in (LAN, LONG):
        layout = layout_of(snapshot, font, base_url=base, dpi=203)
        check_raster(layout, png_info(render_png(layout, font))[0])
    with pytest.raises(QrTooDenseError):                          # 200-char BASE_URL: 0.375 mm modules
        render_label(snapshot, *KEYS[0], font=font, fmt="png", base_url=MAX, dpi=203)


def test_04160_04161_04162_content_in_svg(snapshot, font):
    s160 = render_svg(layout_of(snapshot, font, ("FIA01", "9875513-04160"))).decode()
    assert f">{DEMO}</text>" in s160 and "Mock" not in s160 and ">3.8 V<" in s160 and ">2026-12-02<" in s160
    s161 = render_svg(layout_of(snapshot, font, ("FIA01", "9875513-04161"), show_na=True,
                                fields=("label_version", "other_certifications", "model"))).decode()
    assert ">0<" in s161 and ">NONE<" in s161 and ">N/A<" in s161 and "· Mock Data</text>" in s161
    s162 = render_svg(layout_of(snapshot, font, ("FIA01", "9875513-04162"), lang="zh-TW")).decode()
    for line in ("MOCK-PN-0162.", "ABCDEFGHIJKLMNOPQRSTUV/REV-", "0001-LONG-PART-NUMBER", "· 模擬資料"):
        assert f"{line}</text>" in s162


def test_part_number_lines_are_not_changed_by_renderers(snapshot, font):
    layout = layout_of(snapshot, font, ("FIA01", "9875513-04162"))
    pn = next(p for p in layout.fields if p.key == "part_number")
    assert [l.text for l in pn.value.lines] == ["MOCK-PN-0162.", "ABCDEFGHIJKLMNOPQRSTUV/REV-", "0001-LONG-PART-NUMBER"]
    texts = [t[2] for t in read_svg(render_svg(layout))["texts"]]
    i = texts.index("MOCK-PN-0162.")
    assert texts[i:i + 3] == [l.text for l in pn.value.lines]


def test_xml_escaping(make_snapshot, font):
    nasty = 'A&B <script>alert(1)</script> "q" \'s\''
    snap = make_snapshot([legacy_record(manufacturer=nasty, model="M<1>&")])
    layout = layout_of(snap, font, fields=("model", "manufacturer"))
    data = render_svg(layout)
    assert b"<script" not in data and b"&lt;script&gt;" in data
    texts = "".join(t[2] for t in read_svg(data)["texts"])
    assert "M<1>&" in texts and nasty.replace(" ", "") in texts.replace(" ", "")


@pytest.mark.parametrize("fmt", FORMATS)
def test_failed_layout_gives_no_output(snapshot, make_snapshot, font, fmt):
    with pytest.raises(LayoutOverflowError):
        render_label(snapshot, "FIA01", "9875513-04162", font=font, fmt=fmt, base_url=BASE,
                     fields=SELECTABLE_FIELDS, show_na=True)
    with pytest.raises(ProductNotFoundError):
        render_label(snapshot, "FIA01", "9875513-09999", font=font, fmt=fmt, base_url=BASE)
    snap = make_snapshot([legacy_record(manufacturer="Demo \U0001F600")])
    with pytest.raises(MissingGlyphError):
        render_label(snap, *KEYS[0], font=font, fmt=fmt, base_url=BASE, fields=("manufacturer",))
    layout, data = render_label(snapshot, *KEYS[0], font=font, fmt=fmt, base_url=BASE)
    assert data and layout.qr.url == f"{BASE}/FIA01/9875513-04158"


def test_unknown_format(snapshot, font):
    with pytest.raises(RenderError):
        render_label(snapshot, *KEYS[0], font=font, fmt="jpg", base_url=BASE)
    with pytest.raises(RenderError):
        render(layout_of(snapshot, font), font, "eps")


def test_font_mismatch_refused(snapshot, font, tmp_path):
    layout = layout_of(snapshot, font)
    other = tmp_path / "other.ttf"
    other.write_bytes(font.path.read_bytes() + b"\0")             # same glyphs, different file
    f2 = LabelFont(other)
    for fn in (lambda: render_png(layout, f2), lambda: render_pdf(layout, f2), lambda: render(layout, f2, "svg")):
        with pytest.raises(RenderError):
            fn()


def test_ink_guard_refuses_text_outside_its_box(snapshot, font):
    layout = layout_of(snapshot, font)
    el = layout.element("product_sn")
    moved = dataclasses.replace(el, lines=(dataclasses.replace(el.lines[0], x=el.box.right - 2.0),))
    bad = dataclasses.replace(layout, elements=tuple(moved if e is el else e for e in layout.elements))
    with pytest.raises(RenderError, match="product_sn"):
        raster(bad, font)
    with pytest.raises(RenderError):
        render_pdf(bad, font)


def test_page_and_pixel_sizes(snapshot, font):
    expected = {203: (799, 639), 300: (1181, 945), 600: (2362, 1890)}
    for dpi, (w, h) in expected.items():
        layout = layout_of(snapshot, font, dpi=dpi)
        assert (layout.width_px, layout.height_px) == (w, h)
        mb = read_pdf(render_pdf(layout, font))["mediabox"]
        assert abs(mb[2] * 25.4 / 72 - 100) <= 25.4 / dpi / 2 + 1e-9
        assert abs(mb[3] * 25.4 / 72 - 80) <= 25.4 / dpi / 2 + 1e-9


def test_render_writes_nothing(snapshot, font):
    def hashes():
        out = {}
        for top in ("v1", "v2", "tools", "output", "reports", "labelgen"):
            for p in sorted((ROOT / top).rglob("*")):
                rel = p.relative_to(ROOT).as_posix()
                if p.is_file() and "__pycache__" not in p.parts and not rel.startswith("reports/v2c/"):
                    out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        return out

    before = hashes()
    for key in KEYS:
        for fmt in FORMATS:
            render_label(snapshot, *key, font=font, fmt=fmt, base_url=BASE, lang="zh-TW")
    assert hashes() == before
