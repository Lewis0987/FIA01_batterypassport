"""V3 Frontend vs V2 SSR sources: texts, card layout, CSS, language menu, field mapping; no change to V2 / data.

The rendered comparison (5 products x 2 languages, real V2 SSR output vs the V3 view model) needs a JavaScript engine;
it is run by the V3-P4 acceptance tool and by the browser checks of V3-P4-B. These tests pin the shared sources.
"""

import hashlib
import json
import re

from v2.app import i18n, presentation
from v3.app.schema import PUBLIC_FIELDS

from .conftest import CORE_JS, CSS, PAGE, PAGE_JS, REAL_DATA_FILE, REAL_DATA_SHA256, V2_CSS, js_block

V3_ONLY_KEYS = {"loading", "retry", "error_network_title", "error_network_body", "error_timeout_title",
                "error_timeout_body", "error_invalid_title", "error_invalid_body"}
DEMO = {
    "en": "V3 Demo — sample data only, not actual product information.",
    "zh-TW": "V3 Demo — 僅為示範資料，非正式產品資訊。",
}


def test_texts_equal_v2_except_demo_notice_and_v3_states():
    v3 = js_block("I18N")
    assert sorted(v3) == sorted(i18n.SUPPORTED_LANGS)
    for lang in i18n.SUPPORTED_LANGS:
        v2s = i18n.STRINGS[lang]
        assert set(v3[lang]) == set(v2s) | V3_ONLY_KEYS, lang
        for k, v in v2s.items():
            if k != "demo_notice":
                assert v3[lang][k] == v, f"{lang} {k}"
        assert v3[lang]["demo_notice"] == DEMO[lang]
        assert all(isinstance(v3[lang][k], str) and v3[lang][k].strip() for k in V3_ONLY_KEYS)


def test_demo_notice_keeps_the_v2_meaning():
    v3 = js_block("I18N")
    for lang in i18n.SUPPORTED_LANGS:
        v2_text = i18n.STRINGS[lang]["demo_notice"]
        assert v2_text.startswith("V2 Demo — ")
        assert v3[lang]["demo_notice"] == "V3" + v2_text[2:]       # same sentence, only the version differs
        assert v3[lang]["mock_notice"] == i18n.STRINGS[lang]["mock_notice"]


def test_card_layout_equals_v2():
    layout = js_block("LAYOUT")
    assert [(c, tuple(f)) for c, f in layout] == list(presentation.CARD_LAYOUT)
    assert sum(len(f) for _, f in layout) == 22


def test_public_fields_equal_the_api_schema():
    assert tuple(js_block("FIELDS")) == PUBLIC_FIELDS
    assert len(PUBLIC_FIELDS) == 26


def test_api_fields_to_display_fields_mapping():
    core = CORE_JS.read_text(encoding="utf-8")
    m = re.search(r"function displayValues\(data\) \{\s*return \{(.*?)\};\s*\}", core, re.S)
    assert m
    body = m.group(1)
    keys = re.findall(r"^\s*([a-z_]+):", body, re.M)
    assert keys == list(presentation.FIELD_KEYS)                  # 22 display fields, V2 order
    used = set(re.findall(r"data\.([a-z_]+)", body))
    # 24 API fields feed the 22 card values; ul_status is checked by validateData (only "not_provided") and shown as
    # the fixed N/A of ul_information; is_mock_data feeds the Demo banner (buildView), not a card
    assert used == set(PUBLIC_FIELDS) - {"is_mock_data", "ul_status"}
    assert "data.is_mock_data === true ? t.mock_notice : null" in core
    for pair in ("withUnit(data.voltage, data.voltage_unit)", "withUnit(data.rated_capacity, data.rated_capacity_unit)",
                 "withUnit(data.mass, data.mass_unit)", "formatLastUpdated(data.last_updated)"):
        assert pair in body
    assert "ul_information: null" in body and 'data.ul_status !== "not_provided"' in core


def test_language_menu_matches_v2():
    page = PAGE.read_text(encoding="utf-8")
    for code in i18n.SUPPORTED_LANGS:
        assert f'<a href="?lang={code}" lang="{code}" data-lang="{code}">{i18n.LANG_NAMES[code]}</a>' in page
    core = CORE_JS.read_text(encoding="utf-8")
    assert 'var DEFAULT_LANG = "en";' in core and i18n.DEFAULT_LANG == "en"
    assert 'var SUPPORTED_LANGS = ["en", "zh-TW"];' in core
    assert 'var PRIMARY_FIELD = "product_type";' in core and presentation.PRIMARY_FIELD == "product_type"


def test_css_is_the_v2_css_plus_v3_states():
    v2 = V2_CSS.read_bytes()
    v3 = CSS.read_bytes()
    assert v3.startswith(v2)
    extra = v3[len(v2):].decode("utf-8")
    assert "V3 CSR additions" in extra
    for sel in (".state-message", ".retry-button"):
        assert sel in extra
    assert "@media (min-width: 960px)" in v2.decode("utf-8") and "@media (min-width: 600px)" in v2.decode("utf-8")


def test_markup_classes_match_v2_template():
    page_js = PAGE_JS.read_text(encoding="utf-8")
    for cls in ('"cards"', '"info-card"', '"info-card-title"', '"fields"', '"field field-primary"', '"field"',
                '"value"', '"value value-empty"', '"value-list"', '"mock-notice"', '"info-card error-card"',
                '"error-title"', '"error-body"'):
        assert cls in page_js, cls
    v2_label = (presentation.__file__.replace("presentation.py", "templates/label.html"))
    v2_text = open(v2_label, encoding="utf-8").read()  # noqa: SIM115 - read only
    for attr in ('data-card="', 'data-state="value"', 'data-field="', 'class="value-list"', 'data-mock="true"'):
        assert attr in v2_text


def test_files_are_utf8_lf_without_bom():
    for p in (PAGE, CSS, CORE_JS, PAGE_JS):
        b = p.read_bytes()
        assert not b.startswith(b"\xef\xbb\xbf") and b"\r" not in b, p.name
        b.decode("utf-8")


def test_real_products_json_unchanged():
    assert hashlib.sha256(REAL_DATA_FILE.read_bytes()).hexdigest() == REAL_DATA_SHA256
    json.loads(REAL_DATA_FILE.read_text(encoding="utf-8-sig"))
