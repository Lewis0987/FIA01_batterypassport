"""C1-AC: templates A (60 x 40) and C (50 x 100) with the shared engine and renderers."""

import hashlib
import io

import pytest
import zxingcpp
from PIL import Image

from labelgen.app import fields as F
from labelgen.app.errors import InvalidRequestError, LayoutOverflowError, MissingGlyphError, QrTooDenseError
from labelgen.app.geometry import Box
from labelgen.app.layout import W_QR_MODULE_SMALL, QrElement, TextElement, build_layout
from labelgen.app.render import FORMATS, render_label
from labelgen.app.render_pdf import render_pdf
from labelgen.app.render_png import render_png
from labelgen.app.render_svg import render_svg
from labelgen.app.templates import TEMPLATE_A, TEMPLATE_B, TEMPLATE_C, TEMPLATES, get_template

from .conftest import BASE, KEYS, ROOT, legacy_record
from .output_check import ALLOWED_SVG_TAGS, check_pdf_structure, png_info, read_pdf, read_svg, svg_qr_matrix
from .test_render_b import LAN, LONG, MAX, check_raster

DEMO = "DEMO — NOT FOR PRODUCTION"
AC = {"A": TEMPLATE_A, "C": TEMPLATE_C}
COMBOS = [(t, k, lang, dpi, na) for t in "AC" for k in KEYS for lang in ("en", "zh-TW")
          for dpi in (203, 300, 600) for na in (False, True)]
IDS = [f"{t}-{k[1][-5:]}-{lang}-{dpi}-{'na' if na else 'hide'}" for t, k, lang, dpi, na in COMBOS]
REFUSED = {("FIA01", "9875513-04162")}  # with show_na=True the N/A rows do not fit next to the long values


def lay(snapshot, font, tid, key=KEYS[0], **kw):
    kw.setdefault("base_url", BASE)
    return build_layout(snapshot, *key, font=font, template=AC[tid], **kw)


def invariants(layout, font, tpl):
    safe = tpl.safe_area
    content = [e for e in layout.elements if e.role != "background"]
    roles = [e.role for e in layout.elements]
    for r in ("brand", "subtitle", "header_rule", "qr", "product_type_label", "product_type", "product_sn_label",
              "product_sn", "demo_band", "band_text"):
        assert r in roles
    for e in content:
        assert e.box.inside(safe), e.role
        if isinstance(e, TextElement):
            assert e.size >= 2.0
            for line in e.lines:
                x0, y0, x1, y1 = font.ink_mm(line.text, e.size, e.weight)
                assert Box(line.x + min(0, x0), line.baseline + y0, max(x1, line.width) - min(0, x0),
                           y1 - y0).inside(e.box, tol=1e-4), (e.role, line.text)
    others = [e for e in content if e.role != "band_text"]
    for i, a in enumerate(others):
        for b in others[i + 1:]:
            assert not a.box.overlaps(b.box), (a.role, b.role)
    assert layout.element("product_type").text == layout.product_type
    assert layout.element("product_sn").text == layout.product_sn
    assert layout.element("band_text").text.startswith(DEMO)
    assert layout.qr.box.inside(layout.qr.area, tol=25.4 / layout.dpi)
    for p in layout.fields:
        assert "".join(l.text for l in p.value.lines).replace(" ", "") == p.text.replace(" ", "")


def test_templates_registered_and_valid():
    assert set(TEMPLATES) == {"A", "B", "C"} and TEMPLATES["B"] is TEMPLATE_B
    assert (TEMPLATE_A.width_mm, TEMPLATE_A.height_mm, TEMPLATE_A.qr_area.w) == (60.0, 40.0, 24.0)
    assert (TEMPLATE_C.width_mm, TEMPLATE_C.height_mm, TEMPLATE_C.qr_area.w) == (50.0, 100.0, 34.0)
    for t in (TEMPLATE_A, TEMPLATE_B, TEMPLATE_C):
        assert t.check() is t and t.field_min_size == 2.0
    assert get_template("A") is TEMPLATE_A
    for bad in ("D", "b", "", None):
        with pytest.raises(InvalidRequestError):
            get_template(bad)


def test_default_fields_per_template(snapshot, font):
    assert F.DEFAULT_FIELDS_BY_TEMPLATE["B"] is F.DEFAULT_FIELDS
    assert F.DEFAULT_FIELDS_BY_TEMPLATE["A"] == ("model", "voltage", "rated_capacity")
    assert F.DEFAULT_FIELDS_BY_TEMPLATE["C"] == ("model", "part_number", "voltage", "rated_capacity", "mass",
                                                 "manufacturing_date", "label_date")
    for t in (TEMPLATE_A, TEMPLATE_B, TEMPLATE_C):
        assert build_layout(snapshot, *KEYS[0], font=font, template=t, base_url=BASE).selected_fields == \
            F.DEFAULT_FIELDS_BY_TEMPLATE[t.id]
    # B without and with explicit default fields gives the same layout
    assert build_layout(snapshot, *KEYS[0], font=font, base_url=BASE) == \
        build_layout(snapshot, *KEYS[0], font=font, base_url=BASE, fields=F.DEFAULT_FIELDS)


@pytest.mark.parametrize("tid, key, lang, dpi, show_na", COMBOS, ids=IDS)
def test_layout_and_outputs(snapshot, font, tid, key, lang, dpi, show_na):
    if show_na and key in REFUSED:
        for fmt in FORMATS:
            with pytest.raises(LayoutOverflowError):
                render_label(snapshot, *key, font=font, fmt=fmt, template=AC[tid], base_url=BASE, lang=lang,
                             dpi=dpi, show_na=show_na)
        return
    layout = lay(snapshot, font, tid, key, lang=lang, dpi=dpi, show_na=show_na)
    invariants(layout, font, AC[tid])
    label = snapshot.get(*key)
    assert layout.template_id == tid and layout.qr.url == f"{BASE}/{key[0]}/{key[1]}"
    assert layout.element("band_text").text == DEMO + (
        " · " + ("Mock Data" if lang == "en" else "模擬資料") if label.is_mock_data else "")
    assert layout.width_px == int(AC[tid].width_mm / 25.4 * dpi + 0.5)
    # PNG
    png = render_png(layout, font)
    img, info = png_info(png)
    assert info["dpi"] == pytest.approx((dpi, dpi), abs=0.01)
    check_raster(layout, img)
    # PDF (FlateDecode, same pixels as PNG)
    pdf = render_pdf(layout, font)
    assert check_pdf_structure(pdf)["objects"] == 5
    p = read_pdf(pdf)
    assert p["filter"] == "FlateDecode" and p["colorspace"] == ("DeviceGray",) and p["bits"] == 8
    assert p["mediabox"] == pytest.approx([0, 0, layout.width_px * 72 / dpi, layout.height_px * 72 / dpi], abs=1e-6)
    assert p["image"].tobytes() == img.tobytes()
    # SVG
    svg = render_svg(layout)
    s = read_svg(svg)
    assert s["root"].get("width") == f"{AC[tid].width_mm:g}mm" and s["root"].get("height") == f"{AC[tid].height_mm:g}mm"
    assert s["root"].get("viewBox") == f"0 0 {AC[tid].width_mm:g} {AC[tid].height_mm:g}"
    assert s["tags"] <= ALLOWED_SVG_TAGS and b"<script" not in svg
    qr = layout.qr
    m = svg_qr_matrix(s["paths"][0], qr.x_px * 25.4 / dpi, qr.y_px * 25.4 / dpi, qr.module_px * 25.4 / dpi, len(qr.matrix))
    assert tuple(tuple(r) for r in m) == qr.matrix
    texts = [t[2] for t in s["texts"]]
    assert texts == [l.text for e in layout.elements if isinstance(e, TextElement) for l in e.lines]


@pytest.mark.parametrize("tid", ["A", "C"])
def test_five_products_fit_with_default_fields(snapshot, font, tid):
    for key in KEYS:
        for lang in ("en", "zh-TW"):
            layout = lay(snapshot, font, tid, key, lang=lang)
            assert layout.selected_fields == F.DEFAULT_FIELDS_BY_TEMPLATE[tid]


@pytest.mark.parametrize("tid", ["A", "C"])
def test_04160_04161_04162(snapshot, font, tid):
    l160 = lay(snapshot, font, tid, ("FIA01", "9875513-04160"))
    assert l160.element("band_text").text == DEMO and "voltage" in [p.key for p in l160.fields]
    l161 = lay(snapshot, font, tid, ("FIA01", "9875513-04161"), show_na=True,
               fields=("label_version", "other_certifications", "model"))
    assert {p.key: p.value.text for p in l161.fields} == {"label_version": "0", "other_certifications": "NONE",
                                                          "model": "N/A"}
    for lang in ("en", "zh-TW"):
        l162 = lay(snapshot, font, tid, ("FIA01", "9875513-04162"), lang=lang)
        model = next(p for p in l162.fields if p.key == "model")
        assert "".join(l.text for l in model.value.lines) == "MOCK-長型號-LONG-MODEL-NAME-0162"
        assert len(model.value.lines) > 1
    if tid == "C":
        pn = next(p for p in lay(snapshot, font, "C", ("FIA01", "9875513-04162"), lang="en").fields if p.key == "part_number")
        assert "".join(l.text for l in pn.value.lines) == "MOCK-PN-0162.ABCDEFGHIJKLMNOPQRSTUV/REV-0001-LONG-PART-NUMBER"
        assert len(pn.value.lines) == 4


@pytest.mark.parametrize("tid", ["A", "C"])
def test_overflow_refused(snapshot, make_snapshot, font, tid):
    with pytest.raises(LayoutOverflowError):
        lay(snapshot, font, tid, KEYS[0], fields=F.SELECTABLE_FIELDS, show_na=True)
    snap = make_snapshot([legacy_record(manufacturer="X" * 200)])
    with pytest.raises(LayoutOverflowError):
        lay(snap, font, tid, fields=("manufacturer",))
    rec = legacy_record(sn="W" * 64)
    with pytest.raises(LayoutOverflowError) as exc:
        lay(make_snapshot([rec]), font, tid, ("FIA01", "W" * 64), fields=())
    assert exc.value.details[0]["element"] == "product_sn"
    with pytest.raises(MissingGlyphError):
        lay(make_snapshot([legacy_record(model="M\U0001F600")]), font, tid, fields=("model",))


def test_a_cannot_hold_04162_part_number(snapshot, font):
    with pytest.raises(LayoutOverflowError):
        lay(snapshot, font, "A", ("FIA01", "9875513-04162"), fields=("part_number",))


@pytest.mark.parametrize("tid, base, dpi, expect", [
    ("A", LAN, 300, "ok"), ("A", LONG, 300, "ok"), ("A", LONG, 203, "ok"), ("A", MAX, 300, "refused"),
    ("A", MAX, 600, "refused"), ("C", LAN, 300, "ok"), ("C", LONG, 203, "ok"), ("C", MAX, 300, "warn"),
    ("C", MAX, 600, "warn"), ("C", MAX, 203, "refused"),
])
def test_qr_module_limits(snapshot, font, tid, base, dpi, expect):
    if expect == "refused":
        for fmt in FORMATS:
            with pytest.raises(QrTooDenseError):
                render_label(snapshot, *KEYS[0], font=font, fmt=fmt, template=AC[tid], base_url=base, dpi=dpi)
        return
    layout = lay(snapshot, font, tid, base_url=base, dpi=dpi)
    assert (W_QR_MODULE_SMALL in [w.code for w in layout.warnings]) == (expect == "warn")
    assert layout.qr.module_mm >= 0.4
    img, _ = png_info(render_png(layout, font))
    check_raster(layout, img)


def test_a_qr_module_sizes(snapshot, font):
    for dpi, (module_px, module_mm) in {203: (5, 0.6256), 300: (7, 0.5927), 600: (15, 0.635)}.items():
        qr = lay(snapshot, font, "A", dpi=dpi).qr
        assert (qr.module_px, round(qr.module_mm, 4)) == (module_px, module_mm) and len(qr.matrix) == 37


def test_page_sizes(snapshot, font):
    for tid, dpis in {"A": {203: (480, 320), 300: (709, 472), 600: (1417, 945)},
                      "C": {203: (400, 799), 300: (591, 1181), 600: (1181, 2362)}}.items():
        for dpi, size in dpis.items():
            layout = lay(snapshot, font, tid, dpi=dpi)
            assert (layout.width_px, layout.height_px) == size
            assert read_pdf(render_pdf(layout, font))["mediabox"] == pytest.approx(
                [0, 0, size[0] * 72 / dpi, size[1] * 72 / dpi], abs=1e-6)


def test_ac_render_writes_nothing(snapshot, font):
    def hashes():
        out = {}
        for top in ("v1", "v2", "tools", "output", "reports", "labelgen"):
            for p in sorted((ROOT / top).rglob("*")):
                rel = p.relative_to(ROOT).as_posix()
                if p.is_file() and "__pycache__" not in p.parts and not rel.startswith("reports/v2c/"):
                    out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        return out

    before = hashes()
    for tid in "AC":
        for key in KEYS:
            for fmt in FORMATS:
                render_label(snapshot, *key, font=font, fmt=fmt, template=AC[tid], base_url=BASE, lang="zh-TW")
    assert hashes() == before
