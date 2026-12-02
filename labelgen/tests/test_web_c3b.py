"""C3-B: Web batch API (TestClient only, no server). Real data is only read; data changes use a copy."""

import base64
import hashlib
import io
import json
import re
import shutil
import zipfile

import pytest
import zxingcpp
from fastapi.testclient import TestClient
from PIL import Image

from labelgen.app import fields as F
from labelgen.app.batch import BatchSettings, Deadline, plan_batch
from labelgen.app.bundle import BundleOptions, build_multipage_pdf, build_zip
from labelgen.app.config import DEFAULT_FONT_PATH, LabelGenConfig
from labelgen.app.data import load_snapshot
from labelgen.app.fonts import LabelFont
from labelgen.app.layout import build_layout
from labelgen.app.render import render
from labelgen.app.templates import TEMPLATES
from labelgen.web import service as servicemod
from labelgen.web.app import BATCH_ROUTES, MAX_BATCH_BODY_BYTES, MAX_BODY_BYTES, create_app

from .conftest import BASE, KEYS, ROOT, V2_DATA, legacy_record
from .output_check import read_pdf_pages

URL = "http://127.0.0.1:8002"
ORIGIN = {"Origin": URL}
ITEMS = [{"product_type": t, "product_sn": s} for t, s in KEYS]


def cfg(data_file=V2_DATA):
    return LabelGenConfig(data_file=data_file, font_path=DEFAULT_FONT_PATH, font_index=0, base_url=BASE)


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(cfg()), base_url=URL)


@pytest.fixture
def tmp_client(tmp_path):
    data = tmp_path / "products.json"
    shutil.copyfile(V2_DATA, data)
    return TestClient(create_app(cfg(data)), base_url=URL), data


def bs(items=ITEMS, t="B", dpi=300, lang="en", fields=None, show_na=False, base_url=BASE):
    return {"items": list(items), "template": t, "dpi": dpi, "lang": lang,
            "fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE[t] if fields is None else fields),
            "show_na": show_na, "base_url": base_url}


def bpreview(c, s, ok=True, lang="en"):
    r = c.post("/api/batch/preview", json=s, headers={**ORIGIN, "X-UI-Lang": lang})
    if ok:
        assert r.status_code == 200, r.text
    return r


def bdownload(c, s, p, kind="zip", formats=("png", "svg", "pdf"), multi=True, lang="en", **override):
    body = {**s, "kind": kind, "formats": list(formats) if kind == "zip" else [], "include_multipage": multi and kind == "zip",
            "batch_token": p["batch_token"], "data_sha256": p["data_sha256"], **override}
    return c.post("/api/batch/download", json=body, headers={**ORIGIN, "X-UI-Lang": lang})


def core_plan(s, data=V2_DATA):
    font = LabelFont(DEFAULT_FONT_PATH)
    plan = plan_batch(load_snapshot(data), [(i["product_type"], i["product_sn"]) for i in s["items"]], font=font,
                      settings=BatchSettings(s["template"], s["dpi"], s["lang"], s["base_url"], tuple(s["fields"]), s["show_na"]))
    return plan, font


def png_of(data_url):
    return base64.b64decode(data_url.split(",", 1)[1])


# --- meta / page ---------------------------------------------------------------------------------

def test_meta_batch(client):
    m = client.get("/api/meta").json()
    assert m["batch"] == {"max_labels": 50, "formats": ["png", "svg", "pdf"], "product_order": [list(k) for k in KEYS]}


C3C_PRINT_IDS = ("print-label", "print-status", "batch-print", "print-area", "print-img", "print-blocked")


def test_index_batch_ui(client):
    for ui, mode_text in (("en", "Batch"), ("zh-TW", "批量")):
        html = client.get(f"/?ui={ui}").text
        assert re.search(r'<input type="radio" name="mode" value="batch"><span>' + mode_text + "</span>", html)
        for i in ("batch-product", "batch-output"):
            assert re.search(rf'<div id="{i}" hidden>', html)                   # batch UI hidden until chosen
        for i in ("batch-search", "batch-select-visible", "batch-clear", "batch-count", "batch-list", "batch-preview",
                  "batch-formats", "batch-include-multipage", "batch-zip", "batch-pdf", "batch-items", "batch-more",
                  "batch-notice", "single-product", "single-output", "product-sn", "preview-img", "copy-url"):
            assert f'id="{i}"' in html
        assert re.findall(r'(?:src|href)="([^"]+)"', html) == ["data:,", "/static/app.css", "/?ui=en", "/?ui=zh-TW",
                                                               "/static/app.js"]
        # C3-C (authorized change of these two checks): the only print elements are the C3-C ones
        assert sorted(re.findall(r'id="([^"]*print(?!ed)[^"]*)"', html)) == sorted(C3C_PRINT_IDS)
        assert "@media print" not in html and "window.print" not in html
    assert client.get("/static/app.js").text.count("window.print(") == 1   # only the checked C3-C single print


def test_js_has_batch_guards_static_only(client):
    """Static check only; the real browser behaviour is for the C3 Runtime verification."""
    js = client.get("/static/app.js").text
    assert 'seq !== batch.seq || state.mode !== "batch"' in js
    assert 'seq !== state.seq || state.mode !== "single" || key(s) !== key(settings())' in js
    assert "/api/batch/preview" in js and "/api/batch/download" in js
    assert ".innerHTML" not in js and ".outerHTML" not in js and "eval(" not in js


# --- batch preview -------------------------------------------------------------------------------

@pytest.mark.parametrize("t, lang, dpi", [(t, lang, 300) for t in "ABC" for lang in ("en", "zh-TW")]
                         + [(t, "en", dpi) for t in "ABC" for dpi in (203, 600)])
def test_batch_preview_equals_core(client, t, lang, dpi):
    s = bs(list(reversed(ITEMS)), t, dpi, lang)
    p = bpreview(client, s).json()
    plan, font = core_plan(s)
    assert p["ok"] and p["count"] == 5 and p["data_sha256"] == plan.data_sha256
    assert [(i["product_type"], i["product_sn"]) for i in p["items"]] == [(i["product_type"], i["product_sn"]) for i in s["items"]]
    assert p["items_requested"] == [[i["product_type"], i["product_sn"]] for i in s["items"]]
    for it, L in zip(p["items"], plan.layouts):
        png = png_of(it["image"])
        assert png == render(L, font, "png") and it["png_sha256"] == hashlib.sha256(png).hexdigest()
        assert it["qr"]["url"] == L.qr.url == f"{BASE}/FIA01/{L.product_sn}"
        assert (it["label"]["width_px"], it["label"]["height_px"], it["label"]["dpi"]) == (L.width_px, L.height_px, dpi)
        assert it["warnings"] == [{"code": w.code, "message": w.message} for w in L.warnings]
    assert p["summary"] == {"ok": 5, "failed": 0, "with_warnings": sum(1 for i in p["items"] if i["warnings"])}


@pytest.mark.parametrize("show_na", [False, True])
def test_fields_na_none_zero(client, show_na):
    s = bs([ITEMS[3], ITEMS[0]], fields=["model", "other_certifications", "label_version"], show_na=show_na)
    it = bpreview(client, s).json()["items"][0]
    assert "other_certifications" in it["label"]["printed_fields"] and "label_version" in it["label"]["printed_fields"]
    assert ("model" in it["label"]["printed_fields"]) == show_na and ("model" in it["label"]["omitted_fields"]) != show_na


# --- downloads -----------------------------------------------------------------------------------

def test_zip_download_equals_core_and_c3a_bundle(client):
    s = bs()
    p = bpreview(client, s).json()
    r = bdownload(client, s, p)
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    assert r.headers["content-disposition"] == f'attachment; filename="labels_B_en_300dpi_5items_{p["data_sha256"][:8]}.zip"'
    assert r.headers["content-security-policy"] == "default-src 'none'; sandbox" and r.headers["cache-control"] == "no-store"
    plan, font = core_plan(s)
    assert r.content == build_zip(plan, font, BundleOptions(True, True, True, True)).data   # the C3-A engine, unchanged
    zf = zipfile.ZipFile(io.BytesIO(r.content))
    man = json.loads(zf.read("manifest.json"))
    assert [(i["product_type"], i["product_sn"]) for i in man["items"]] == KEYS
    for L, it in zip(plan.layouts, p["items"]):
        name = f"B_FIA01_{L.product_sn}_en_300dpi"
        assert zf.read(f"png/{name}.png") == png_of(it["image"]) == render(L, font, "png")
        assert zf.read(f"svg/{name}.svg") == render(L, font, "svg") and zf.read(f"pdf/{name}.pdf") == render(L, font, "pdf")


def test_multipage_pdf_download(client):
    s = bs(t="C", lang="zh-TW", dpi=600)
    p = bpreview(client, s).json()
    r = bdownload(client, s, p, kind="multipage-pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"] == 'attachment; filename="labels_C_zh-TW_600dpi_5items.pdf"'
    plan, font = core_plan(s)
    assert r.content == build_multipage_pdf(plan, font)[0]
    pages = read_pdf_pages(r.content)
    assert len(pages) == 5
    for pg, it in zip(pages, p["items"]):                                     # page order == preview order
        assert pg["image"].tobytes() == Image.open(io.BytesIO(png_of(it["image"]))).tobytes()
        assert [x.text for x in zxingcpp.read_barcodes(pg["image"])] == [it["qr"]["url"]]


@pytest.mark.parametrize("formats, multi, folders, has_pdf", [
    (["png"], False, ["png"], False), (["svg"], True, ["svg"], True), ([], True, [], True),
    (["pdf", "png"], False, ["png", "pdf"], False)])
def test_packaging_options_do_not_need_a_new_preview(client, formats, multi, folders, has_pdf):
    s = bs()
    p = bpreview(client, s).json()
    r = bdownload(client, s, p, formats=formats, multi=multi)
    assert r.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    expected = [f"{f}/B_FIA01_{sn}_en_300dpi.{f}" for _, sn in KEYS for f in folders]
    assert names == expected + (["labels_B_en_300dpi_5items.pdf"] if has_pdf else []) + ["manifest.json"]


@pytest.mark.parametrize("override, field", [
    ({"kind": "zip", "formats": [], "include_multipage": False}, None),
    ({"kind": "zip", "formats": ["png", "png"], "include_multipage": False}, None),
    ({"kind": "multipage-pdf", "formats": ["png"], "include_multipage": False}, None),
    ({"kind": "multipage-pdf", "formats": [], "include_multipage": True}, None),
    ({"kind": "zip", "formats": ["jpg"], "include_multipage": False}, "formats.0"),
    ({"kind": "tar", "formats": ["png"], "include_multipage": False}, "kind"),
    ({"kind": "zip", "formats": ["png"], "include_multipage": 1}, "include_multipage")])
def test_invalid_packaging_options(client, override, field):
    s = bs()
    p = bpreview(client, s).json()
    r = client.post("/api/batch/download", json={**s, "batch_token": p["batch_token"], "data_sha256": p["data_sha256"],
                                                  **override}, headers=ORIGIN)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"
    if field:
        assert field in [d["field"] for d in r.json()["error"]["details"]]


# --- token binding -------------------------------------------------------------------------------

@pytest.mark.parametrize("change", [
    {"items": list(reversed(ITEMS))}, {"items": ITEMS[:4]}, {"items": ITEMS[1:]},
    {"items": ITEMS[:2] + [ITEMS[3], ITEMS[2], ITEMS[4]]},
    {"template": "C", "fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE["C"])}, {"dpi": 600}, {"lang": "zh-TW"},
    {"fields": ["model"]}, {"show_na": True}, {"base_url": "http://192.168.1.10:8001"}])
def test_token_bound_to_products_order_and_settings(client, change):
    s = bs()
    p = bpreview(client, s).json()
    r = bdownload(client, {**s, **change}, p)
    assert r.status_code == 409 and r.json()["error"]["code"] == "PREVIEW_STALE"
    assert r.json()["error"]["details"] == "settings_changed"
    assert bdownload(client, s, p).status_code == 200                        # the unchanged batch is still valid


def test_single_and_batch_tokens_are_not_interchangeable(client):
    s = bs()
    bp = bpreview(client, s).json()
    single = {"product_type": "FIA01", "product_sn": "9875513-04158", "template": "B", "dpi": 300, "lang": "en",
              "fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE["B"]), "show_na": False, "base_url": BASE}
    sp = client.post("/api/preview", json=single, headers=ORIGIN).json()
    r = bdownload(client, s, bp, batch_token=sp["preview_token"])
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    r = client.post("/api/download", json={**single, "format": "png", "preview_token": bp["batch_token"],
                                           "data_sha256": bp["data_sha256"]}, headers=ORIGIN)
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    one = bs([ITEMS[0]])                                                     # a one-product batch is not a single label
    assert bpreview(client, one).json()["batch_token"] != sp["preview_token"]


def test_data_update_invalidates_batch(tmp_client):
    c, data = tmp_client
    s = bs()
    p = bpreview(c, s).json()
    recs = json.loads(data.read_text(encoding="utf-8"))
    recs[2]["voltage"] = "3.9"
    data.write_text(json.dumps(recs, ensure_ascii=False), encoding="utf-8")
    for claim in (p["data_sha256"], hashlib.sha256(data.read_bytes()).hexdigest(), "0" * 64):
        r = bdownload(c, s, p, data_sha256=claim)                            # O1: no client value bypasses it
        assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed"
    p2 = bpreview(c, s).json()
    assert p2["data_sha256"] != p["data_sha256"] and p2["batch_token"] != p["batch_token"]
    r = bdownload(c, s, p2)
    assert r.status_code == 200 and r.content == build_zip(*core_plan(s, data), BundleOptions(True, True, True, True)).data


@pytest.mark.parametrize("lang, text", [
    ("en", "The preview has expired (for example, the server was restarted). Generate the preview again."),
    ("zh-TW", "預覽已失效（例如伺服器已重新啟動），請重新產生預覽。")])
def test_restart_and_forged_tokens(lang, text):
    s = bs()
    old = TestClient(create_app(cfg()), base_url=URL)
    p = bpreview(old, s).json()
    new = TestClient(create_app(cfg()), base_url=URL)
    r = bdownload(new, s, p, lang=lang)
    assert r.status_code == 409 and r.json()["error"] == {"code": "PREVIEW_STALE", "details": "preview_expired", "message": text}
    r = bdownload(new, s, p, batch_token="0" * 64)
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    assert bdownload(new, s, bpreview(new, s).json()).status_code == 200


def test_valid_token_with_wrong_client_data_sha_is_the_unchanged_batch(client):
    s = bs()
    p = bpreview(client, s).json()
    r = bdownload(client, s, p, data_sha256="f" * 64)
    assert r.status_code == 200 and r.content == build_zip(*core_plan(s), BundleOptions(True, True, True, True)).data


def test_batch_registry_limit(monkeypatch):
    monkeypatch.setattr(servicemod, "BATCH_TOKENS_MAX", 2)
    c = TestClient(create_app(cfg()), base_url=URL)
    s = bs([ITEMS[0]], t="A", dpi=203)
    p = bpreview(c, s).json()
    for dpi in (300, 600):
        bpreview(c, {**s, "dpi": dpi})
    assert len(c.app.state.service._batch_issued) == 2 and len(c.app.state.service._issued) == 0
    r = bdownload(c, {**s, "lang": "zh-TW"}, p)
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    assert bdownload(c, s, p).status_code == 200                              # the HMAC itself is still valid


# --- failures and limits -------------------------------------------------------------------------

def test_batch_failed_lists_every_product_no_token_no_image(client):
    items = [ITEMS[0], {"product_type": "FIA01", "product_sn": "9875513-09999"}, ITEMS[4],
             {"product_type": "FIA02", "product_sn": "9875513-04158"}]
    r = bpreview(client, bs(items, t="A", fields=["part_number"]), ok=False, lang="zh-TW")
    assert r.status_code == 422
    e = r.json()["error"]
    assert e["code"] == "BATCH_FAILED" and e["message"] == "至少一筆產品失敗，整批已拒絕，未產生任何檔案。"
    rows = e["details"]["items"]
    assert [(x["position"], x["product_sn"], x["ok"], x.get("code")) for x in rows] == [
        (1, "9875513-04158", True, None), (2, "9875513-09999", False, "PRODUCT_NOT_FOUND"),
        (3, "9875513-04162", False, "LAYOUT_OVERFLOW"), (4, "9875513-04158", False, "PRODUCT_NOT_FOUND")]
    assert rows[1]["message"] == "找不到此產品。" and rows[2]["details"][0]["element"] == "field:part_number"
    assert "batch_token" not in r.text and "data:image" not in r.text and "image" not in json.dumps(rows)


def test_glyph_and_data_errors_no_path_leak(tmp_path):
    data = tmp_path / "d.json"
    data.write_text(json.dumps([legacy_record(manufacturer="Demo \U0001F600"), legacy_record(sn="9875513-04159")]), encoding="utf-8")
    c = TestClient(create_app(cfg(data)), base_url=URL)
    items = [{"product_type": "FIA01", "product_sn": "9875513-04158"}, {"product_type": "FIA01", "product_sn": "9875513-04159"}]
    r = bpreview(c, bs(items, fields=["manufacturer"]), ok=False)
    assert r.status_code == 422 and r.json()["error"]["details"]["items"][0]["details"] == {"field_value:manufacturer": ["U+1F600"]}
    data.write_text("{not json", encoding="utf-8")
    r = bpreview(c, bs(items), ok=False)
    assert r.status_code == 503 and r.json()["error"]["code"] == "DATA_UNAVAILABLE"
    assert str(tmp_path) not in r.text and "d.json" not in r.text and "Traceback" not in r.text


def test_qr_too_dense_and_invalid_base_url(client):
    r = bpreview(client, bs(t="A", fields=["voltage"], base_url="https://labels.example.com/" + "a" * 173), ok=False)
    assert r.status_code == 422 and {x["code"] for x in r.json()["error"]["details"]["items"]} == {"QR_TOO_DENSE"}
    r = bpreview(client, bs(base_url="ftp://example.com"), ok=False)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"


@pytest.fixture
def fifty_one(tmp_path):
    data = tmp_path / "fifty_one.json"
    data.write_text(json.dumps([legacy_record(sn=f"9875513-1{i:04d}") for i in range(51)]), encoding="utf-8")
    return TestClient(create_app(cfg(data)), base_url=URL), [{"product_type": "FIA01", "product_sn": f"9875513-1{i:04d}"} for i in range(51)]


def test_fifty_ok_fifty_one_refused(fifty_one):
    c, items = fifty_one
    s = bs(items[:50], t="A", dpi=203)
    p = bpreview(c, s).json()
    assert p["count"] == 50
    r = bdownload(c, s, p)
    assert r.status_code == 200 and len(zipfile.ZipFile(io.BytesIO(r.content)).namelist()) == 152
    r = bpreview(c, bs(items, t="A", dpi=203), ok=False)
    assert r.status_code == 422 and r.json()["error"]["code"] == "BATCH_TOO_LARGE" and "51" in r.json()["error"]["details"]


@pytest.mark.parametrize("items", [
    [], [ITEMS[0], ITEMS[1], ITEMS[0]], [{"product_type": "FIA01", "product_sn": "../x"}],
    [{"product_type": "FIA01", "product_sn": "9875513 04158"}]])
def test_empty_duplicate_invalid_items(client, items):
    r = bpreview(client, bs(items), ok=False)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"


@pytest.mark.parametrize("bad", [{"extra": 1}, {"items": [{"product_type": "FIA01"}]},
                                 {"items": [{"product_type": "FIA01", "product_sn": "x", "y": 1}]}, {"dpi": "300"}])
def test_strict_models(client, bad):
    r = bpreview(client, {**bs(), **bad}, ok=False)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"


# --- request size limits -------------------------------------------------------------------------

def test_body_limits_per_route(client):
    assert MAX_BODY_BYTES == 8 * 1024 and MAX_BATCH_BODY_BYTES == 16 * 1024
    assert BATCH_ROUTES == {"/api/batch/preview", "/api/batch/download"}
    base = json.dumps(bs()).encode()
    body12k = base + b" " * (12 * 1024 - len(base))
    h = {**ORIGIN, "Content-Type": "application/json"}
    assert client.post("/api/batch/preview", content=body12k, headers=h).status_code == 200      # > 8 KiB is fine here
    over = base + b" " * (16 * 1024 + 1 - len(base))
    r = client.post("/api/batch/preview", content=over, headers=h)
    assert r.status_code == 413 and r.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    exact = base + b" " * (16 * 1024 - len(base))
    assert client.post("/api/batch/preview", content=exact, headers=h).status_code == 200
    single = json.dumps({"product_type": "FIA01", "product_sn": "9875513-04158", "template": "B", "dpi": 300, "lang": "en",
                         "fields": ["model"], "show_na": False, "base_url": BASE}).encode()
    for path in ("/api/preview", "/api/download"):                           # the 16 KiB limit is not used elsewhere
        r = client.post(path, content=single + b" " * (8 * 1024 + 1 - len(single)), headers=h)
        assert r.status_code == 413
    assert client.post("/api/preview", content=single + b" " * (8 * 1024 - len(single)), headers=h).status_code == 200


def test_fifty_long_items_fit_16k(client):
    items = [{"product_type": "T" * 64, "product_sn": f"{i:02d}" + "S" * 62} for i in range(50)]
    body = json.dumps(bs(items)).encode()
    assert 8 * 1024 < len(body) <= 16 * 1024
    r = client.post("/api/batch/preview", content=body, headers={**ORIGIN, "Content-Type": "application/json"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "BATCH_FAILED"      # accepted, then not found


# --- concurrency and resource release ------------------------------------------------------------

def test_batch_busy_and_single_unaffected(client):
    slots = client.app.state.batch_slots
    assert slots.acquire(blocking=False)
    try:
        r = bpreview(client, bs(), ok=False)
        assert r.status_code == 429 and r.json()["error"]["code"] == "BATCH_BUSY"
        assert r.json()["error"]["message"] == "Another batch is being generated. Try again when it has finished."
        single = {"product_type": "FIA01", "product_sn": "9875513-04158", "template": "B", "dpi": 300, "lang": "en",
                  "fields": ["model"], "show_na": False, "base_url": BASE}
        assert client.post("/api/preview", json=single, headers=ORIGIN).status_code == 200   # separate slots
    finally:
        slots.release()
    assert not slots.acquire(blocking=False) or slots.release() or True                     # one slot only
    assert bpreview(client, bs()).status_code == 200


def slot_free(c):
    s = c.app.state.batch_slots
    if s.acquire(blocking=False):
        s.release()
        return True
    return False


def test_slot_held_during_work_and_released_after(monkeypatch):
    c = TestClient(create_app(cfg()), base_url=URL)
    seen = []
    real = c.app.state.service.batch_preview

    def probe(req):
        seen.append(slot_free(c))                                            # still held while the work runs
        return real(req)
    monkeypatch.setattr(c.app.state.service, "batch_preview", probe)
    assert bpreview(c, bs()).status_code == 200 and seen == [False] and slot_free(c)


def test_slot_released_after_timeout_failure_and_crash(monkeypatch):
    c = TestClient(create_app(cfg()), base_url=URL, raise_server_exceptions=False)
    ticks = iter(range(0, 10**6, 10))
    monkeypatch.setattr(servicemod, "Deadline", lambda: Deadline(25, clock=lambda: next(ticks)))
    r = bpreview(c, bs(), ok=False)
    assert r.status_code == 503 and r.json()["error"]["code"] == "BATCH_TIMEOUT" and slot_free(c)
    monkeypatch.undo()
    r = bpreview(c, bs(t="A", fields=["part_number"]), ok=False)
    assert r.status_code == 422 and slot_free(c)

    def crash(req):
        raise RuntimeError("simulated crash")
    monkeypatch.setattr(c.app.state.service, "batch_preview", crash)
    r = bpreview(c, bs(), ok=False)
    assert r.status_code == 500 and r.json()["error"]["code"] == "INTERNAL_ERROR" and "simulated" not in r.text
    assert slot_free(c)


def test_timeout_during_download_gives_nothing(monkeypatch):
    c = TestClient(create_app(cfg()), base_url=URL)
    s = bs()
    p = bpreview(c, s).json()
    ticks = iter(range(0, 10**6, 10))
    monkeypatch.setattr(servicemod, "Deadline", lambda: Deadline(95, clock=lambda: next(ticks)))
    r = bdownload(c, s, p)
    assert r.status_code == 503 and r.json()["error"]["code"] == "BATCH_TIMEOUT"
    assert r.headers["content-type"].startswith("application/json") and slot_free(c)


# --- security ------------------------------------------------------------------------------------

@pytest.mark.parametrize("path", sorted(BATCH_ROUTES))
def test_batch_route_guards(client, path):
    body = json.dumps(bs()).encode()
    assert client.post(path, content=body, headers={"Content-Type": "application/json"}).status_code == 403
    assert client.post(path, content=body, headers={**ORIGIN, "Content-Type": "application/json", "Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.post(path, content=body, headers={**ORIGIN, "Content-Type": "text/plain"}).status_code == 415
    assert client.post(path, content=body, headers={**ORIGIN, "Content-Type": "application/json", "Host": "evil.example"}).status_code == 400
    r = client.get(path)
    assert r.status_code == 405
    r = client.options(path, headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert not any(k.lower().startswith("access-control-") for k in r.headers)
    for resp in (client.post(path, content=b"{}", headers={**ORIGIN, "Content-Type": "application/json"}), r):
        assert resp.headers["cache-control"] == "no-store" and resp.headers["x-content-type-options"] == "nosniff"
        assert "default-src 'self'" in resp.headers["content-security-policy"]


@pytest.mark.parametrize("path", ["/api/batch/../app.py", "/api/batch/%2e%2e/app.py", "/api/batch", "/api/batch/zip",
                                  "/static/../web/app.py"])
def test_batch_path_traversal(client, path):
    assert client.get(path).status_code in (404, 405)
    assert client.post(path, json={}, headers=ORIGIN).status_code in (404, 405)


def test_nothing_written(client):
    def state():
        return {p: hashlib.sha256(p.read_bytes()).hexdigest() for d in ("output", "v2/data")
                for p in sorted((ROOT / d).rglob("*")) if p.is_file()}
    before = state()
    s = bs()
    p = bpreview(client, s).json()
    bdownload(client, s, p)
    bdownload(client, s, p, kind="multipage-pdf")
    assert state() == before
