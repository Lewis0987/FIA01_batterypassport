"""V2-A UI tests: 8-card layout, N/A / NONE display, language menu, safety of the page.

NONE, zero and list values have no real data source yet (V2-B). They are exercised here
through presentation fixtures only (presentation.build_cards overrides); this does not
mean V2-B is done.
"""

import json
import re
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from v2.app import presentation
from v2.app.main import create_app
from v2.app.models import Label
from v2.app.repository import JsonLabelRepository
from v2.tests.conftest import DEMO_DATA_FILE, fixture_records, make_record, write_json

URL = "/FIA01/9875513-04158"
# V2-B: 04158 now carries Mock Data; 04160 stays in the legacy 8-key format (all new fields N/A).
LEGACY_URL = "/FIA01/9875513-04160"
DEMO_RECORDS = json.loads(DEMO_DATA_FILE.read_text(encoding="utf-8"))
# JSON key(s) behind each UI field (value + unit pairs map to one field; UL is always N/A).
FIELD_SOURCE = {
    "rated_capacity": ("rated_capacity", "rated_capacity_unit"),
    "mass": ("mass", "mass_unit"),
    "voltage": ("voltage", "voltage_unit"),
    "ul_information": (),
}

CARD_ORDER = ["identification", "label", "manufacturing", "specifications",
              "certification", "safety", "environmental", "documents"]
CARD_FIELDS = {
    "identification": ["product_type", "product_sn", "model", "part_number"],
    "label": ["label_date", "label_version", "last_updated"],
    "manufacturing": ["manufacturing_place", "manufacturing_date", "manufacturer"],
    "specifications": ["voltage", "rated_capacity", "mass", "chemistry"],
    "certification": ["ul_information", "other_certifications"],
    "safety": ["safety_precautions", "extinguishing_agent", "hazardous_substances"],
    "environmental": ["disposal_recycling", "collection_symbols"],
    "documents": ["documents"],
}
DATA_FIELDS = {"product_type", "product_sn", "label_date", "voltage"}
ALL_FIELDS = [f for c in CARD_ORDER for f in CARD_FIELDS[c]]
NA_FIELDS = [f for f in ALL_FIELDS if f not in DATA_FIELDS]

EN_TITLES = ["Product Identification", "Label Information", "Manufacturing Information",
             "Product Specifications", "Certification Information", "Safety Information",
             "Environmental Information", "Related Documents"]
ZH_TITLES = ["產品識別", "標籤資訊", "製造資訊", "產品規格", "認證資訊", "安全資訊", "環境資訊", "相關文件"]
LEAK_MARKERS = ("Traceback", "DataUnavailableError", "products.json", 'File "', "record #", ".py")


def cards_in(html):
    return re.findall(r'data-card="([a-z]+)"', html)


def card_html(html, key):
    m = re.search(rf'<section class="info-card" data-card="{key}".*?</section>', html, re.S)
    assert m, f"card {key} not found"
    return m.group(0)


def cell(html, name):
    """(state, inner html) of one field value."""
    m = re.search(rf'data-state="([a-z]+)" data-field="{name}">(.*?)</dd>', html, re.S)
    assert m, f"field {name} not found"
    return m.group(1), m.group(2)


def demo_label():
    return JsonLabelRepository(DEMO_DATA_FILE).get("FIA01", "9875513-04158")


def legacy_html(client, lang="en"):
    return client.get(f"{LEGACY_URL}?lang={lang}").text


@pytest.fixture
def with_overrides(monkeypatch):
    """Presentation fixture: inject display values without touching the data file or model."""
    def apply(**overrides):
        original = presentation.build_cards
        monkeypatch.setattr(presentation, "build_cards", lambda label: original(label, overrides))
    return apply


# 1. eight cards, fixed order
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_eight_cards_in_order(demo_client, lang):
    assert cards_in(demo_client.get(f"{URL}?lang={lang}").text) == CARD_ORDER


# 2. fields inside each card, fixed order
def test_card_fields_in_order(demo_client):
    html = demo_client.get(URL).text
    for key in CARD_ORDER:
        assert re.findall(r'data-field="([a-z_]+)"', card_html(html, key)) == CARD_FIELDS[key]
    assert re.findall(r'data-field="([a-z_]+)"', html) == ALL_FIELDS  # each field exactly once


# 3. fields without data show N/A
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_unprovided_fields_show_na(demo_client, lang):
    html = demo_client.get(f"{LEGACY_URL}?lang={lang}").text  # V2-B: legacy-format record
    for name in NA_FIELDS:
        assert cell(html, name) == ("na", "N/A"), name
    assert "NONE" not in html  # a legacy record has no empty lists


# 4. every card is shown even when all of its fields are empty
def test_empty_cards_still_shown(demo_client):
    html = demo_client.get(LEGACY_URL).text  # V2-B: legacy-format record
    for key in ("manufacturing", "safety", "environmental", "documents", "certification"):
        block = card_html(html, key)
        assert 'data-state="value"' not in block and 'data-state="na"' in block
    assert len(re.findall(r'<section class="info-card"', html)) == 8


# 5. existing data is shown unchanged, for every demo record
@pytest.mark.parametrize("rec", DEMO_RECORDS, ids=[r["product_sn"] for r in DEMO_RECORDS])
def test_existing_data_shown(demo_client, rec):
    html = demo_client.get(f"/{rec['product_type']}/{rec['product_sn']}").text
    assert cell(html, "product_type") == ("value", rec["product_type"])
    assert cell(html, "product_sn") == ("value", rec["product_sn"])
    assert cell(html, "label_date") == ("value", rec["label_date"])
    assert cell(html, "voltage") == ("value", f"{rec['voltage']} V")


# 6. NONE (confirmed empty list) differs from N/A (missing) - presentation fixture
def test_none_versus_na_fixture(demo_client, with_overrides):
    with_overrides(documents=[], other_certifications=[], model=None)
    html = demo_client.get(LEGACY_URL).text  # V2-B: legacy record, so untouched fields stay N/A
    assert cell(html, "documents") == ("none", "NONE")
    assert cell(html, "other_certifications") == ("none", "NONE")
    assert cell(html, "model") == ("na", "N/A")
    assert cell(html, "part_number") == ("na", "N/A")


def test_classify_rules():
    assert presentation.classify("x", None).state == "na"
    assert presentation.classify("x", []).state == "none"
    assert presentation.classify("x", ()).state == "none"
    assert presentation.classify("x", "").state == "na"
    assert presentation.classify("x", "   ").state == "na"
    assert presentation.classify("x", ["a", "b"]).items == ("a", "b")
    with pytest.raises(TypeError):
        presentation.classify("x", False)


# 7. zero is a valid value, never N/A
@pytest.mark.parametrize("zero", [0, 0.0, "0", "0.00", Decimal("0")])
def test_zero_is_not_empty(zero):
    f = presentation.classify("mass", zero)
    assert f.state == "value" and f.text == str(zero)


def test_zero_rendered_as_value(demo_client, with_overrides):
    with_overrides(mass=0, rated_capacity="0")
    html = demo_client.get(URL).text
    assert cell(html, "mass") == ("value", "0")
    assert cell(html, "rated_capacity") == ("value", "0")


def test_list_values_are_plain_text(demo_client, with_overrides):
    with_overrides(collection_symbols=["Sample A", "<b>x</b>"])
    block = card_html(demo_client.get(URL).text, "environmental")
    state, inner = cell(block, "collection_symbols")
    assert state == "value" and "<li>Sample A</li>" in inner
    assert "&lt;b&gt;x&lt;/b&gt;" in inner and "<b>" not in inner  # escaped, no markup injection
    assert "<a " not in block


# 8. the real view model never invents data
def test_view_model_has_only_real_data():
    # Original test ID kept. V2-B: 04158 (most fields filled) shows exactly what its JSON provides.
    _assert_view_model_matches_json(next(r for r in DEMO_RECORDS if r["product_sn"] == "9875513-04158"))


@pytest.mark.parametrize("rec", DEMO_RECORDS, ids=[r["product_sn"] for r in DEMO_RECORDS])
def test_view_model_matches_json_for_every_record(rec):
    _assert_view_model_matches_json(rec)


def _assert_view_model_matches_json(rec):
    # V2-B: a field shows a value only when the data file provides one; nothing is invented.
    label = JsonLabelRepository(DEMO_DATA_FILE).get(rec["product_type"], rec["product_sn"])
    cards = presentation.build_cards(label)
    states = {f.key: f.state for c in cards for f in c.fields}
    provided = {f for f in ALL_FIELDS
                if f != "ul_information" and rec.get(FIELD_SOURCE.get(f, (f,))[0]) not in (None, [])}
    assert {k for k, s in states.items() if s == "value"} == provided
    assert {k for k, s in states.items() if s == "none"} == {f for f in ALL_FIELDS if rec.get(f) == []}
    assert DATA_FIELDS <= provided and states["ul_information"] == "na"
    assert [c.key for c in cards] == CARD_ORDER


def test_ul_not_provided_shows_na_but_model_keeps_status():
    label = Label(**make_record())
    assert label.ul_status == "not_provided"
    states = {f.key: f.state for c in presentation.build_cards(label) for f in c.fields}
    assert states["ul_information"] == "na"


def test_unknown_override_rejected():
    with pytest.raises(KeyError):
        presentation.build_cards(demo_label(), {"ul_logo": "x"})


# 9. English / Traditional Chinese
def test_english_texts(demo_client):
    html = demo_client.get(URL).text
    assert '<html lang="en">' in html
    for title in EN_TITLES + ["Product Type", "Product S/N", "Voltage", "Label Date", "Documents"]:
        assert title in html
    assert "V2 Demo" in html and "Digital Product Label" in html


def test_zh_tw_texts(demo_client):
    html = demo_client.get(f"{URL}?lang=zh-TW").text
    assert '<html lang="zh-TW">' in html
    for title in ZH_TITLES + ["產品類別", "產品序號", "電壓", "標籤日期", "電子產品標籤"]:
        assert title in html
    for title in EN_TITLES:
        assert title not in html


# 10. language dropdown keeps ?lang= and needs no JavaScript
@pytest.mark.parametrize("lang, current", [("en", "English"), ("zh-TW", "繁體中文")])
def test_language_dropdown(demo_client, lang, current):
    html = demo_client.get(f"{URL}?lang={lang}").text
    menu = re.search(r'<details class="lang-menu">.*?</details>', html, re.S).group(0)
    assert "<summary" in menu and f'<span class="lang-current">{current}</span>' in menu
    assert re.findall(r'href="([^"]+)"', menu) == ["?lang=en", "?lang=zh-TW"]
    assert re.findall(r'<a href="\?lang=([^"]+)"[^>]*aria-current="true"', menu) == [lang]
    assert "<script" not in html and "onclick" not in html.lower()


# 11. no external resources, no JavaScript, icons are inline SVG
def test_no_external_resources(demo_client):
    html = demo_client.get(URL).text
    for bad in ("http://", "https://", "//cdn", "<script", "<img", "<iframe", "<object", "<embed", "@import"):
        assert bad not in html
    assert re.findall(r'<link[^>]*>', html) == ['<link rel="stylesheet" href="/static/css/label.css">']
    # Refinement: card title icons removed; only the language menu keeps its 2 inline SVG icons.
    menu = re.search(r'<details class="lang-menu">.*?</details>', html, re.S).group(0)
    assert html.count("<svg") == 2 and menu.count("<svg") == 2 and "<use" not in html
    css = demo_client.get("/static/css/label.css").text
    for bad in ("http://", "https://", "@import", "url("):
        assert bad not in css


# 12. no fake certification marks, document links or download buttons
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_no_fake_marks_or_document_links(demo_client, lang):
    html = demo_client.get(f"{URL}?lang={lang}").text
    links = re.findall(r'<a\s[^>]*href="([^"]*)"', html)
    assert links == ["?lang=en", "?lang=zh-TW"]  # language links only
    for bad in ("download", ".pdf", "<button", "®", "™", "Listed", "Certified", "certified",
                "Compliant", "已認證", "符合", "<img"):
        assert bad not in html
    # V2-B: 04158 lists Mock document titles; they must be plain text items, never links.
    state, inner = cell(html, "documents")
    titles = next(r for r in DEMO_RECORDS if r["product_sn"] == "9875513-04158")["documents"]
    assert state == "value" and re.findall(r"<li>([^<]*)</li>", inner) == titles
    assert "<a" not in inner and "href" not in inner and "http" not in inner
    assert cell(legacy_html(demo_client, lang), "documents") == ("na", "N/A")
    assert cell(card_html(html, "certification"), "other_certifications") == ("na", "N/A")


# 13. error pages use the V2 layout and show no product data
def _error_pages(client, data_file):
    pages = {
        404: client.get("/FIA01/0000000-00000"),
        405: client.post(URL),
    }
    data_file.write_text('[{"broken": ', encoding="utf-8")
    pages[503] = client.get(URL)
    return pages


def test_error_pages_use_v2_layout(client, data_file):
    for status, r in _error_pages(client, data_file).items():
        html = r.text
        assert r.status_code == status
        assert 'class="site-header"' in html and 'class="lang-menu"' in html
        assert "V2 Demo" in html and 'class="site-footer"' in html
        assert f'class="info-card error-card" data-status="{status}"' in html
        assert "data-card=" not in html and 'data-field="voltage"' not in html


class ExplodingRepository(JsonLabelRepository):
    def get(self, product_type, product_sn):
        raise ValueError(r"secret detail C:\internal\path\products.json")


@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_error_pages_do_not_leak(client, data_file, lang):
    pages = _error_pages(client, data_file)
    write_json(data_file, fixture_records())  # startup is fail-closed, so restore valid data first
    with TestClient(create_app(repository=ExplodingRepository(data_file)), raise_server_exceptions=False) as c:
        pages[500] = c.get(f"{URL}?lang={lang}")
    for status, r in pages.items():
        assert r.status_code == status
        for marker in LEAK_MARKERS + ("secret detail", "internal", "ValueError", str(data_file.parent)):
            assert marker not in r.text, (status, marker)


# 14. URL, status codes and security headers are unchanged by the new UI
@pytest.mark.parametrize("q", ["", "?lang=en", "?lang=zh-TW"])
def test_url_and_security_headers(demo_client, q):
    r = demo_client.get(f"{URL}{q}")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "noindex" in r.headers["x-robots-tag"]
    assert "set-cookie" not in r.headers
    assert demo_client.get("/static/css/label.css").headers["cache-control"] == "no-store"


# 15. UI refinement: stacked fields, primary Product Type, no duplicate title, quiet N/A
def test_fields_are_stacked_name_then_value(demo_client):
    html = demo_client.get(URL).text
    rows = re.findall(r'<div class="field[^"]*">\s*<dt>([^<]+)</dt>\s*<dd class="value[^"]*" data-state="[a-z]+" '
                      r'data-field="([a-z_]+)"', html)
    assert [f for _, f in rows] == ALL_FIELDS  # every field: one <dt> name directly above its <dd> value
    assert "field-row" not in html  # old left/right row layout is gone


def test_product_type_is_primary_value(demo_client):
    html = demo_client.get(URL).text
    block = card_html(html, "identification")
    assert re.search(r'<div class="field field-primary">\s*<dt>Product Type</dt>\s*'
                     r'<dd class="value" data-state="value" data-field="product_type">FIA01</dd>', block)
    assert html.count("field-primary") == 1
    order = re.findall(r'data-field="([a-z_]+)"', block)
    assert order.index("product_type") < order.index("product_sn")  # S/N shown below the type


def test_no_duplicate_identification_title_outside_cards(demo_client):
    html = demo_client.get(URL).text
    main = re.search(r'<main class="page">(.*?)</main>', html, re.S).group(1)
    before_cards = main.split('<div class="cards">', 1)[0]
    assert "9875513-04158" not in before_cards and "FIA01" not in before_cards
    assert "product-title" not in html and "<h1" not in html
    assert html.count(">9875513-04158<") == 1  # S/N appears once, inside its card


def test_card_titles_have_no_icons(demo_client):
    html = demo_client.get(f"{URL}?lang=zh-TW").text
    titles = re.findall(r'<h2 class="info-card-title" id="card-[a-z]+">(.*?)</h2>', html, re.S)
    assert titles == ZH_TITLES  # plain text titles, no <svg> or other markup


def test_refined_visual_tokens(demo_client):
    css = demo_client.get("/static/css/label.css").text
    assert "--bg: #eef4f2;" in css and "--teal: #0b7a70;" in css
    assert re.search(r"\.info-card-title \{[^}]*font-weight: 700;[^}]*color: var\(--teal\);", css)
    assert re.search(r"\.field-primary dd \{[^}]*font-size: 1\.75rem;", css)
    assert re.search(r"\.field dd\.value-empty \{[^}]*color: var\(--muted\);[^}]*font-weight: 400;", css)
    assert ".field-row + .field-row" not in css  # no per-row divider lines


def _contrast(hex1, hex2):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    a, b = sorted((lum(hex1), lum(hex2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def test_quiet_colors_stay_readable(demo_client):
    css = demo_client.get("/static/css/label.css").text
    tokens = dict(re.findall(r"--([a-z-]+): (#[0-9a-f]{6});", css))
    for name in ("muted", "label", "teal", "text"):
        assert _contrast(tokens[name], tokens["surface"]) >= 4.5, name  # WCAG AA on white cards
    assert _contrast(tokens["text"], tokens["surface"]) > _contrast(tokens["muted"], tokens["surface"])
