"""C0: template B layout for the five existing products, overflow and glyph refusal."""

import pytest

from labelgen.app import fields as F
from labelgen.app.errors import (InvalidRequestError, LayoutOverflowError, MissingGlyphError,
                                 ProductNotFoundError)
from labelgen.app.geometry import Box
from labelgen.app.layout import (W_FONT_REDUCED, W_QR_LOOPBACK, QrElement, RectElement, TextElement,
                                 build_layout)
from labelgen.app.templates import TEMPLATE_B

from .conftest import BASE, KEYS, legacy_record

DEMO = "DEMO — NOT FOR PRODUCTION"
FIXED_ROLES = ("brand", "subtitle", "header_rule", "qr", "product_type_label", "product_type",
               "product_sn_label", "product_sn", "demo_band", "band_text")


def build(snapshot, font, key=KEYS[0], **kw):
    kw.setdefault("base_url", BASE)
    return build_layout(snapshot, *key, font=font, **kw)


def check_invariants(layout, font):
    safe = TEMPLATE_B.safe_area
    roles = [e.role for e in layout.elements]
    assert roles[0] == "background" and all(r in roles for r in FIXED_ROLES)
    assert len(roles) == len(set(roles))
    content = [e for e in layout.elements if e.role != "background"]
    for e in content:
        assert e.box.inside(safe), e.role
        if isinstance(e, TextElement):
            assert e.size >= 2.0
            for line in e.lines:
                assert line.text and font.missing(line.text) == ()
                x0, y0, x1, y1 = font.ink_mm(line.text, e.size, e.weight)
                assert Box(line.x + min(0, x0), line.baseline + y0, max(x1, line.width) - min(0, x0),
                           y1 - y0).inside(e.box, tol=1e-4), (e.role, line.text)
    others = [e for e in content if e.role != "band_text"]
    for i, a in enumerate(others):
        for b in others[i + 1:]:
            assert not a.box.overlaps(b.box), (a.role, b.role)
    assert layout.element("band_text").box.inside(layout.element("demo_band").box)
    qr = layout.qr
    assert qr.box.inside(qr.area, tol=25.4 / layout.dpi)
    # fixed content is complete (never truncated or wrapped)
    assert layout.element("product_type").text == layout.product_type
    assert layout.element("product_sn").text == layout.product_sn
    assert layout.element("band_text").text.startswith(DEMO)
    for p in layout.fields:
        joined = "".join(l.text for l in p.value.lines)
        assert joined.replace(" ", "") == p.text.replace(" ", "")
        assert p.label.box.y == p.value.box.y


@pytest.mark.parametrize("key", KEYS, ids=[k[1] for k in KEYS])
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
@pytest.mark.parametrize("dpi", [203, 300, 600])
@pytest.mark.parametrize("show_na", [False, True])
def test_five_products_default_fields(snapshot, font, key, lang, dpi, show_na):
    layout = build(snapshot, font, key, lang=lang, dpi=dpi, show_na=show_na)
    check_invariants(layout, font)
    label = snapshot.get(*key)
    assert layout.data_sha256 == snapshot.sha256
    assert layout.qr.url == f"{BASE}/{key[0]}/{key[1]}"
    assert layout.is_mock_data == label.is_mock_data
    band = layout.element("band_text").text
    assert band == DEMO + (" · " + ("Mock Data" if lang == "en" else "模擬資料") if label.is_mock_data else "")
    assert W_QR_LOOPBACK in [w.code for w in layout.warnings]
    printed = [p.key for p in layout.fields]
    # printed fields keep the requested order; together with the omitted N/A fields they are the selection
    assert printed == [k for k in F.DEFAULT_FIELDS if k not in layout.omitted_fields]
    assert set(printed) | set(layout.omitted_fields) == set(F.DEFAULT_FIELDS)
    if show_na:
        assert printed == list(F.DEFAULT_FIELDS) and layout.omitted_fields == ()


def test_04160_has_no_mock_mark_but_demo(snapshot, font):
    layout = build(snapshot, font, ("FIA01", "9875513-04160"))
    assert layout.element("band_text").text == DEMO
    assert [p.key for p in layout.fields] == ["voltage", "label_date"]


def test_04161_zero_and_none_printed(snapshot, font):
    layout = build(snapshot, font, ("FIA01", "9875513-04161"),
                   fields=("label_version", "other_certifications", "model"))
    values = {p.key: p.value.text for p in layout.fields}
    assert values == {"label_version": "0", "other_certifications": "NONE"}
    assert layout.omitted_fields == ("model",)


def test_04162_long_text_wraps_and_shrinks(snapshot, font):
    for lang in ("en", "zh-TW"):
        layout = build(snapshot, font, ("FIA01", "9875513-04162"), lang=lang)
        check_invariants(layout, font)
        assert layout.field_size == 2.1 and W_FONT_REDUCED in [w.code for w in layout.warnings]
        pn = next(p for p in layout.fields if p.key == "part_number")
        assert len(pn.value.lines) == 3
        assert "".join(l.text for l in pn.value.lines) == "MOCK-PN-0162.ABCDEFGHIJKLMNOPQRSTUV/REV-0001-LONG-PART-NUMBER"
        model = next(p for p in layout.fields if p.key == "model")
        assert "".join(l.text for l in model.value.lines) == "MOCK-長型號-LONG-MODEL-NAME-0162"


@pytest.mark.parametrize("key", KEYS, ids=[k[1] for k in KEYS])
def test_all_fields_with_na_overflow_is_refused(snapshot, font, key):
    # 13 rows do not fit template B even at 2.0 mm: refused, nothing is cut.
    with pytest.raises(LayoutOverflowError) as exc:
        build(snapshot, font, key, fields=F.SELECTABLE_FIELDS, show_na=True)
    assert exc.value.details[0]["element"].startswith("field:")
    assert exc.value.details[0]["min_size_mm"] == 2.0


def test_unbreakable_value_overflow(make_snapshot, font):
    snap = make_snapshot([legacy_record(manufacturer="X" * 200)])
    with pytest.raises(LayoutOverflowError) as exc:
        build(snap, font, ("FIA01", "9875513-04158"), fields=("manufacturer",))
    assert exc.value.details[0]["element"] == "field:manufacturer"


@pytest.mark.parametrize("which", ["product_type", "product_sn"])
def test_identifier_overflow(make_snapshot, font, which):
    rec = legacy_record()
    rec[which] = "W" * 64
    snap = make_snapshot([rec])
    with pytest.raises(LayoutOverflowError) as exc:
        build(snap, font, (rec["product_type"], rec["product_sn"]), fields=())
    assert exc.value.details[0]["element"] == which


def test_long_identifier_shrinks_but_stays_whole(make_snapshot, font):
    rec = legacy_record(sn="9875513-04158-ABCDEFGHIJ-0123456789")
    layout = build(make_snapshot([rec]), font, ("FIA01", rec["product_sn"]))
    check_invariants(layout, font)
    sn = layout.element("product_sn")
    assert sn.text == rec["product_sn"] and len(sn.lines) == 1 and 2.0 <= sn.size < 3.4


def test_missing_glyph_refused(make_snapshot, font):
    snap = make_snapshot([legacy_record(manufacturer="Demo \U0001F600 Co.")])
    with pytest.raises(MissingGlyphError) as exc:
        build(snap, font, ("FIA01", "9875513-04158"), fields=("manufacturer",))
    assert exc.value.missing == {"field_value:manufacturer": ("\U0001F600",)}
    # the same record without that field selected is fine
    build(snap, font, ("FIA01", "9875513-04158"), fields=("voltage",))


def test_mixed_chinese_english_text(make_snapshot, font):
    snap = make_snapshot([legacy_record(manufacturer="示範公司 Demo Co.（模擬）", model="型號-A1")])
    layout = build(snap, font, ("FIA01", "9875513-04158"), lang="zh-TW", fields=("model", "manufacturer"))
    check_invariants(layout, font)
    assert {p.key: p.value.text for p in layout.fields} == {
        "model": "型號-A1", "manufacturer": "示範公司 Demo Co.（模擬）"}


def test_no_optional_fields(snapshot, font):
    layout = build(snapshot, font, fields=())
    check_invariants(layout, font)
    assert layout.fields == () and layout.field_size == 2.6


@pytest.mark.parametrize("kw", [
    {"dpi": 150}, {"dpi": "300"}, {"lang": "fr"}, {"show_na": "yes"}, {"fields": ["colour"]},
    {"fields": ["product_sn"]}, {"base_url": "ftp://x"}, {"base_url": "http://h/?a=1"},
])
def test_invalid_requests(snapshot, font, kw):
    with pytest.raises(InvalidRequestError):
        build(snapshot, font, **kw)


def test_nonexistent_product(snapshot, font):
    with pytest.raises(ProductNotFoundError):
        build(snapshot, font, ("FIA01", "9875513-09999"))


def test_lan_base_url_no_loopback_warning(snapshot, font):
    layout = build(snapshot, font, base_url="http://192.168.100.200:8001")
    assert layout.qr.url == "http://192.168.100.200:8001/FIA01/9875513-04158"
    assert layout.qr.version == 4 and len(layout.qr.matrix) == 41
    assert W_QR_LOOPBACK not in [w.code for w in layout.warnings]


def test_deterministic_and_dpi_independent_text(snapshot, font):
    a = build(snapshot, font, ("FIA01", "9875513-04162"))
    assert a == build(snapshot, font, ("FIA01", "9875513-04162"))
    b = build(snapshot, font, ("FIA01", "9875513-04162"), dpi=600)
    strip = lambda L: [e for e in L.elements if not isinstance(e, QrElement)]
    assert strip(a) == strip(b) and a.qr.matrix == b.qr.matrix


def test_template_b_fixed_coordinates(snapshot, font):
    layout = build(snapshot, font, dpi=300)
    assert (layout.width_px, layout.height_px) == (1181, 945)
    assert layout.element("demo_band").box == Box(2.0, 71.0, 96.0, 7.0)
    assert layout.element("header_rule").box == Box(3.0, 9.2, 94.0, 0.3)
    qr = layout.qr
    assert qr.area == Box(3.0, 11.0, 32.0, 32.0)
    assert (qr.x_px, qr.y_px, qr.size_px, qr.module_px) == (39, 134, 370, 10)
    assert isinstance(layout.element("demo_band"), RectElement) and layout.element("demo_band").fill == "black"
    assert layout.element("band_text").color == "white"
