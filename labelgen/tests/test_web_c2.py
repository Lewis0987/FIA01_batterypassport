"""C2: Web UI (TestClient only, no server). Read-only on the real data; data-change tests use a copy."""

import base64
import hashlib
import io
import json
import re
import shutil

import pytest
import zxingcpp
from fastapi.testclient import TestClient
from PIL import Image

from labelgen.app import fields as F
from labelgen.app.config import DEFAULT_FONT_PATH, LabelGenConfig
from labelgen.app.data import load_snapshot
from labelgen.app.fonts import LabelFont
from labelgen.app.layout import build_layout
from labelgen.app.render import render
from labelgen.app.templates import TEMPLATES
from labelgen.web import __main__ as web_main
from labelgen.web.app import HOST, MAX_BODY_BYTES, PORT, create_app
from tools import gen_qr

from .conftest import BASE, KEYS, ROOT, V2_DATA, legacy_record
from .output_check import check_pdf_structure, read_pdf, read_svg

ORIGIN = {"Origin": "http://127.0.0.1:8002"}
URL = "http://127.0.0.1:8002"
MAX_URL = "https://labels.example.com/" + "a" * 173


def settings(sn="9875513-04158", template="B", **kw):
    s = {"product_type": "FIA01", "product_sn": sn, "template": template, "dpi": 300, "lang": "en",
         "fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE[template]), "show_na": False, "base_url": BASE}
    s.update(kw)
    return s


def cfg(data_file=V2_DATA, font=DEFAULT_FONT_PATH):
    return LabelGenConfig(data_file=data_file, font_path=font, font_index=0, base_url="http://localhost:8001")


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(cfg()), base_url=URL)


@pytest.fixture
def tmp_client(tmp_path):
    data = tmp_path / "products.json"
    shutil.copyfile(V2_DATA, data)
    return TestClient(create_app(cfg(data)), base_url=URL), data


def preview(c, s, ok=True):
    r = c.post("/api/preview", json=s, headers=ORIGIN)
    if ok:
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True
    return r


def download(c, s, p, fmt):
    return c.post("/api/download", json={**s, "format": fmt, "preview_token": p["preview_token"],
                                         "data_sha256": p["data_sha256"]}, headers=ORIGIN)


def png_of(data_url):
    assert data_url.startswith("data:image/png;base64,")
    return base64.b64decode(data_url.split(",", 1)[1])


def core(s, fmt, font=None, data=V2_DATA):
    font = font or LabelFont(DEFAULT_FONT_PATH)
    layout = build_layout(load_snapshot(data), s["product_type"], s["product_sn"], font=font,
                          template=TEMPLATES[s["template"]], dpi=s["dpi"], lang=s["lang"], base_url=s["base_url"],
                          fields=tuple(s["fields"]), show_na=s["show_na"])
    return layout, render(layout, font, fmt)


# --- page, static files, meta --------------------------------------------------------------

def test_index_page(client):
    r = client.get("/")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    html = r.text
    assert "ETICA" in html and "Label Generator" in html and "NOT FOR PRODUCTION" in html
    # F1 fix: the inline empty favicon "data:," is the only addition (exact list, nothing external)
    assert re.findall(r'(?:src|href)="([^"]+)"', html) == ["data:,", "/static/app.css", "/?ui=en", "/?ui=zh-TW",
                                                           "/static/app.js"]
    assert not re.search(r'(src|href)="(https?:)?//', html)                 # nothing external
    zh = client.get("/?ui=zh-TW").text
    assert 'lang="zh-TW"' in zh and "產品標籤產生器" in zh and "版型" in zh
    assert 'lang="en"' in client.get("/?ui=fr").text


def test_static_files_have_no_external_resources(client):
    js = client.get("/static/app.js")
    css = client.get("/static/app.css")
    assert js.status_code == css.status_code == 200
    for text in (js.text, css.text):
        assert "://" not in text and "url(" not in text and "@import" not in text
    assert ".innerHTML" not in js.text and ".outerHTML" not in js.text and "eval(" not in js.text
    assert "state.seq" in js.text and "key(s) !== key(settings())" in js.text   # stale responses ignored


def test_meta(client):
    m = client.get("/api/meta").json()
    assert m["ok"] and m["data_sha256"] == hashlib.sha256(V2_DATA.read_bytes()).hexdigest()
    assert [(p["product_type"], p["product_sn"]) for p in m["products"]] == KEYS
    assert {p["product_sn"]: p["is_mock_data"] for p in m["products"]}["9875513-04160"] is False
    assert [(t["id"], t["width_mm"], t["height_mm"], t["qr_area_mm"]) for t in m["templates"]] == [
        ("A", 60.0, 40.0, 24.0), ("B", 100.0, 80.0, 32.0), ("C", 50.0, 100.0, 34.0)]
    assert {t["id"]: tuple(t["default_fields"]) for t in m["templates"]} == F.DEFAULT_FIELDS_BY_TEMPLATE
    assert m["selectable_fields"] == list(F.SELECTABLE_FIELDS)
    assert m["field_names"]["zh-TW"]["model"] == "型號" and m["field_names"]["en"]["mass"] == "Mass"
    assert m["dpi"] == [203, 300, 600] and m["default_base_url"] == "http://localhost:8001"


# --- preview ---------------------------------------------------------------------------------

@pytest.mark.parametrize("key", KEYS, ids=[k[1][-5:] for k in KEYS])
@pytest.mark.parametrize("template", ["A", "B", "C"])
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
def test_preview_uses_the_real_renderer(client, key, template, lang):
    s = settings(key[1], template, lang=lang)
    p = preview(client, s).json()
    png = png_of(p["image"])
    layout, expected = core(s, "png")
    assert png == expected and p["png_sha256"] == hashlib.sha256(png).hexdigest()
    img = Image.open(io.BytesIO(png))
    assert img.size == (layout.width_px, layout.height_px) == (p["label"]["width_px"], p["label"]["height_px"])
    assert [r.text for r in zxingcpp.read_barcodes(img)] == [f"{BASE}/{key[0]}/{key[1]}"]
    assert p["qr"]["url"] == layout.qr.url and p["qr"]["module_px"] == layout.qr.module_px
    assert p["qr"]["size_mm"] == round(layout.qr.box.w, 4) and p["qr"]["quiet_zone_modules"] == 4
    assert p["label"]["printed_fields"] == [f.key for f in layout.fields]
    assert p["label"]["is_mock_data"] == (key[1] != "9875513-04160")
    assert p["settings"]["fields"] == list(F.DEFAULT_FIELDS_BY_TEMPLATE[template])
    assert {w["code"] for w in p["warnings"]} >= {"QR_BASE_URL_LOOPBACK"} and p["qr"]["loopback"]


@pytest.mark.parametrize("dpi, size", [(203, (480, 320)), (300, (709, 472)), (600, (1417, 945))])
def test_preview_dpi(client, dpi, size):
    p = preview(client, settings(template="A", dpi=dpi)).json()
    assert (p["label"]["width_px"], p["label"]["height_px"]) == size and p["label"]["dpi"] == dpi
    assert Image.open(io.BytesIO(png_of(p["image"]))).info["dpi"] == pytest.approx((dpi, dpi), abs=0.01)


def test_na_none_zero(client):
    sel = ["label_version", "other_certifications", "model"]
    hidden = preview(client, settings("9875513-04161", fields=sel)).json()["label"]
    assert hidden["printed_fields"] == ["label_version", "other_certifications"] and hidden["omitted_fields"] == ["model"]
    s = settings("9875513-04161", fields=sel, show_na=True)
    shown = preview(client, s).json()
    assert shown["label"]["printed_fields"] == sel and shown["label"]["omitted_fields"] == []
    layout, png = core(s, "png")
    assert png_of(shown["image"]) == png
    assert {p.key: p.value.text for p in layout.fields} == {"label_version": "0", "other_certifications": "NONE",
                                                          "model": "N/A"}


def test_template_defaults_and_custom_fields(client):
    for t in "ABC":
        assert preview(client, settings(template=t)).json()["settings"]["fields"] == list(F.DEFAULT_FIELDS_BY_TEMPLATE[t])
    p = preview(client, settings(fields=["voltage"])).json()
    assert p["label"]["printed_fields"] == ["voltage"]


# --- downloads and consistency ------------------------------------------------------------

@pytest.mark.parametrize("template", ["A", "B", "C"])
def test_downloads_equal_preview_and_core(client, template):
    s = settings(template=template, lang="zh-TW")
    p = preview(client, s).json()
    layout, _ = core(s, "png")
    expected_name = f"{template}_FIA01_9875513-04158_zh-TW_300dpi"
    for fmt, media in (("png", "image/png"), ("svg", "image/svg+xml"), ("pdf", "application/pdf")):
        r = download(client, s, p, fmt)
        assert r.status_code == 200 and r.headers["content-type"].startswith(media)
        assert r.headers["content-disposition"] == f'attachment; filename="{expected_name}.{fmt}"'
        assert r.headers["cache-control"] == "no-store"
        assert r.content == core(s, fmt)[1]
        if fmt == "png":
            assert hashlib.sha256(r.content).hexdigest() == p["png_sha256"]
        if fmt == "pdf":
            assert check_pdf_structure(r.content)["objects"] == 5
            assert read_pdf(r.content)["image"].tobytes() == Image.open(io.BytesIO(png_of(p["image"]))).tobytes()
        if fmt == "svg":
            assert read_svg(r.content)["root"].get("width") == f"{layout.width_mm:g}mm"
            assert "sandbox" in r.headers["content-security-policy"]


def test_qr_only_files(client):
    s = settings("9875513-04162", template="C")
    p = preview(client, s).json()
    url = f"{BASE}/FIA01/9875513-04162"
    ref_png, ref_svg = io.BytesIO(), io.BytesIO()
    q = gen_qr.make_qr(url)
    q.save(ref_png, kind="png", scale=gen_qr.PNG_SCALE, border=gen_qr.QR_BORDER)
    q.save(ref_svg, kind="svg", scale=gen_qr.SVG_SCALE, border=gen_qr.QR_BORDER)
    r_png, r_svg = download(client, s, p, "qr-png"), download(client, s, p, "qr-svg")
    assert r_png.status_code == r_svg.status_code == 200
    assert r_png.content == ref_png.getvalue() == png_of(p["qr_image"]) and r_svg.content == ref_svg.getvalue()
    assert r_png.headers["content-disposition"] == 'attachment; filename="QR_FIA01_9875513-04162.png"'
    assert [x.text for x in zxingcpp.read_barcodes(Image.open(io.BytesIO(r_png.content)))] == [url]
    layout, _ = core(s, "png")
    assert tuple(tuple(bool(v) for v in row) for row in q.matrix_iter(border=4)) == layout.qr.matrix


def test_changed_settings_need_new_preview(client):
    s = settings()
    p = preview(client, s).json()
    for change in ({"dpi": 600}, {"template": "A", "fields": ["voltage"]}, {"lang": "zh-TW"}, {"show_na": True},
                   {"fields": ["voltage"]}, {"base_url": "http://192.168.1.10:8001"}, {"product_sn": "9875513-04159"}):
        r = download(client, {**s, **change}, p, "png")
        assert r.status_code == 409 and r.json()["error"]["code"] == "PREVIEW_STALE"
        assert r.json()["error"]["details"] == "settings_changed"
    assert download(client, s, p, "png").status_code == 200        # unchanged settings still valid


def test_forged_or_foreign_token_refused(client):
    s = settings()
    p = preview(client, s).json()
    forged = {**p, "preview_token": hashlib.sha256(b"x").hexdigest()}
    assert download(client, s, forged, "png").status_code == 409
    other = TestClient(create_app(cfg()), base_url=URL)               # other server process = other secret
    assert download(other, s, p, "png").status_code == 409
    assert preview(client, s).json()["preview_token"] == p["preview_token"]   # same settings + data: same token


def test_data_update_invalidates_preview(tmp_client):
    c, data = tmp_client
    s = settings()
    p = preview(c, s).json()
    records = json.loads(data.read_text(encoding="utf-8"))
    records[1]["voltage"] = "3.70"                                    # another product changes: new data version
    data.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    r = download(c, s, p, "pdf")
    assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed"
    assert "changed" in r.json()["error"]["message"]
    p2 = preview(c, s).json()
    assert p2["data_sha256"] != p["data_sha256"] and p2["preview_token"] != p["preview_token"]
    records[0]["voltage"] = "3.9"                                     # this product changes: label changes
    data.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    assert download(c, s, p2, "png").status_code == 409
    p3 = preview(c, s).json()
    assert p3["png_sha256"] != p2["png_sha256"]
    assert download(c, s, p3, "png").status_code == 200
    assert V2_DATA.read_bytes() != data.read_bytes()                  # the real file was never touched


# --- errors -------------------------------------------------------------------------------

@pytest.mark.parametrize("change, status, code", [
    ({"template": "D"}, 400, "INVALID_REQUEST"), ({"dpi": 150}, 400, "INVALID_REQUEST"),
    ({"dpi": "300"}, 400, "INVALID_REQUEST"), ({"lang": "fr"}, 400, "INVALID_REQUEST"),
    ({"fields": ["colour"]}, 400, "INVALID_REQUEST"), ({"fields": ["model", "model"]}, 400, "INVALID_REQUEST"),
    ({"fields": ["product_sn"]}, 400, "INVALID_REQUEST"), ({"fields": ["model"] * 14}, 400, "INVALID_REQUEST"),
    ({"show_na": "yes"}, 400, "INVALID_REQUEST"), ({"base_url": "ftp://x"}, 400, "INVALID_REQUEST"),
    ({"base_url": "http://h/?a=1"}, 400, "INVALID_REQUEST"), ({"base_url": "http://u:p@h"}, 400, "INVALID_REQUEST"),
    ({"base_url": "x" * 201}, 400, "INVALID_REQUEST"), ({"product_sn": "../etc"}, 400, "INVALID_REQUEST"),
    ({"product_sn": "9875513-09999"}, 404, "PRODUCT_NOT_FOUND"), ({"product_type": "FIA02"}, 404, "PRODUCT_NOT_FOUND"),
    ({"extra": 1}, 400, "INVALID_REQUEST"),
    ({"product_sn": "9875513-04162", "template": "A", "show_na": True}, 422, "LAYOUT_OVERFLOW"),
    ({"product_sn": "9875513-04162", "template": "A", "fields": ["part_number"]}, 422, "LAYOUT_OVERFLOW"),
    ({"template": "A", "fields": ["voltage"], "base_url": MAX_URL}, 422, "QR_TOO_DENSE"),
])
def test_invalid_requests(client, change, status, code):
    r = client.post("/api/preview", json={**settings(), **change}, headers=ORIGIN)
    assert r.status_code == status and r.json()["ok"] is False and r.json()["error"]["code"] == code
    assert r.json()["error"]["message"]


def test_missing_key_and_bad_json(client):
    s = settings()
    del s["base_url"]
    assert client.post("/api/preview", json=s, headers=ORIGIN).status_code == 400
    r = client.post("/api/preview", content=b"{not json", headers={**ORIGIN, "Content-Type": "application/json"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"


def test_qr_module_warning(client):
    p = preview(client, settings(template="C", base_url=MAX_URL)).json()
    assert "QR_MODULE_BELOW_RECOMMENDED" in [w["code"] for w in p["warnings"]] and p["qr"]["module_mm"] < 0.5
    assert not p["qr"]["loopback"]


def test_data_unavailable_and_font_missing(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    for data in (bad, tmp_path / "missing.json"):
        c = TestClient(create_app(cfg(data)), base_url=URL)
        for r in (c.get("/api/meta"), c.post("/api/preview", json=settings(), headers=ORIGIN)):
            assert r.status_code == 503 and r.json()["error"]["code"] == "DATA_UNAVAILABLE"
            assert str(tmp_path) not in r.text and "bad.json" not in r.text and "missing" not in r.text
    c = TestClient(create_app(cfg(font=tmp_path / "nofont.ttf")), base_url=URL)
    r = c.post("/api/preview", json=settings(), headers=ORIGIN)
    assert r.status_code == 503 and r.json()["error"]["code"] == "FONT_UNAVAILABLE" and "nofont" not in r.text
    assert c.get("/").status_code == 200                               # the page itself still loads


def test_missing_glyph_and_escaping(tmp_path):
    data = tmp_path / "d.json"
    data.write_text(json.dumps([legacy_record(manufacturer="Demo \U0001F600"),
                                legacy_record(sn="9875513-04159", manufacturer='<script>alert(1)</script> & "x"')]),
                    encoding="utf-8")
    c = TestClient(create_app(cfg(data)), base_url=URL)
    r = c.post("/api/preview", json=settings(fields=["manufacturer"]), headers=ORIGIN)
    assert r.status_code == 422 and r.json()["error"]["code"] == "GLYPH_MISSING"
    assert r.json()["error"]["details"] == {"field_value:manufacturer": ["U+1F600"]}
    s = settings("9875513-04159", fields=["manufacturer"])
    p = preview(c, s).json()
    svg = download(c, s, p, "svg").content
    assert b"<script" not in svg and b"&lt;script&gt;alert(1)&lt;/script&gt; &amp; \"x\"" in svg
    assert "<script" not in json.dumps(p)                              # preview JSON carries no product text


def test_busy(client):
    sem = client.app.state.renders
    taken = 0
    while sem.acquire(blocking=False):
        taken += 1
    try:
        r = client.post("/api/preview", json=settings(), headers=ORIGIN)
        assert r.status_code == 429 and r.json()["error"]["code"] == "BUSY"
    finally:
        for _ in range(taken):
            sem.release()
    assert taken == 4


# --- web security ---------------------------------------------------------------------------

@pytest.mark.parametrize("host", ["evil.example", "127.0.0.1:8001", "127.0.0.1", "localhost", "192.168.1.10:8002",
                                  "127.0.0.1:8002.evil.example", ""])
def test_host_header_restricted(client, host):
    for r in (client.get("/", headers={"Host": host}), client.get("/api/meta", headers={"Host": host}),
              client.post("/api/preview", json=settings(), headers={**ORIGIN, "Host": host})):
        assert r.status_code == 400 and r.json()["error"]["code"] == "BAD_HOST"
        assert r.headers["cache-control"] == "no-store"


def test_localhost_host_allowed(client):
    assert client.get("/", headers={"Host": "localhost:8002"}).status_code == 200
    r = client.post("/api/preview", json=settings(), headers={"Host": "localhost:8002", "Origin": "http://localhost:8002"})
    assert r.status_code == 200


@pytest.mark.parametrize("headers", [
    {}, {"Origin": "http://evil.example"}, {"Origin": "null"}, {"Origin": "http://127.0.0.1:8001"},
    {"Origin": "https://127.0.0.1:8002"}, {"Origin": "http://127.0.0.1:8002", "Sec-Fetch-Site": "cross-site"},
    {"Origin": "http://127.0.0.1:8002", "Sec-Fetch-Site": "same-site"},
])
def test_cross_site_requests_rejected(client, headers):
    for path in ("/api/preview", "/api/download"):
        r = client.post(path, json=settings(), headers=headers)
        assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN_ORIGIN"
        assert "access-control-allow-origin" not in r.headers


def test_content_type_and_size(client):
    r = client.post("/api/preview", content=json.dumps(settings()), headers={**ORIGIN, "Content-Type": "text/plain"})
    assert r.status_code == 415
    r = client.post("/api/preview", content="a=1", headers={**ORIGIN, "Content-Type": "application/x-www-form-urlencoded"})
    assert r.status_code == 415
    big = json.dumps({**settings(), "base_url": "x" * (MAX_BODY_BYTES + 10)})
    r = client.post("/api/preview", content=big, headers={**ORIGIN, "Content-Type": "application/json"})
    assert r.status_code == 413 and r.json()["error"]["code"] == "REQUEST_TOO_LARGE"


def test_no_cors_and_security_headers(client):
    r = client.options("/api/preview", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in r.headers
    for resp in (client.get("/"), client.get("/api/meta"), client.get("/static/app.js"),
                 preview(client, settings()), client.get("/nope")):
        h = resp.headers
        assert h["cache-control"] == "no-store" and h["x-content-type-options"] == "nosniff"
        assert h["referrer-policy"] == "no-referrer" and h["x-frame-options"] == "DENY"
        assert "default-src 'self'" in h["content-security-policy"] or "default-src 'none'" in h["content-security-policy"]
        assert "access-control-allow-origin" not in h
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404
    assert client.get("/api/preview").status_code == 405


@pytest.mark.parametrize("path", [
    "/static/../app.py", "/static/%2e%2e/app.py", "/static/..%2fapp.py", "/static/..%5capp.py",
    "/static/../../../v2/data/products.json", "/static/%2e%2e/%2e%2e/%2e%2e/v2/data/products.json",
    "/v2/data/products.json", "/labelgen/web/app.py", "/static/", "/static/app.js/../../app.py",
])
def test_path_traversal(client, path):
    r = client.get(path)
    assert r.status_code == 404
    assert "product_sn" not in r.text and "def create_app" not in r.text


def test_no_data_or_path_exposure(client, tmp_path):
    texts = [client.get("/").text, client.get("/api/meta").text, preview(client, settings()).text,
             client.post("/api/preview", json=settings(product_sn="9875513-09999"), headers=ORIGIN).text,
             client.post("/api/preview", json={**settings(), "dpi": 1}, headers=ORIGIN).text, client.get("/x").text]
    for t in texts:
        for secret in (str(V2_DATA), str(DEFAULT_FONT_PATH), str(ROOT), "Traceback", "D:\\", "C:\\", "File \""):
            assert secret not in t
    meta = client.get("/api/meta").json()
    assert set(meta["products"][0]) == {"product_type", "product_sn", "is_mock_data"}  # no product data


def test_loopback_entry_point():
    assert (HOST, PORT) == ("127.0.0.1", 8002) and web_main.HOST == "127.0.0.1"
    assert "host=HOST" in (ROOT / "labelgen" / "web" / "__main__.py").read_text(encoding="utf-8")


def test_web_writes_nothing(client):
    def hashes():
        out = {}
        for top in ("v1", "v2", "tools", "output", "reports", "labelgen"):
            for p in sorted((ROOT / top).rglob("*")):
                rel = p.relative_to(ROOT).as_posix()
                if p.is_file() and "__pycache__" not in p.parts and not rel.startswith("reports/v2c/"):
                    out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        return out

    before = hashes()
    client.get("/api/meta")
    for t in "ABC":
        s = settings(template=t)
        p = preview(client, s).json()
        for fmt in ("png", "svg", "pdf", "qr-png", "qr-svg"):
            assert download(client, s, p, fmt).status_code == 200
    assert hashes() == before


# --- C2 Runtime Verification fixes: F1 favicon, F2 copy button, F3 409 reasons / notice, O1 -------------------

def test_f1_favicon_is_inline_data_url_allowed_by_csp(client):
    r = client.get("/")
    assert '<link rel="icon" href="data:,">' in r.text                 # no /favicon.ico request, no 404
    csp = r.headers["content-security-policy"]
    assert "img-src 'self' data:" in csp and "default-src 'self'" in csp  # CSP unchanged, data: already allowed
    assert client.get("/favicon.ico").status_code == 404               # no new route, nothing else served


@pytest.mark.parametrize("ui, text", [("en", "Copy"), ("zh-TW", "複製")])
def test_f2_copy_button_text(client, ui, text):
    html = client.get(f"/?ui={ui}").text
    assert re.search(r'<button id="copy-url"[^>]*>' + re.escape(text) + r"</button>", html)
    assert "built-in method" not in html and " object at 0x" not in html


def test_f2_no_template_key_shadowed_by_dict_methods():
    from labelgen.web import i18n
    tpl = (ROOT / "labelgen/web/templates/index.html").read_text(encoding="utf-8")
    dotted = set(re.findall(r"\bt\.([A-Za-z_][A-Za-z0-9_]*)", tpl))
    methods = {m for m in dir(dict) if not m.startswith("_")}
    assert dotted and not dotted & methods                              # t.copy etc. would resolve to dict methods
    for lang in i18n.UI_LANGS:
        assert dotted <= set(i18n.UI[lang])                             # every dotted key exists
        assert {k for k in i18n.UI[lang] if k in methods} <= set(re.findall(r'\bt\["([^"]+)"\]', tpl))


def test_f3_known_token_reasons_unchanged(tmp_client):
    c, data = tmp_client
    s = settings()
    p = preview(c, s).json()
    r = download(c, {**s, "dpi": 600}, p, "png")
    assert r.status_code == 409 and r.json()["error"] == {
        "code": "PREVIEW_STALE", "details": "settings_changed",
        "message": "The settings differ from the previewed label. Generate the preview again."}
    records = json.loads(data.read_text(encoding="utf-8"))
    records[0]["voltage"] = "3.9"
    data.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    r = download(c, s, p, "png")
    assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed"


@pytest.mark.parametrize("lang, text", [
    ("en", "The preview has expired (for example, the server was restarted). Generate the preview again."),
    ("zh-TW", "預覽已失效（例如伺服器已重新啟動），請重新產生預覽。")])
def test_f3_token_from_restarted_server_is_preview_expired(lang, text):
    s = settings()
    old = TestClient(create_app(cfg()), base_url=URL)
    p = preview(old, s).json()
    new = TestClient(create_app(cfg()), base_url=URL)                   # restart = new process secret
    r = new.post("/api/download", json={**s, "format": "png", "preview_token": p["preview_token"],
                                        "data_sha256": p["data_sha256"]}, headers={**ORIGIN, "X-UI-Lang": lang})
    assert r.status_code == 409
    assert r.json()["error"] == {"code": "PREVIEW_STALE", "details": "preview_expired", "message": text}
    p2 = preview(new, s).json()                                         # re-preview, then the download works
    assert download(new, s, p2, "png").status_code == 200


def test_f3_forged_token_still_refused(client):
    s = settings()
    p = preview(client, s).json()
    for token in ("0" * 64, hashlib.sha256(b"forged").hexdigest(), p["preview_token"][:-1] + "0"):
        if token == p["preview_token"]:
            continue
        r = download(client, s, {**p, "preview_token": token}, "png")
        assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    assert download(client, s, p, "png").status_code == 200


def test_f3_restart_plus_data_change_is_data_changed(tmp_client):
    c, data = tmp_client
    s = settings()
    p = preview(c, s).json()
    records = json.loads(data.read_text(encoding="utf-8"))
    records[0]["voltage"] = "3.9"
    data.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    new = TestClient(create_app(cfg(data)), base_url=URL)
    r = download(new, s, p, "png")
    assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed"


def test_f3_forgotten_token_is_refused(monkeypatch):
    from labelgen.web import service
    monkeypatch.setattr(service, "ISSUED_TOKENS_MAX", 2)
    c = TestClient(create_app(cfg()), base_url=URL)
    s = settings()
    p = preview(c, s).json()
    for dpi in (203, 600):                                              # two newer previews push it out
        preview(c, {**s, "dpi": dpi})
    assert len(c.app.state.service._issued) == 2
    r = download(c, {**s, "lang": "zh-TW"}, p, "png")                   # settings changed, token forgotten
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    assert download(c, s, p, "png").status_code == 200                  # the token itself is still valid (HMAC)


def test_o1_client_data_sha256_cannot_bypass_checks(tmp_client):
    c, data = tmp_client
    s = settings()
    p = preview(c, s).json()
    r = download(c, s, {**p, "data_sha256": "f" * 64}, "png")           # wrong claim, data unchanged
    assert r.status_code == 200 and r.content == core(s, "png", data=data)[1]
    records = json.loads(data.read_text(encoding="utf-8"))
    records[0]["voltage"] = "3.9"
    data.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    new_sha = hashlib.sha256(data.read_bytes()).hexdigest()
    for claim in (p["data_sha256"], new_sha, "0" * 64):                  # old token + any claim: refused
        r = download(c, s, {**p, "data_sha256": claim}, "png")
        assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed"


def test_f3_notice_element_and_strings(client):
    for ui, text in (("en", "The preview has been updated. Please review the label and download again."),
                     ("zh-TW", "預覽已更新，請確認標籤後再按一次下載。")):
        html = client.get(f"/?ui={ui}").text
        assert '<p id="notice" class="badge" role="status" aria-live="polite" hidden></p>' in html
        strings = json.loads(re.search(r'<script type="application/json" id="ui-strings">(.*?)</script>', html, re.S).group(1))
        assert strings["preview_refreshed"] == text
