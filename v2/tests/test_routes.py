"""Web routing tests via TestClient (no real server, no network port).

Covers D-03..D-06, D-08..D-11, D-15, T-01..T-03, T-06, T-08, T-12.
"""

import json
import re

import pytest
from fastapi.testclient import TestClient

from v2.app.main import create_app
from v2.app.repository import JsonLabelRepository
from v2.tests.conftest import DEMO_DATA_FILE, fixture_records, make_record, write_json

DEMO_RECORDS = json.loads(DEMO_DATA_FILE.read_text(encoding="utf-8"))
LEAK_MARKERS = ("Traceback", "DataUnavailableError", "products.json", 'File "', "record #", ".py")


def field(html: str, name: str) -> str:
    m = re.search(rf'data-field="{name}">([^<]*)<', html)
    assert m, f"field {name} not found"
    return m.group(1)


def assert_no_leak(html: str, *extra: str) -> None:
    for marker in LEAK_MARKERS + extra:
        assert marker not in html, f"error page leaks {marker!r}"


# D-03 / D-04 / D-05 / D-06 on all 5 demo records
@pytest.mark.parametrize("rec", DEMO_RECORDS, ids=[r["product_sn"] for r in DEMO_RECORDS])
def test_D03_D04_D05_D06_each_demo_record(demo_client, rec):
    r = demo_client.get(f"/{rec['product_type']}/{rec['product_sn']}")
    assert r.status_code == 200
    html = r.text
    assert field(html, "product_type") == rec["product_type"]
    assert field(html, "product_sn") == rec["product_sn"]
    # D-04: yyyy-mm-dd, equal to the data
    assert re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", field(html, "label_date"))
    assert field(html, "label_date") == rec["label_date"]
    # D-05: "N V" with original precision
    assert field(html, "voltage") == f"{rec['voltage']} V"
    # D-06: neutral placeholder only (V2-A: ul_status "not_provided" is shown as N/A)
    assert field(html, "ul_information") == "N/A"


def test_D03_records_differ(demo_client):
    pages = {r["product_sn"]: demo_client.get(f"/FIA01/{r['product_sn']}").text for r in DEMO_RECORDS}
    voltages = {sn: field(h, "voltage") for sn, h in pages.items()}
    assert voltages == {
        "9875513-04158": "3.6 V",
        "9875513-04159": "3.60 V",
        "9875513-04160": "3.8 V",
        "9875513-04161": "12.8 V",
        "9875513-04162": "48 V",
    }


def test_D06_placeholder_zh_tw_and_no_misleading_words(demo_client):
    html = demo_client.get("/FIA01/9875513-04158?lang=zh-TW").text
    assert field(html, "ul_information") == "N/A"  # V2-A: same neutral N/A in zh-TW
    for lang in ("en", "zh-TW"):
        page = demo_client.get(f"/FIA01/9875513-04158?lang={lang}").text
        for word in ("Pending", "pending", "Certified", "certified", "Verification", "已認證", "審查中"):
            assert word not in page


def test_demo_notice_shown(demo_client):
    en = demo_client.get("/FIA01/9875513-04158").text
    zh = demo_client.get("/FIA01/9875513-04158?lang=zh-TW").text
    assert "V2 Demo" in en and "V1 Demo" not in en
    assert "V2 Demo" in zh and "示範資料" in zh and "V1 Demo" not in zh


# D-07 (automated part only): viewport + stylesheet
def test_D07_viewport_and_css(demo_client):
    html = demo_client.get("/FIA01/9875513-04158").text
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in html
    assert '<link rel="stylesheet" href="/static/css/label.css">' in html
    css = demo_client.get("/static/css/label.css")
    # V2-A layout: <600 single column, 600-959 single column centered, >=960 two columns.
    assert css.status_code == 200
    assert "@media (min-width: 600px)" in css.text and "@media (min-width: 960px)" in css.text
    assert "grid-template-columns: 1fr 1fr" in css.text
    assert "<script" not in html  # core content needs no JavaScript
    assert "http://" not in html and "https://" not in html  # no CDN / external links


# D-08 invalid S/N
@pytest.mark.parametrize(
    "path",
    ["/FIA01/0000000-00000", "/FIA01/9875513-0415", "/FIA01/9875513-041580", "/fia01/9875513-04158",
     "/FIA01/9875513_04158", "/FIA01/" + "A" * 65, "/FIA01/%3Cscript%3E", "/FIA01/9875513%2004158"],
)
def test_D08_invalid_sn_returns_404(client, path):
    r = client.get(path)
    assert r.status_code == 404
    assert "Product not found" in r.text
    for marker in ('data-field="voltage"', "2026-11-30", "3.6 V", "3.60 V"):
        assert marker not in r.text  # never shows another product's data


def test_D08_404_echo_is_escaped(client):
    # Single path segment, so the 404 page echoes it back (escaped).
    r = client.get("/FIA01/%3Cscript%3Ealert(1)")
    assert r.status_code == 404
    assert "<script>" not in r.text
    assert "&lt;script&gt;alert(1)" in r.text


def test_D08_404_zh_tw(client):
    r = client.get("/FIA01/0000000-00000?lang=zh-TW")
    assert r.status_code == 404 and "查無產品資料" in r.text


# D-11 invalid ProductType
@pytest.mark.parametrize("ptype", ["FIA99", "TEST03", "fia01", "FIA01X", "FIA_01"])
def test_D11_invalid_type_returns_404(client, ptype):
    assert client.get(f"/{ptype}/9875513-04158").status_code == 404


# T-06 same S/N, different type -> composite key
def test_T06_same_sn_different_type(client):
    a = client.get("/FIA01/9875513-04158").text
    b = client.get("/TEST02/9875513-04158").text
    assert field(a, "voltage") == "3.6 V" and field(a, "label_date") == "2026-11-30"
    assert field(b, "voltage") == "99.125 V" and field(b, "label_date") == "2027-01-15"
    assert client.get("/TEST02/9875513-04159").status_code == 404


# D-09 data update with the same URL, no restart
def test_D09_update_visible_without_restart(client, data_file):
    url = "/FIA01/9875513-04158"
    assert field(client.get(url).text, "voltage") == "3.6 V"
    records = fixture_records()
    records[0].update(voltage="3.65", label_date="2027-02-28")
    write_json(data_file, records)
    html = client.get(url).text
    assert field(html, "voltage") == "3.65 V"
    assert field(html, "label_date") == "2027-02-28"


# D-10 data separation: swap the data, the page follows
def test_D10_page_follows_replaced_data(tmp_path):
    p = write_json(tmp_path / "other.json", [
        make_record(product_type="ZZ9", product_sn="SAMPLE-777", label_date="2030-01-02", voltage="7.250"),
    ])
    with TestClient(create_app(data_file=p)) as c:
        html = c.get("/ZZ9/SAMPLE-777").text
        assert field(html, "product_type") == "ZZ9"
        assert field(html, "product_sn") == "SAMPLE-777"
        assert field(html, "label_date") == "2030-01-02"
        assert field(html, "voltage") == "7.250 V"
        assert c.get("/FIA01/9875513-04158").status_code == 404


# T-01 invalid JSON at startup -> refuse to start
@pytest.mark.parametrize("content", ["not json", "[]x", json.dumps([make_record(), make_record()])])
def test_T01_startup_refused_on_invalid_data(tmp_path, content):
    p = tmp_path / "bad.json"
    p.write_text(content, encoding="utf-8")
    with pytest.raises(RuntimeError, match="startup aborted"):
        with TestClient(create_app(data_file=p)):
            pass


def test_T01_T04_startup_refused_on_missing_file(tmp_path):
    with pytest.raises(RuntimeError, match="cannot read data file"):
        with TestClient(create_app(data_file=tmp_path / "missing.json")):
            pass


# T-02 / T-03 / T-04 runtime failure -> 503, then recovery -> 200
def test_T02_T03_runtime_invalid_then_recover(client, data_file, tmp_path):
    url = "/FIA01/9875513-04158"
    assert client.get(url).status_code == 200

    data_file.write_text('[{"product_sn": "broken"', encoding="utf-8")
    r = client.get(url)
    assert r.status_code == 503
    assert "Label data temporarily unavailable" in r.text
    assert 'data-field="voltage"' not in r.text and "3.6 V" not in r.text  # no stale data
    assert_no_leak(r.text, str(tmp_path))
    assert client.get("/FIA01/9875513-04159").status_code == 503

    write_json(data_file, fixture_records())
    r = client.get(url)
    assert r.status_code == 200 and field(r.text, "voltage") == "3.6 V"


def test_T02_runtime_invalid_record_gives_503(client, data_file):
    write_json(data_file, fixture_records() + [make_record(product_sn="X-1", voltage="-1")])
    assert client.get("/FIA01/9875513-04158").status_code == 503


def test_T04_runtime_missing_file_gives_503(client, data_file, tmp_path):
    data_file.unlink()
    r = client.get("/FIA01/9875513-04158")
    assert r.status_code == 503
    assert_no_leak(r.text, str(tmp_path))


# T-08 language
@pytest.mark.parametrize("q", ["", "?lang=fr", "?lang=zh-tw", "?lang=ZH-TW", "?lang=", "?lang=%3Cx%3E"])
def test_T08_unsupported_language_falls_back_to_en(demo_client, q):
    html = demo_client.get(f"/FIA01/9875513-04158{q}").text
    assert '<html lang="en">' in html
    assert field(html, "ul_information") == "N/A"
    # N/A is language neutral, so prove the English fallback with English labels instead.
    assert "Label Date" in html and "Product Identification" in html and "標籤日期" not in html


def test_T08_zh_tw(demo_client):
    html = demo_client.get("/FIA01/9875513-04158?lang=zh-TW").text
    assert '<html lang="zh-TW">' in html and "標籤日期" in html
    assert 'href="?lang=en"' in html and 'href="?lang=zh-TW"' in html  # relative links


def test_no_cookies_and_headers(demo_client):
    r = demo_client.get("/FIA01/9875513-04158")
    assert "set-cookie" not in r.headers
    assert r.headers["cache-control"] == "no-store"
    assert "noindex" in r.headers["x-robots-tag"]


# T-12 / 500: unexpected errors do not leak internals
class ExplodingRepository(JsonLabelRepository):
    def get(self, product_type, product_sn):
        raise ValueError(r"secret detail C:\internal\path\products.json")


def test_T12_500_page_no_leak(data_file):
    app = create_app(repository=ExplodingRepository(data_file))
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/FIA01/9875513-04158")
    assert r.status_code == 500
    assert "An unexpected error occurred" in r.text
    assert_no_leak(r.text, "secret detail", "internal", "ValueError")


# D-15 data exposure
EXPOSURE_PATHS = [
    "/", "/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect",
    "/data", "/data/products.json", "/products.json", "/FIA01", "/FIA01/",
    "/static", "/static/", "/static/../data/products.json",
    "/static/%2e%2e/data/products.json", "/static/..%2fdata/products.json",
    "/static/%2e%2e%2fdata%2fproducts.json", "/static/%252e%252e/data/products.json",
    "/static/..%5cdata%5cproducts.json", "/static/..%5c..%5cdata%5cproducts.json",
    "/static/css/../../../data/products.json", "/static/css/%2e%2e/%2e%2e/%2e%2e/data/products.json",
    "/FIA01/9875513-04158/../../data/products.json", "/FIA01/..%2fdata%2fproducts.json",
    "/%2e%2e/data/products.json", "/app/main.py", "/static/../app/main.py",
]


@pytest.mark.parametrize("path", EXPOSURE_PATHS)
def test_D15_no_data_exposure(client, path):
    r = client.get(path)
    assert r.status_code == 404, f"{path} -> {r.status_code}"
    for marker in ('"product_sn"', '"label_date"', '"voltage"', "ul_status", "openapi", "swagger", "import "):
        assert marker not in r.text


def test_D15_method_not_allowed_is_html_without_leak(client):
    r = client.post("/FIA01/9875513-04158")
    assert r.status_code == 405
    assert_no_leak(r.text)
