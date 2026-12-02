"""C3 Runtime N1: paper / scale / margin / header-footer hint in the print areas (text only). TestClient only.

The browser and the printer driver decide the paper, margins, scaling and headers / footers of the print dialog; the
page cannot force them. N1 only adds the operator hint (UI and PRINT.md); the print flow, Print CSS, print API,
Renderer and security settings stay exactly as accepted in C3-C.
"""

import hashlib
import html as htmlmod

from markupsafe import escape as jinja_escape
import json

import pytest
from fastapi.testclient import TestClient

from labelgen.web import i18n
from labelgen.web.app import SECURITY_HEADERS, create_app

from .conftest import ROOT
from .test_web_c3b import URL, cfg

WEB = ROOT / "labelgen" / "web"
PAPER = {
    "zh-TW": "列印前請確認紙張尺寸與標籤相同、縮放比例為 100%、邊界為無（若支援），並關閉頁首及頁尾。",
    "en": "Before printing, select the matching label paper size, set the scale to 100% (actual size), use no margins "
          "where supported, and disable headers and footers.",
}
CSP =("default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; "
       "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")


def esc(s):
    return str(jinja_escape(s))   # the same escaping as the Jinja2 template


def accepted_sha(rel):
    rows = (ROOT / "reports/v2c/c3c/changed_files.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {r.split("\t")[1]: r.split("\t")[3] for r in rows}[rel]


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(cfg()), base_url=URL)


def test_paper_hint_text_exact_both_languages():
    assert i18n.UI["zh-TW"]["print_paper_hint"] == PAPER["zh-TW"]
    assert i18n.UI["en"]["print_paper_hint"] == PAPER["en"]
    assert "PDF" in i18n.UI["en"]["print_pdf_hint"] and "PDF" in i18n.UI["zh-TW"]["print_pdf_hint"]
    assert "另存為 PDF" in i18n.UI["zh-TW"]["print_pdf_hint"] and "Save as PDF" in i18n.UI["en"]["print_pdf_hint"]
    assert set(i18n.UI["en"]) == set(i18n.UI["zh-TW"])


@pytest.mark.parametrize("ui", ["en", "zh-TW"])
def test_hints_shown_in_both_print_areas(client, ui):
    page = client.get(f"/?ui={ui}").text
    t = i18n.UI[ui]
    paper = f'<p class="hint">{esc(t["print_paper_hint"])}</p>'
    pdf = f'<p class="hint">{esc(t["print_pdf_hint"])}</p>'
    single = page.split('<div id="single-output">', 1)[1].split('<div id="batch-output" hidden>', 1)[0]
    batch = page.split('<div id="batch-output" hidden>', 1)[1].split("</section>", 1)[0]
    # single print area: existing hint, then paper hint, then PDF advice, then the (unchanged) print button
    sp = single.split(f'<h3>{t["sec_print"]}</h3>', 1)[1].split('<h3>', 1)[0]
    assert sp.index(esc(t["print_hint"])) < sp.index(paper) < sp.index(pdf) < sp.index('id="print-label"')
    # batch print area: batch hint, then paper hint, then the (unchanged) batch print button
    bp = batch.split(f'<h3>{t["sec_print"]}</h3>', 1)[1].split('<h3>', 1)[0]
    assert bp.index(esc(t["batch_print_hint"])) < bp.index(paper) < bp.index('id="batch-print"')
    assert page.count(paper) == 2 and page.count(pdf) == 1
    # the hints are also in the UI strings sent to app.js (unused there, same as every other UI string)
    ui_json = json.loads(htmlmod.unescape(page.split('<script type="application/json" id="ui-strings">', 1)[1].split("</script>", 1)[0]))
    assert ui_json["print_paper_hint"] == t["print_paper_hint"]


@pytest.mark.parametrize("ui", ["en", "zh-TW"])
def test_no_new_ids_styles_scripts_or_resources(client, ui):
    page = client.get(f"/?ui={ui}").text
    before = (ROOT / "reports/v2c/c3_runtime_fix/before/labelgen_web_templates_index.html.bin").read_text(encoding="utf-8")
    import re
    tag_ids = lambda s: sorted(re.findall(r'id="([^"]+)"', s))  # noqa: E731
    assert tag_ids(page) == sorted(re.findall(r'id="([^"{]+)"', before))   # no new element ids
    assert " style=" not in page and "<style" not in page and page.count("<script") == 2
    assert re.findall(r'(?:src|href)="([^"]+)"', page) == ["data:,", "/static/app.css", "/?ui=en", "/?ui=zh-TW", "/static/app.js"]


def test_print_code_css_api_unchanged(client):
    # app.js / app.css / app.py / service.py / models.py are byte-identical to the accepted C3-C state
    for rel in ("labelgen/web/static/app.js", "labelgen/web/static/app.css", "labelgen/web/app.py",
                "labelgen/web/service.py", "labelgen/web/models.py"):
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == accepted_sha(rel), rel
    assert client.get("/static/app.js").content == (WEB / "static/app.js").read_bytes()
    assert client.get("/static/app.css").content == (WEB / "static/app.css").read_bytes()


def test_csp_and_headers_unchanged(client):
    assert SECURITY_HEADERS["Content-Security-Policy"] == CSP
    for r in (client.get("/?ui=en"), client.get("/?ui=zh-TW")):
        assert r.headers["content-security-policy"] == CSP and r.headers["cache-control"] == "no-store"
        assert r.headers["x-content-type-options"] == "nosniff"


def test_existing_print_strings_unchanged():
    before = (ROOT / "reports/v2c/c3_runtime_fix/before/labelgen_web_i18n.py.bin").read_text(encoding="utf-8")
    ns = {}
    exec(compile(before, "i18n_before", "exec"), ns)
    for lang in ("en", "zh-TW"):
        old, new = ns["UI"][lang], i18n.UI[lang]
        assert set(new) - set(old) == {"print_paper_hint", "print_pdf_hint"}
        assert all(new[k] == old[k] for k in old)            # every existing string unchanged
