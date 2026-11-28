"""V2-B data layer tests: 28-key JSON model, legacy compatibility, five Mock Data scenarios,
validation rules, fail-closed behaviour, same-URL updates and QR URLs.

Error and update cases use temporary fixture files only; the real Mock Data file is read only.
"""

import html as htmlmod
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from tools import gen_qr
from v2.app import presentation
from v2.app.main import create_app
from v2.app.models import LIST_LIMITS, TEXT_LIMITS, Label
from v2.app.repository import DataUnavailableError, JsonLabelRepository
from v2.tests.conftest import DEMO_DATA_FILE, make_record, write_json

ROOT = Path(__file__).resolve().parents[2]
V1_DATA_FILE = ROOT / "v1" / "data" / "products.json"
DOC_FILE = ROOT / "v2" / "docs" / "DATA_FORMAT.md"
MOCK = {r["product_sn"]: r for r in json.loads(DEMO_DATA_FILE.read_text(encoding="utf-8"))}
V1 = {r["product_sn"]: r for r in json.loads(V1_DATA_FILE.read_text(encoding="utf-8"))}

LEGACY_KEYS = ["product_sn", "product_type", "label_date", "voltage", "voltage_unit",
               "ul_status", "ul_number", "ul_info"]
NEW_KEYS = ["model", "part_number", "label_version", "last_updated", "manufacturing_place",
            "manufacturing_date", "manufacturer", "rated_capacity", "rated_capacity_unit", "mass",
            "mass_unit", "chemistry", "other_certifications", "safety_precautions", "extinguishing_agent",
            "hazardous_substances", "disposal_recycling", "collection_symbols", "documents"]
# UI field -> JSON key(s). UL is shown from ul_status (always N/A in V2).
FIELD_TO_KEYS = {f: (f,) for f in presentation.FIELD_KEYS}
FIELD_TO_KEYS.update({
    "voltage": ("voltage", "voltage_unit"),
    "rated_capacity": ("rated_capacity", "rated_capacity_unit"),
    "mass": ("mass", "mass_unit"),
    "ul_information": ("ul_status", "ul_number", "ul_info"),
})
LIST_FIELDS = list(LIST_LIMITS)
MOCK_MARKERS = ("Demo", "DEMO", "Mock", "MOCK", "示範", "模擬")
# Free text whose value must be visibly fictitious (label_version, dates, units, numbers excluded).
LABELLED_TEXT_KEYS = ["model", "part_number", "manufacturing_place", "manufacturer", "chemistry",
                      "extinguishing_agent", "disposal_recycling"] + LIST_FIELDS


def page(client, sn, lang="en"):
    return client.get(f"/FIA01/{sn}?lang={lang}").text


def cell(html, name):
    m = re.search(rf'data-state="([a-z]+)" data-field="{name}">(.*?)</dd>', html, re.S)
    assert m, f"field {name} not found"
    return m.group(1), m.group(2)


def items(inner):
    return [htmlmod.unescape(x) for x in re.findall(r"<li>(.*?)</li>", inner, re.S)]


def expected(rec, field):
    """(state, text or list) the page must show for one UI field of one JSON record."""
    if field == "ul_information":
        return ("na", "N/A")
    keys = FIELD_TO_KEYS[field]
    value = rec.get(keys[0])
    if value is None:
        return ("na", "N/A")
    if isinstance(value, list):
        return ("none", "NONE") if value == [] else ("value", value)
    if len(keys) == 2:
        return ("value", f"{value} {rec[keys[1]]}")
    if field == "last_updated":
        return ("value", presentation.format_last_updated(Label(**rec).last_updated))
    return ("value", value)


def shown(html, field):
    state, inner = cell(html, field)
    return (state, items(inner)) if "<ul" in inner else (state, htmlmod.unescape(inner))


@pytest.fixture
def tmp_client(tmp_path):
    """Client on a temporary copy of the Mock Data (safe to modify)."""
    path = tmp_path / "mock.json"
    path.write_text(DEMO_DATA_FILE.read_text(encoding="utf-8"), encoding="utf-8")
    with TestClient(create_app(data_file=path)) as c:
        yield c, path


def write_records(path, records):
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- A. model / file structure
def test_model_has_28_json_keys():
    keys = list(Label.model_fields)
    assert len(keys) == 28
    assert keys[:8] == LEGACY_KEYS and keys[8:27] == NEW_KEYS and keys[27] == "is_mock_data"


def test_every_ui_field_maps_to_json_keys():
    assert len(presentation.FIELD_KEYS) == 22
    mapped = {k for keys in FIELD_TO_KEYS.values() for k in keys}
    assert mapped == set(LEGACY_KEYS) | set(NEW_KEYS)  # 27 data keys; is_mock_data is not a UI field
    assert set(presentation.label_values(Label(**make_record()))) == set(presentation.FIELD_KEYS)


def test_legacy_v1_file_loads_with_v2_model():
    labels = JsonLabelRepository(V1_DATA_FILE).load_all()  # read only
    assert len(labels) == 5
    for label in labels.values():
        assert all(getattr(label, k) is None for k in NEW_KEYS) and label.is_mock_data is False
        states = [f.state for c in presentation.build_cards(label) for f in c.fields]
        assert states.count("value") == 4 and states.count("na") == 18


def test_mock_file_keeps_identity_dates_voltages_and_ul():
    assert list(MOCK) == list(V1)  # same five products, same order
    for sn, rec in MOCK.items():
        assert {k: rec[k] for k in LEGACY_KEYS} == V1[sn]


def test_04160_is_exact_legacy_record():
    rec = MOCK["9875513-04160"]
    assert list(rec) == LEGACY_KEYS and rec == V1["9875513-04160"]


def test_mock_flag_per_record():
    assert {sn: r.get("is_mock_data") for sn, r in MOCK.items()} == {
        "9875513-04158": True, "9875513-04159": True, "9875513-04160": None,
        "9875513-04161": True, "9875513-04162": True}


def test_mock_texts_are_visibly_fictitious():
    for sn, rec in MOCK.items():
        for key in LABELLED_TEXT_KEYS:
            values = rec.get(key) or []
            for text in values if isinstance(values, list) else [values]:
                assert any(m in text for m in MOCK_MARKERS), (sn, key, text)


def test_mock_data_has_no_real_claims_or_links():
    text = DEMO_DATA_FILE.read_text(encoding="utf-8")
    for bad in ("http", "www.", "://", ".pdf", "IEC", "UN 38", "UL ", "E000", "®", "™", "certified",
                "Certified", "compliant", "Compliant", "approved", "Approved", "符合", "認證通過",
                "已認證", "Li-ion", "lithium", "Lithium", "Pending", "Verification"):
        assert bad not in text, bad
    assert all(r["ul_status"] == "not_provided" and r["ul_number"] is None for r in MOCK.values())


# ---------------------------------------------------------------- B. five scenarios on the page
@pytest.mark.parametrize("sn", list(MOCK))
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_every_field_matches_json(demo_client, sn, lang):
    html = page(demo_client, sn, lang)
    for field in presentation.FIELD_KEYS:
        assert shown(html, field) == expected(MOCK[sn], field), (sn, field)


def test_04158_most_fields_filled(demo_client):
    html = page(demo_client, "9875513-04158")
    states = [cell(html, f)[0] for f in presentation.FIELD_KEYS]
    assert states.count("value") == 20 and states.count("na") == 2  # UL + other_certifications
    assert cell(html, "manufacturer") == ("value", "Demo Manufacturer Co. (Mock Data)")


def test_04159_partial_fields(demo_client):
    html = page(demo_client, "9875513-04159")
    filled = {f for f in presentation.FIELD_KEYS if cell(html, f)[0] == "value"}
    assert filled == {"product_type", "product_sn", "model", "label_date", "label_version",
                      "manufacturer", "voltage", "rated_capacity"}
    assert cell(html, "rated_capacity") == ("value", "2.5 Ah")


@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_04160_legacy_page_keeps_demo_notice_and_18_na(demo_client, lang):
    html = page(demo_client, "9875513-04160", lang)
    assert [cell(html, f)[0] for f in presentation.FIELD_KEYS].count("na") == 18
    assert 'class="demo-notice"' in html and "V2 Demo" in html  # still clearly a Demo page
    assert 'data-mock="true"' not in html  # legacy record carries no mock flag


def test_04161_null_empty_list_and_zero(demo_client):
    html = page(demo_client, "9875513-04161")
    for f in ("other_certifications", "hazardous_substances", "collection_symbols", "documents"):
        assert cell(html, f) == ("none", "NONE"), f
    assert cell(html, "label_version") == ("value", "0")  # valid zero, not N/A
    for f in ("model", "part_number", "last_updated", "manufacturer", "rated_capacity", "mass",
              "safety_precautions", "disposal_recycling"):
        assert cell(html, f) == ("na", "N/A"), f


def test_04162_long_text_and_mixed_language(demo_client):
    rec = MOCK["9875513-04162"]
    html = page(demo_client, "9875513-04162", "zh-TW")
    assert len(rec["disposal_recycling"]) > 400
    assert shown(html, "disposal_recycling") == ("value", rec["disposal_recycling"])  # complete, not cut
    assert "\n" in cell(html, "disposal_recycling")[1]  # line break kept (CSS white-space: pre-line)
    assert cell(html, "manufacturer")[1].startswith("示範製造股份有限公司")
    assert cell(html, "part_number") == ("value", rec["part_number"])


@pytest.mark.parametrize("sn", list(MOCK))
def test_mock_notice_only_on_mock_records(demo_client, sn):
    for lang in ("en", "zh-TW"):
        html = page(demo_client, sn, lang)
        assert ("V2 Demo" in html) and ('class="demo-notice"' in html)  # page-wide notice everywhere
        assert (MOCK_NOTICE[lang] in html) == bool(MOCK[sn].get("is_mock_data"))


# ---------------------------------------------------------------- Mock notice = 2nd line of the Demo banner
MOCK_NOTICE = {"en": "Mock Data — For demonstration purposes only.", "zh-TW": "模擬資料 — 僅供功能展示使用。"}
DEMO_NOTICE = {"en": "V2 Demo — sample data only, not actual product information.",
               "zh-TW": "V2 Demo — 僅為示範資料，非正式產品資訊。"}
OLD_MOCK_NOTICE = ("every value on this page is fictitious", "本頁所有內容皆為虛構的測試資料")
BANNER_RE = re.compile(r'<p class="demo-notice">.*?</p>', re.S)


def banners(html):
    return BANNER_RE.findall(html)


@pytest.mark.parametrize("lang", ["en", "zh-TW"])
@pytest.mark.parametrize("sn", [sn for sn, r in MOCK.items() if r.get("is_mock_data")])
def test_mock_notice_is_second_line_of_demo_banner(demo_client, sn, lang):
    html = page(demo_client, sn, lang)
    assert banners(html) == [f'<p class="demo-notice">{DEMO_NOTICE[lang]}'
                             f'<span class="mock-notice" data-mock="true">{MOCK_NOTICE[lang]}</span></p>']
    assert html.count(MOCK_NOTICE[lang]) == 1 and html.count("mock-notice") == 1 and html.count("data-mock") == 1
    assert MOCK_NOTICE[lang] not in html.split("<main", 1)[1]  # not repeated in the page body
    assert len(re.findall(r'data-card="', html)) == 8 and len(re.findall(r'data-field="', html)) == 22


@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_legacy_04160_demo_banner_stays_single_line(demo_client, lang):
    html = page(demo_client, "9875513-04160", lang)
    assert banners(html) == [f'<p class="demo-notice">{DEMO_NOTICE[lang]}</p>']  # same markup as before V2-B
    assert "mock-notice" not in html and "data-mock" not in html and MOCK_NOTICE[lang] not in html


@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_error_pages_demo_banner_single_line_without_mock(tmp_client, lang):
    c, path = tmp_client
    pages = [c.get(f"/FIA01/0000000-00000?lang={lang}")]
    path.write_text("{ broken", encoding="utf-8")
    pages.append(c.get(f"/FIA01/9875513-04158?lang={lang}"))
    assert [r.status_code for r in pages] == [404, 503]
    for r in pages:
        assert banners(r.text) == [f'<p class="demo-notice">{DEMO_NOTICE[lang]}</p>']
        assert "mock-notice" not in r.text and MOCK_NOTICE[lang] not in r.text


def test_old_mock_notice_text_removed(demo_client):
    for sn in MOCK:
        for lang in ("en", "zh-TW"):
            html = page(demo_client, sn, lang)
            assert not any(old in html for old in OLD_MOCK_NOTICE)
            assert '<p class="mock-notice"' not in html


def test_mock_notice_css_keeps_banner_style(demo_client):
    css = demo_client.get("/static/css/label.css").text
    assert ".demo-notice .mock-notice { display: block; }" in css  # own line, inherits the banner style
    assert css.count(".mock-notice") == 1  # no separate colours / sizes for the Mock line
    banner = re.search(r"\.demo-notice \{(.*?)\}", css, re.S).group(1)
    for decl in ("background: var(--notice-bg);", "color: var(--notice-text);", "font-size: 0.875rem;",
                 "text-align: center;", "padding: 8px 16px;"):
        assert decl in banner


def test_last_updated_display_shows_offset():
    assert presentation.format_last_updated(Label(**make_record(
        last_updated="2026-11-30T10:00:00+08:00")).last_updated) == "2026-11-30 10:00 (UTC+08:00)"
    assert presentation.format_last_updated(Label(**make_record(
        last_updated="2026-01-02T23:59:59-05:30")).last_updated) == "2026-01-02 23:59 (UTC-05:30)"
    assert presentation.format_last_updated(None) is None


def test_value_and_unit_keep_original_precision(demo_client):
    assert cell(page(demo_client, "9875513-04158"), "mass") == ("value", "45.50 g")
    assert cell(page(demo_client, "9875513-04158"), "rated_capacity") == ("value", "2600 mAh")
    assert cell(page(demo_client, "9875513-04162"), "mass") == ("value", "1.25 kg")


def test_list_items_in_order_as_plain_text(demo_client):
    html = page(demo_client, "9875513-04158")
    state, inner = cell(html, "safety_precautions")
    assert state == "value" and items(inner) == MOCK["9875513-04158"]["safety_precautions"]
    assert "<a" not in inner and "href" not in inner


def test_data_values_are_html_escaped(tmp_client):
    client, path = tmp_client
    recs = json.loads(path.read_text(encoding="utf-8"))
    recs[0].update(manufacturer="Demo <script>alert(1)</script> (Mock)", hazardous_substances=["Demo <b>x</b>"])
    write_records(path, recs)
    html = page(client, "9875513-04158")
    assert "<script>alert(1)" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<b>x</b>" not in html and "&lt;b&gt;x&lt;/b&gt;" in html


# ---------------------------------------------------------------- C. validation rules
INVALID = {
    "model_blank": {"model": ""},
    "model_whitespace": {"model": "   "},
    "model_too_long": {"model": "M" * (TEXT_LIMITS["model"] + 1)},
    "model_line_break": {"model": "Demo\nModel"},
    "model_control_char": {"model": "Demo\x07"},
    "model_number_type": {"model": 123},
    "part_number_space": {"part_number": "MOCK PN"},
    "part_number_non_ascii": {"part_number": "料號-1"},
    "label_version_too_long": {"label_version": "v" * 17},
    "label_version_number_type": {"label_version": 0},
    "last_updated_no_offset": {"last_updated": "2026-11-30T10:00:00"},
    "last_updated_z_suffix": {"last_updated": "2026-11-30T10:00:00Z"},
    "last_updated_date_only": {"last_updated": "2026-11-30"},
    "last_updated_bad_hour": {"last_updated": "2026-11-30T25:00:00+08:00"},
    "manufacturing_date_slash": {"manufacturing_date": "2026/11/20"},
    "manufacturing_date_not_calendar": {"manufacturing_date": "2026-02-30"},
    "capacity_without_unit": {"rated_capacity": "2600"},
    "unit_without_capacity": {"rated_capacity_unit": "mAh"},
    "capacity_unknown_unit": {"rated_capacity": "10", "rated_capacity_unit": "Wh"},
    "capacity_zero": {"rated_capacity": "0", "rated_capacity_unit": "mAh"},
    "capacity_number_type": {"rated_capacity": 2600, "rated_capacity_unit": "mAh"},
    "mass_negative": {"mass": "-1", "mass_unit": "g"},
    "mass_exponent": {"mass": "1e3", "mass_unit": "g"},
    "mass_comma": {"mass": "45,5", "mass_unit": "g"},
    "mass_unknown_unit": {"mass": "5", "mass_unit": "mg"},
    "list_given_as_string": {"other_certifications": "Demo cert (Mock)"},
    "list_item_number": {"hazardous_substances": [1]},
    "list_nested": {"collection_symbols": [["DEMO"]]},
    "list_item_blank": {"safety_precautions": [" "]},
    "list_duplicate_items": {"hazardous_substances": ["Demo A", "Demo A"]},
    "documents_too_many": {"documents": [f"Demo doc {i}" for i in range(LIST_LIMITS["documents"][0] + 1)]},
    "symbols_too_many": {"collection_symbols": [f"DEMO-{i}" for i in range(LIST_LIMITS["collection_symbols"][0] + 1)]},
    "hazardous_too_many": {"hazardous_substances": [f"Demo {i}" for i in range(LIST_LIMITS["hazardous_substances"][0] + 1)]},
    "documents_url": {"documents": ["https://example.invalid/demo"]},
    "documents_www": {"documents": ["www.example.invalid"]},
    "documents_scheme": {"documents": ["file://demo"]},
    "documents_pdf_name": {"documents": ["Demo manual.pdf"]},
    "safety_item_too_long": {"safety_precautions": ["s" * 201]},
    "disposal_too_long": {"disposal_recycling": "d" * 501},
    "manufacturer_too_long": {"manufacturer": "m" * 201},
    "is_mock_string": {"is_mock_data": "true"},
    "is_mock_number": {"is_mock_data": 1},
    "is_mock_null": {"is_mock_data": None},
    "unknown_key_typo": {"manufaturer": "Demo (Mock)"},
}


@pytest.mark.parametrize("extra", INVALID.values(), ids=INVALID.keys())
def test_invalid_v2b_value_rejected(extra):
    with pytest.raises(ValidationError):
        Label(**make_record(**extra))


VALID = {
    "omitted_new_keys": {},
    "explicit_nulls": dict.fromkeys(NEW_KEYS),
    "empty_lists": {k: [] for k in LIST_FIELDS},
    "label_version_zero": {"label_version": "0"},
    "model_at_limit": {"model": "M" * TEXT_LIMITS["model"]},
    "disposal_at_limit_multiline": {"disposal_recycling": "Demo\n" + "d" * (TEXT_LIMITS["disposal_recycling"] - 5)},
    "documents_at_limit": {"documents": [f"Demo doc {i}" for i in range(LIST_LIMITS["documents"][0])]},
    "symbols_at_limit": {"collection_symbols": [f"DEMO-{i}" for i in range(LIST_LIMITS["collection_symbols"][0])]},
    "chinese_text": {"manufacturer": "示範製造（模擬）", "chemistry": "示範化學（模擬）"},
    "negative_offset": {"last_updated": "2026-01-02T23:59:59-05:30"},
    "small_decimal_capacity": {"rated_capacity": "0.001", "rated_capacity_unit": "Ah"},
    "mass_in_kg": {"mass": "1000", "mass_unit": "kg"},
    "mock_flag_false": {"is_mock_data": False},
}


@pytest.mark.parametrize("extra", VALID.values(), ids=VALID.keys())
def test_valid_v2b_value_accepted(extra):
    label = Label(**make_record(**extra))
    for key, value in extra.items():
        if key not in ("last_updated", "manufacturing_date"):
            assert getattr(label, key) == value


def test_documented_limits_match_model():
    doc = DOC_FILE.read_text(encoding="utf-8")
    for key, (max_items, max_len) in LIST_LIMITS.items():
        assert re.search(rf"\| `{key}` \|[^\n]*最多 {max_items} 項[^\n]*每項 1～{max_len} 字", doc), key
    for key, max_len in TEXT_LIMITS.items():
        assert re.search(rf"\| `{key}` \|[^\n]*1～{max_len} 字", doc), key


# ---------------------------------------------------------------- D. fail-closed, updates, identity
def test_one_bad_record_rejects_whole_file_then_recovers(tmp_client):
    client, path = tmp_client
    good = path.read_text(encoding="utf-8")
    recs = json.loads(good)
    recs[3]["rated_capacity"] = "100"  # unit missing in one record only
    write_records(path, recs)
    for sn in MOCK:
        r = client.get(f"/FIA01/{sn}")
        assert r.status_code == 503 and "data-field" not in r.text and "Demo Manufacturer" not in r.text
    path.write_text(good, encoding="utf-8")
    assert all(client.get(f"/FIA01/{sn}").status_code == 200 for sn in MOCK)


def test_same_url_shows_updated_mock_data(tmp_client):
    client, path = tmp_client
    url = "/FIA01/9875513-04159"
    assert cell(client.get(url).text, "mass") == ("na", "N/A")
    recs = json.loads(path.read_text(encoding="utf-8"))
    recs[1].update(mass="12.5", mass_unit="g", manufacturer="Demo Manufacturer Updated (Mock)")
    write_records(path, recs)
    html = client.get(url).text
    assert cell(html, "mass") == ("value", "12.5 g")
    assert cell(html, "manufacturer") == ("value", "Demo Manufacturer Updated (Mock)")


def test_unknown_key_in_file_gives_503_without_leak(tmp_client):
    client, path = tmp_client
    recs = json.loads(path.read_text(encoding="utf-8"))
    recs[0]["manufaturer"] = "Demo typo (Mock)"
    write_records(path, recs)
    r = client.get("/FIA01/9875513-04158")
    assert r.status_code == 503
    for leak in ("manufaturer", "Demo typo", "record #", "products", "Traceback"):
        assert leak not in r.text


def test_duplicate_identity_rejected_with_new_fields(tmp_path):
    p = write_json(tmp_path / "dup.json", [make_record(model="Demo A (Mock)"), make_record(model="Demo B (Mock)")])
    with pytest.raises(DataUnavailableError, match="duplicate key"):
        JsonLabelRepository(p).load_all()


def test_duplicate_json_key_in_new_field_rejected(tmp_path):
    p = tmp_path / "dupkey.json"
    body = json.dumps(make_record())[:-1] + ', "model": "Demo A", "model": "Demo B"}'
    p.write_text(f"[{body}]", encoding="utf-8")
    with pytest.raises(DataUnavailableError, match="duplicate JSON key 'model'"):
        JsonLabelRepository(p).load_all()


def test_startup_refused_on_invalid_mock_file(tmp_path):
    p = write_json(tmp_path / "bad.json", [make_record(mass="5")])  # mass without unit
    with pytest.raises(RuntimeError, match="startup aborted"):
        with TestClient(create_app(data_file=p)):
            pass


# ---------------------------------------------------------------- E. QR URL unchanged
def test_qr_urls_unchanged_and_resolve(demo_client):
    for sn, rec in MOCK.items():
        url = gen_qr.build_product_url("http://localhost:8001", rec["product_type"], sn)
        assert url == f"http://localhost:8001/FIA01/{sn}"
        assert demo_client.get(url.removeprefix("http://localhost:8001")).status_code == 200
