"""C3-C print: single-label check before printing (POST /api/verify), static Print CSS, batch print
(= the accepted multi-page PDF download). TestClient only.

The static CSS / JS checks here are NOT a print-layout acceptance: the real Chrome / Edge print-to-PDF (page
size, page count, blank pages, QR decoding) is part of the C3 Runtime verification.
"""

import hashlib
import io
import json
import re

import pytest
import zxingcpp
from fastapi.testclient import TestClient
from PIL import Image

from labelgen.app import fields as F
from labelgen.app.bundle import build_multipage_pdf
from labelgen.app.render_common import RenderError
from labelgen.app.layout import build_layout
from labelgen.app.render import render
from labelgen.app.templates import TEMPLATES
from labelgen.web import service as servicemod
from labelgen.web.app import MAX_BODY_BYTES, SECURITY_HEADERS, create_app

from .conftest import BASE, ROOT, V2_DATA
from .output_check import read_pdf_pages
from .test_web_c3b import ITEMS, ORIGIN, URL, bdownload, bpreview, bs, cfg, core_plan, png_of, slot_free

WEB = ROOT / "labelgen" / "web"
CSP_C3B = ("default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; "
           "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
PT_PER_MM = 72 / 25.4


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(cfg()), base_url=URL)


def single(t="B", dpi=300, lang="en", sn="9875513-04158", fields=None, show_na=False, base_url=BASE):
    return {"product_type": "FIA01", "product_sn": sn, "template": t, "dpi": dpi, "lang": lang,
            "fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE[t] if fields is None else fields),
            "show_na": show_na, "base_url": base_url}


def preview(c, s):
    r = c.post("/api/preview", json=s, headers=ORIGIN)
    assert r.status_code == 200, r.text
    return r.json()


def verify(c, s, p, lang="en", **override):
    body = {**s, "preview_token": p["preview_token"], "data_sha256": p["data_sha256"], **override}
    return c.post("/api/verify", json=body, headers={**ORIGIN, "X-UI-Lang": lang})


def is_json_only(r):
    return r.headers["content-type"].startswith("application/json") and "content-disposition" not in r.headers \
        and "image" not in r.json() and b"data:image" not in r.content


def css_rules(css):
    """Flat (selector, declarations) list; the @media print block is returned separately."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    m = re.search(r"@media print\s*\{(.*)\}\s*(?=@media \(max-width)", css, re.S)
    assert m, "@media print block"
    printed, screen = m.group(1), css[:m.start()] + css[m.end():]

    def rules(text):
        return [(sel.strip(), dict((k.strip(), v.strip()) for k, v in (d.split(":", 1) for d in body.split(";") if ":" in d)))
                for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text)]
    return rules(screen), rules(printed)


# --- page and static files -----------------------------------------------------------------------

@pytest.mark.parametrize("ui, button, batch_button", [("en", "Print label", "Batch print (multi-page PDF)"),
                                                      ("zh-TW", "列印標籤", "批量列印（多頁 PDF）")])
def test_index_print_ui(client, ui, button, batch_button):
    html = client.get(f"/?ui={ui}").text
    assert f'<button id="print-label" type="button" disabled>{button}</button>' in html          # off until a preview
    assert f'<button id="batch-print" type="button" class="dlb" disabled>{batch_button}</button>' in html
    single_out = html.split('<div id="single-output">', 1)[1].split('<div id="batch-output" hidden>', 1)[0]
    assert 'id="print-label"' in single_out and 'id="batch-print"' in html.split('<div id="batch-output" hidden>', 1)[1]
    tail = html.split("</footer>", 1)[1]                                                       # direct children of <body>
    assert '<div id="print-area" class="print-area" aria-hidden="true">' in tail
    assert '<div class="print-page"><img id="print-img" class="print-img" alt=""></div>' in tail
    assert '<p id="print-blocked" class="print-blocked">' in tail
    assert re.findall(r'(?:src|href)="([^"]+)"', html) == ["data:,", "/static/app.css", "/?ui=en", "/?ui=zh-TW",
                                                           "/static/app.js"]              # no new resources
    assert " style=" not in html and "<style" not in html                                   # no inline styles
    assert html.count('class="demo-notice"') == 1                                            # Demo notice kept


def test_csp_and_security_headers_unchanged(client):
    assert SECURITY_HEADERS["Content-Security-Policy"] == CSP_C3B
    for r in (client.get("/"), client.get("/static/app.css"), client.get("/static/app.js")):
        assert r.headers["content-security-policy"] == CSP_C3B
        assert r.headers["cache-control"] == "no-store" and r.headers["x-content-type-options"] == "nosniff"


def test_print_css_named_pages_match_the_templates():
    screen, printed = css_rules((WEB / "static" / "app.css").read_text(encoding="utf-8"))
    pages = {sel: d for sel, d in screen if sel.startswith("@page")}
    assert set(pages) == {"@page label-A", "@page label-B", "@page label-C"}
    for tid, t in TEMPLATES.items():
        size = f"{t.width_mm:g}mm {t.height_mm:g}mm"
        assert pages[f"@page label-{tid}"] == {"size": size, "margin": "0"}
        rules = dict(printed)
        page_rule = rules[f'.print-area[data-template="{tid}"] .print-page']
        img_rule = rules[f'.print-area[data-template="{tid}"] .print-img']
        assert page_rule == {"page": f"label-{tid}", "width": f"{t.width_mm:g}mm", "height": f"{t.height_mm:g}mm"}
        assert img_rule == {"width": f"{t.width_mm:g}mm", "height": f"{t.height_mm:g}mm"}     # exact label size
    assert {(t.id, t.width_mm, t.height_mm) for t in TEMPLATES.values()} == {("A", 60, 40), ("B", 100, 80), ("C", 50, 100)}


def test_print_css_hides_the_ui_and_page_breaks():
    screen, printed = css_rules((WEB / "static" / "app.css").read_text(encoding="utf-8"))
    rules = dict(printed)
    assert dict(screen)[".print-area, .print-blocked"] == {"display": "none"}            # never shown on screen
    assert rules["body > *"] == {"display": "none !important"}                           # header, notice, panels, footer
    assert rules['html[data-print="label"] body > .print-area']["display"] == "block !important"
    assert rules['html:not([data-print="label"]) body > .print-blocked']["display"] == "block !important"
    assert rules["html, body"]["margin"] == "0" and rules["html, body"]["padding"] == "0"
    page = rules[".print-page"]
    assert page["break-after"] == "page" and page["overflow"] == "hidden" and page["break-inside"] == "avoid"
    assert rules[".print-page:last-child"] == {"break-after": "auto"}                    # no blank page at the end
    img = rules[".print-img"]
    assert img["max-width"] == "none" and img["max-height"] == "none" and img["margin"] == "0"
    # nothing else is shown when printing: every display:block rule targets the print area or the blocked note
    shown = [sel for sel, d in printed if "block" in d.get("display", "")]
    assert all("print" in sel for sel in shown)


def test_js_print_flow_static_only(client):
    """Static check of app.js; the real dialog behaviour is for the C3 Runtime verification."""
    js = client.get("/static/app.js").text
    assert js.count("window.print(") == 1 and "window.open" not in js and "location.href" not in js
    body = js.split("async function printLabel() {", 1)[1].split("\n  function ", 1)[0]
    order = [body.index(x) for x in ('api("/api/verify"', "if (!current()) return;", "sha256Hex(p.image)",
                                     "body.png_sha256 !== p.png", "digest !== p.png", "el.printImg.decode()",
                                     "if (!current()) { printReset(); return; }", "naturalWidth !== L.width_px",
                                     'setAttribute("data-print", "label")', "window.print()")]
    assert order == sorted(order)                       # check -> hash -> image loaded -> re-check -> print
    assert "seq === printing.seq" in body and 'state.mode === "single"' in body and "state.preview === p" in body
    assert "key(p.request) === key(settings())" in body
    assert 'crypto.subtle.digest("SHA-256"' in js and 'window.addEventListener("afterprint", printFinished)' in js
    refused = js.split("function printRefused(", 1)[1].split("\n  }", 1)[0]
    assert "changed({ keepNotice: true })" in refused and "printLabel" not in refused     # F3: re-preview, no re-print
    assert js.count("printLabel") == 2                  # its definition and the click listener only (no auto retry)
    assert 'batchDownload("multipage-pdf", { print: true })' in js
    assert ".style" not in js and "cssText" not in js and 'setAttribute("style"' not in js  # no inline styles (CSP)
    assert ".innerHTML" not in js and ".outerHTML" not in js and "eval(" not in js
    inval = js.split("function invalidate(message) {", 1)[1].split("\n  }", 1)[0]
    assert "printing.seq++" in inval and "printReset()" in inval and "el.print.disabled = true" in inval


# --- POST /api/verify (single label) ---------------------------------------------------------------

@pytest.mark.parametrize("t, lang, dpi", [("A", "en", 203), ("B", "en", 300), ("C", "zh-TW", 600), ("A", "zh-TW", 600),
                                          ("B", "zh-TW", 203), ("C", "en", 300)])
def test_verify_ok_png_equals_preview_and_renderer(client, font, t, lang, dpi):
    s = single(t=t, lang=lang, dpi=dpi)
    p = preview(client, s)
    r = verify(client, s, p)
    assert r.status_code == 200 and is_json_only(r)
    v = r.json()
    png = png_of(p["image"])
    assert v["ok"] is True and v["preview_token"] == p["preview_token"] and v["data_sha256"] == p["data_sha256"]
    assert v["png_sha256"] == p["png_sha256"] == hashlib.sha256(png).hexdigest()           # the shown image itself
    from labelgen.app.data import load_snapshot
    L = build_layout(load_snapshot(V2_DATA), "FIA01", s["product_sn"], font=font, template=TEMPLATES[t], dpi=dpi,
                     lang=lang, base_url=BASE, fields=tuple(s["fields"]), show_na=False)
    assert hashlib.sha256(render(L, font, "png")).hexdigest() == v["png_sha256"]          # accepted renderer
    lab = v["label"]
    assert (lab["template"], lab["width_mm"], lab["height_mm"], lab["dpi"]) == (t, TEMPLATES[t].width_mm, TEMPLATES[t].height_mm, dpi)
    assert Image.open(io.BytesIO(png)).size == (lab["width_px"], lab["height_px"])
    assert lab["width_px"] == round(TEMPLATES[t].width_mm * dpi / 25.4) and lab["height_px"] == round(TEMPLATES[t].height_mm * dpi / 25.4)
    assert (lab["product_type"], lab["product_sn"], lab["is_mock_data"]) == ("FIA01", s["product_sn"], p["label"]["is_mock_data"])
    assert v["settings"] == p["settings"]


def test_verify_mock_data_label_keeps_its_mark(client):
    meta = client.get("/api/meta").json()
    mock = [x for x in meta["products"] if x["is_mock_data"]]
    assert mock, "the Demo data has Mock Data products"
    s = single(sn=mock[0]["product_sn"]) if mock[0]["product_type"] == "FIA01" else \
        {**single(), "product_type": mock[0]["product_type"], "product_sn": mock[0]["product_sn"]}
    p = preview(client, s)
    v = verify(client, s, p).json()
    assert v["label"]["is_mock_data"] is True and v["png_sha256"] == p["png_sha256"]       # the printed PNG = preview


@pytest.mark.parametrize("change", [
    {"product_sn": "9875513-04159"}, {"template": "A"}, {"dpi": 600}, {"lang": "zh-TW"}, {"fields": ["voltage"]},
    {"show_na": True}, {"base_url": "http://localhost:8001/x"}])
def test_verify_refuses_changed_settings(client, change):
    s = single()
    p = preview(client, s)
    s2 = {**s, **change}
    if "template" in change:
        s2["fields"] = list(F.DEFAULT_FIELDS_BY_TEMPLATE[change["template"]])
    r = verify(client, s2, p)
    assert r.status_code == 409 and is_json_only(r)
    assert r.json()["error"]["code"] == "PREVIEW_STALE" and r.json()["error"]["details"] == "settings_changed"


def test_verify_refuses_after_data_update(tmp_client_c3c):
    c, data = tmp_client_c3c
    s = single()
    p = preview(c, s)
    assert verify(c, s, p).status_code == 200
    recs = json.loads(data.read_text(encoding="utf-8"))
    recs[0]["voltage"] = "3.9"
    data.write_text(json.dumps(recs, ensure_ascii=False), encoding="utf-8")
    for claim in (p["data_sha256"], hashlib.sha256(data.read_bytes()).hexdigest(), "0" * 64):
        r = verify(c, s, p, data_sha256=claim)                     # no client value bypasses the check
        assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed" and is_json_only(r)
    p2 = preview(c, s)                                             # the operator previews again, then prints
    r = verify(c, s, p2)
    assert r.status_code == 200 and r.json()["png_sha256"] == p2["png_sha256"] != p["png_sha256"]


@pytest.fixture
def tmp_client_c3c(tmp_path):
    import shutil
    data = tmp_path / "products.json"
    shutil.copyfile(V2_DATA, data)
    return TestClient(create_app(cfg(data)), base_url=URL), data


@pytest.mark.parametrize("lang, text", [
    ("en", "The preview has expired (for example, the server was restarted). Generate the preview again."),
    ("zh-TW", "預覽已失效（例如伺服器已重新啟動），請重新產生預覽。")])
def test_verify_restart_forged_and_no_preview(lang, text):
    s = single()
    old = TestClient(create_app(cfg()), base_url=URL)
    p = preview(old, s)
    new = TestClient(create_app(cfg()), base_url=URL)                                     # server restarted
    r = verify(new, s, p, lang=lang)
    assert r.status_code == 409 and r.json()["error"] == {"code": "PREVIEW_STALE", "details": "preview_expired", "message": text}
    for forged in ("0" * 64, "f" * 64, hashlib.sha256(b"forged").hexdigest()):           # forged / never previewed
        r = verify(new, s, p, preview_token=forged)
        assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired" and is_json_only(r)
    assert verify(new, s, preview(new, s)).status_code == 200


def test_single_and_batch_tokens_are_not_interchangeable_for_print(client):
    s = single()
    sp = preview(client, s)
    b = bs()
    bp = bpreview(client, b).json()
    r = verify(client, s, sp, preview_token=bp["batch_token"])                             # batch token -> single print
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    r = bdownload(client, b, bp, kind="multipage-pdf", batch_token=sp["preview_token"])    # single token -> batch print
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired" and is_json_only(r)
    one = bs([{"product_type": "FIA01", "product_sn": "9875513-04158"}])
    op = bpreview(client, one).json()
    r = verify(client, s, sp, preview_token=op["batch_token"])                             # one-product batch != single
    assert r.status_code == 409


def test_verify_layout_and_render_failures_give_json_only(client, monkeypatch, tmp_path):
    r = verify(client, single(t="A", fields=["voltage"], base_url="https://labels.example.com/" + "a" * 173),
               {"preview_token": "0" * 64, "data_sha256": "0" * 64})
    assert r.status_code == 422 and r.json()["error"]["code"] == "QR_TOO_DENSE" and is_json_only(r)
    r = verify(client, single(base_url="ftp://example.com"), {"preview_token": "0" * 64, "data_sha256": "0" * 64})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"
    c = TestClient(create_app(cfg()), base_url=URL)
    s = single()
    p = preview(c, s)

    def broken(layout, font, fmt):
        raise RenderError("simulated renderer failure at C:\\secret\\path")
    monkeypatch.setattr(servicemod, "render", broken)
    r = verify(c, s, p)
    assert r.status_code == 500 and r.json()["error"]["code"] == "RENDER_FAILED" and is_json_only(r)
    assert "secret" not in r.text and "Traceback" not in r.text
    monkeypatch.undo()
    data = tmp_path / "products.json"
    data.write_text(V2_DATA.read_text(encoding="utf-8"), encoding="utf-8")
    c2 = TestClient(create_app(cfg(data)), base_url=URL)
    p2 = preview(c2, s)
    data.write_text("{not json", encoding="utf-8")
    r = verify(c2, s, p2)
    assert r.status_code == 503 and r.json()["error"]["code"] == "DATA_UNAVAILABLE" and is_json_only(r)
    assert str(tmp_path) not in r.text and "products.json" not in r.text


@pytest.mark.parametrize("bad", [{"format": "png"}, {"image": "data:image/png;base64,AAAA"}, {"png_sha256": "0" * 64},
                                 {"preview_token": "X" * 64}, {"preview_token": "0" * 63}, {"data_sha256": None},
                                 {"dpi": "300"}, {"template": "D"}])
def test_verify_strict_model(client, bad):
    s = single()
    p = preview(client, s)
    r = verify(client, s, p, **bad)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST" and is_json_only(r)


def test_verify_missing_token_is_refused(client):
    r = client.post("/api/verify", json=single(), headers=ORIGIN)
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_REQUEST"


def test_verify_body_limit_8k(client):
    assert MAX_BODY_BYTES == 8 * 1024
    s = single()
    p = preview(client, s)
    base = json.dumps({**s, "preview_token": p["preview_token"], "data_sha256": p["data_sha256"]}).encode()
    h = {**ORIGIN, "Content-Type": "application/json"}
    assert client.post("/api/verify", content=base + b" " * (8 * 1024 - len(base)), headers=h).status_code == 200
    r = client.post("/api/verify", content=base + b" " * (8 * 1024 + 1 - len(base)), headers=h)
    assert r.status_code == 413 and r.json()["error"]["code"] == "REQUEST_TOO_LARGE"


def test_verify_route_guards(client):
    s = single()
    p = preview(client, s)
    body = json.dumps({**s, "preview_token": p["preview_token"], "data_sha256": p["data_sha256"]}).encode()
    j = {"Content-Type": "application/json"}
    assert client.post("/api/verify", content=body, headers=j).status_code == 403                      # no Origin
    assert client.post("/api/verify", content=body, headers={**ORIGIN, **j, "Origin": "http://evil.example"}).status_code == 403
    assert client.post("/api/verify", content=body, headers={**ORIGIN, **j, "Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.post("/api/verify", content=body, headers={**ORIGIN, "Content-Type": "text/plain"}).status_code == 415
    assert client.post("/api/verify", content=body, headers={**ORIGIN, **j, "Host": "evil.example"}).status_code == 400
    assert client.get("/api/verify").status_code == 405
    r = client.options("/api/verify", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert not any(k.lower().startswith("access-control-") for k in r.headers)
    ok = client.post("/api/verify", content=body, headers={**ORIGIN, **j})
    for resp in (ok, r, client.post("/api/verify", content=b"{}", headers={**ORIGIN, **j})):
        assert resp.headers["cache-control"] == "no-store" and resp.headers["x-content-type-options"] == "nosniff"
        assert resp.headers["content-security-policy"] == CSP_C3B
    assert ok.status_code == 200 and "x-preview-token" not in ok.headers


@pytest.mark.parametrize("path", ["/api/verify/../app.py", "/api/verify/x", "/api/batch/verify", "/api/print"])
def test_no_other_print_routes(client, path):
    assert client.get(path).status_code in (404, 405)
    assert client.post(path, json={}, headers=ORIGIN).status_code in (404, 405)


def test_verify_uses_the_single_render_slots(client):
    s = single()
    p = preview(client, s)
    sem = client.app.state.renders
    held = 0
    while sem.acquire(blocking=False):
        held += 1
    try:
        assert held == 4
        r = verify(client, s, p)
        assert r.status_code == 429 and r.json()["error"]["code"] == "BUSY" and is_json_only(r)
    finally:
        for _ in range(held):
            sem.release()
    assert verify(client, s, p).status_code == 200


def test_verify_writes_nothing(client):
    def state():
        return {q: hashlib.sha256(q.read_bytes()).hexdigest() for d in ("output", "v2/data")
                for q in sorted((ROOT / d).rglob("*")) if q.is_file()}
    before = state()
    s = single()
    verify(client, s, preview(client, s))
    assert state() == before


# --- batch print (= the multi-page PDF download, checked and built in one request) -------------------

@pytest.mark.parametrize("t, lang, dpi", [("B", "en", 300), ("C", "zh-TW", 600), ("A", "en", 203)])
def test_batch_print_pdf_pages(client, t, lang, dpi):
    s = bs(t=t, lang=lang, dpi=dpi)
    p = bpreview(client, s).json()
    r = bdownload(client, s, p, kind="multipage-pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.headers["content-security-policy"] == "default-src 'none'; sandbox"
    assert r.headers["cache-control"] == "no-store" and r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["content-disposition"] == f'attachment; filename="labels_{t}_{lang}_{dpi}dpi_5items.pdf"'
    plan, font = core_plan(s)
    assert r.content == build_multipage_pdf(plan, font)[0]                     # same bytes as the core output
    pages = read_pdf_pages(r.content)
    tpl = TEMPLATES[t]
    assert len(pages) == len(p["items"]) == 5                                  # one page per product
    for pg, it in zip(pages, p["items"]):                                     # preview order
        w_px, h_px = round(tpl.width_mm * dpi / 25.4), round(tpl.height_mm * dpi / 25.4)
        assert pg["size"] == (w_px, h_px)                                      # DPI kept
        # page = image pixels at the DPI (accepted C1 / C3-A PDF rule); differs from the nominal mm only by
        # pixel rounding (< 0.5 px, at most 0.0626 mm at 203 DPI)
        assert pg["mediabox"] == pytest.approx([0, 0, w_px * 72 / dpi, h_px * 72 / dpi], abs=1e-3)
        assert abs(pg["mediabox"][2] / PT_PER_MM - tpl.width_mm) < 0.5 * 25.4 / dpi + 1e-3
        assert abs(pg["mediabox"][3] / PT_PER_MM - tpl.height_mm) < 0.5 * 25.4 / dpi + 1e-3
        assert pg["image"].tobytes() == Image.open(io.BytesIO(png_of(it["image"]))).tobytes()     # lossless
        assert hashlib.sha256(png_of(it["image"])).hexdigest() == it["png_sha256"]
        assert [x.text for x in zxingcpp.read_barcodes(pg["image"])] == [it["qr"]["url"]]


def test_batch_print_order_follows_the_preview(client):
    items = list(reversed(ITEMS))
    s = bs(items)
    p = bpreview(client, s).json()
    pages = read_pdf_pages(bdownload(client, s, p, kind="multipage-pdf").content)
    assert [(it["product_type"], it["product_sn"]) for it in p["items"]] == [(i["product_type"], i["product_sn"]) for i in items]
    for pg, it in zip(pages, p["items"]):
        assert pg["image"].tobytes() == Image.open(io.BytesIO(png_of(it["image"]))).tobytes()
    r = bdownload(client, bs(ITEMS), p, kind="multipage-pdf")                 # another order -> refused
    assert r.status_code == 409 and r.json()["error"]["details"] == "settings_changed" and is_json_only(r)


@pytest.mark.parametrize("change", [{"items": ITEMS[:4]}, {"template": "A", "fields": list(F.DEFAULT_FIELDS_BY_TEMPLATE["A"])},
                                    {"dpi": 600}, {"lang": "zh-TW"}, {"show_na": True}, {"base_url": "http://localhost:8001/x"}])
def test_batch_print_refuses_changes(client, change):
    s = bs()
    p = bpreview(client, s).json()
    r = bdownload(client, {**s, **change}, p, kind="multipage-pdf")
    assert r.status_code == 409 and r.json()["error"]["details"] == "settings_changed" and is_json_only(r)


def test_batch_print_refuses_data_update_restart_and_forgery(tmp_path):
    import shutil
    data = tmp_path / "products.json"
    shutil.copyfile(V2_DATA, data)
    c = TestClient(create_app(cfg(data)), base_url=URL)
    s = bs()
    p = bpreview(c, s).json()
    recs = json.loads(data.read_text(encoding="utf-8"))
    recs[1]["voltage"] = "3.9"
    data.write_text(json.dumps(recs, ensure_ascii=False), encoding="utf-8")
    r = bdownload(c, s, p, kind="multipage-pdf")
    assert r.status_code == 409 and r.json()["error"]["details"] == "data_changed" and is_json_only(r)
    p2 = bpreview(c, s).json()
    new = TestClient(create_app(cfg(data)), base_url=URL)                     # server restarted
    r = bdownload(new, s, p2, kind="multipage-pdf")
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    r = bdownload(new, s, p2, kind="multipage-pdf", batch_token="0" * 64)
    assert r.status_code == 409 and r.json()["error"]["details"] == "preview_expired"
    r = bdownload(c, s, p2, kind="multipage-pdf")
    assert r.status_code == 200 and r.content == build_multipage_pdf(*core_plan(s, data))[0]


def test_batch_print_busy_timeout_and_failure_give_nothing(monkeypatch):
    c = TestClient(create_app(cfg()), base_url=URL)
    s = bs()
    p = bpreview(c, s).json()
    slots = c.app.state.batch_slots
    assert slots.acquire(blocking=False)
    try:
        r = bdownload(c, s, p, kind="multipage-pdf")
        assert r.status_code == 429 and r.json()["error"]["code"] == "BATCH_BUSY" and is_json_only(r)
    finally:
        slots.release()
    from labelgen.app.batch import Deadline
    ticks = iter(range(0, 10**6, 10))
    monkeypatch.setattr(servicemod, "Deadline", lambda: Deadline(95, clock=lambda: next(ticks)))
    r = bdownload(c, s, p, kind="multipage-pdf")
    assert r.status_code == 503 and r.json()["error"]["code"] == "BATCH_TIMEOUT" and is_json_only(r) and slot_free(c)
    monkeypatch.undo()

    def broken(*a, **k):
        raise RenderError("simulated PDF failure")
    monkeypatch.setattr(servicemod, "build_multipage_pdf", broken)
    r = bdownload(c, s, p, kind="multipage-pdf")
    assert r.status_code == 500 and r.json()["error"]["code"] == "RENDER_FAILED" and is_json_only(r) and slot_free(c)
    monkeypatch.undo()
    r = bdownload(c, s, p, kind="multipage-pdf")                               # nothing retried automatically
    assert r.status_code == 200


def test_batch_print_layout_failure_refused(client):
    r = bpreview(client, bs(t="A", fields=["voltage"], base_url="https://labels.example.com/" + "a" * 173), ok=False)
    assert r.status_code == 422 and r.json()["error"]["code"] == "BATCH_FAILED" and "batch_token" not in r.text


# --- i18n ---------------------------------------------------------------------------------------------

def test_print_strings_in_both_languages():
    from labelgen.web import i18n
    keys = ("sec_print", "print_button", "print_hint", "print_verifying", "print_ready", "print_done", "print_refreshed",
            "print_mismatch", "print_unavailable", "print_blocked", "batch_print_button", "batch_print_hint",
            "batch_print_done")
    for lang in ("en", "zh-TW"):
        assert all(i18n.UI[lang].get(k) for k in keys)
    assert set(i18n.UI["en"]) == set(i18n.UI["zh-TW"])
    assert "100" in i18n.UI["en"]["print_hint"] and "100%" in i18n.UI["zh-TW"]["print_hint"]
    assert "snapshot" in i18n.UI["en"]["batch_print_done"] and "快照" in i18n.UI["zh-TW"]["batch_print_done"]
