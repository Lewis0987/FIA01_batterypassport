"""V3 site security: CSP and security headers, no CORS, shell without inline code, JS source scan, malicious data."""

import json
import re
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from v3.web.site import CONTENT_SECURITY_POLICY, create_site

from .conftest import CORE_JS, CSP, CSS, PAGE, PAGE_JS, REAL_RECORDS, SECURITY_HEADERS, provider_for

PAGE_URL = "/v3/FIA01/9875513-04158"
ORIGIN = {"Origin": "http://evil.example"}


def check_headers(r, csp):
    for k, v in SECURITY_HEADERS.items():
        assert r.headers.get(k) == v, k
        assert len(r.headers.get_list(k)) == 1, k
    assert (r.headers.get("content-security-policy") == CSP) if csp else ("content-security-policy" not in r.headers)
    assert not [h for h in r.headers if h.lower().startswith("access-control-")]
    assert "set-cookie" not in r.headers


def test_csp_value():
    assert CONTENT_SECURITY_POLICY == CSP
    for part in ("default-src 'none'", "script-src 'self'", "style-src 'self'", "connect-src 'self'",
                 "frame-ancestors 'none'", "base-uri 'none'", "form-action 'none'"):
        assert part in CSP
    assert "unsafe-inline" not in CSP and "unsafe-eval" not in CSP and "*" not in CSP and "http" not in CSP


@pytest.mark.parametrize("method,path,status,csp", [
    ("GET", PAGE_URL, 200, True),
    ("GET", "/v3/NOPE/x", 200, True),
    ("GET", "/v3-assets/v3-label.css", 200, False),
    ("GET", "/v3-assets/v3-core.js", 200, False),
    ("GET", "/v3-assets/v3-page.js", 200, False),
    ("GET", "/v3-assets/nope.js", 404, False),
    ("GET", "/v3/FIA01", 404, False),
    ("POST", PAGE_URL, 405, False),
    ("HEAD", PAGE_URL, 405, False),
    ("OPTIONS", PAGE_URL, 405, False),
    ("GET", "/api/v1/labels/FIA01/9875513-04158", 200, False),
    ("GET", "/api/v1/labels/FIA01/9875513-09999", 404, False),
    ("GET", "/api/v1/health", 200, False),
    ("GET", "/docs", 404, False),
])
def test_headers_on_site_responses(site_client, method, path, status, csp):
    for headers in (None, ORIGIN, {**ORIGIN, "Access-Control-Request-Method": "GET"}):
        r = site_client.request(method, path, headers=headers)
        assert r.status_code == status
        check_headers(r, csp)


def test_headers_on_503(real_copy):
    with TestClient(create_site(provider_for(real_copy))) as c:
        real_copy.unlink()
        r = c.get("/api/v1/labels/FIA01/9875513-04158")
        assert r.status_code == 503
        check_headers(r, False)
        page = c.get(PAGE_URL)          # the shell does not depend on the data
        assert page.status_code == 200
        check_headers(page, True)


# ---------- the HTML shell ----------

class ShellParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.scripts, self.styles, self.links, self.attrs = [], [], [], [], []
        self._in_script = False
        self.script_text = ""

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        d = dict(attrs)
        self.attrs.extend(k for k, _ in attrs)
        if tag == "script":
            self.scripts.append(d)
            self._in_script = True
        if tag == "style":
            self.styles.append(d)
        if tag == "link":
            self.links.append(d)

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self.script_text += data


def parse_shell():
    p = ShellParser()
    p.feed(PAGE.read_text(encoding="utf-8"))
    return p


def test_shell_has_no_inline_script_style_or_handlers():
    p = parse_shell()
    assert [s.get("src") for s in p.scripts] == ["/v3-assets/v3-core.js", "/v3-assets/v3-page.js"]
    assert all("defer" in s for s in p.scripts)
    assert p.script_text.strip() == ""
    assert p.styles == []
    assert "style" not in p.attrs
    assert not [a for a in p.attrs if a.startswith("on")]
    assert [(l.get("rel"), l.get("href")) for l in p.links] == [("stylesheet", "/v3-assets/v3-label.css")]


def test_shell_has_no_external_or_hardcoded_hosts():
    text = PAGE.read_text(encoding="utf-8")
    for word in ("http:", "https:", "//cdn", "localhost", "127.0.0.1", "8003", "8001", "8002", "<iframe", "<form",
                 "<base", "<object", "<embed", "javascript:"):
        assert word not in text, word
    assert '<meta name="robots" content="noindex, nofollow">' in text
    assert '<meta charset="utf-8">' in text


def test_shell_always_shows_the_v3_demo_notice():
    text = PAGE.read_text(encoding="utf-8")
    assert 'id="demo-notice">V3 Demo — sample data only, not actual product information.</p>' in text


# ---------- JavaScript / CSS source scan ----------

FORBIDDEN_JS = [r"\.innerHTML\b", r"\.outerHTML\b", r"insertAdjacentHTML", r"document\.write", r"\beval\s*\(",
                r"\bnew\s+Function\b", r"setTimeout\s*\(\s*[\"'`]", r"setInterval\s*\(", r"\bimport\s*\(",
                r"XMLHttpRequest", r"localStorage", r"sessionStorage", r"document\.cookie", r"postMessage",
                r"\.src\s*=", r"\.href\s*=", r"location\s*=", r"location\.(assign|replace|href\s*=)",
                r"https?://", r"localhost", r"127\.0\.0\.1", r"\b800[0-3]\b", r"\bwindow\.open\b",
                r"\bsetAttribute\(\s*[\"']on", r"\.on[a-z]+\s*="]


@pytest.mark.parametrize("path", [CORE_JS, PAGE_JS], ids=["v3-core.js", "v3-page.js"])
@pytest.mark.parametrize("pattern", FORBIDDEN_JS)
def test_js_has_no_dangerous_or_hardcoded_api(path, pattern):
    text = path.read_text(encoding="utf-8")
    assert not re.search(pattern, text), pattern


def test_js_writes_page_content_with_text_only():
    page = PAGE_JS.read_text(encoding="utf-8")
    assert "textContent" in page and "createElement" in page
    # setAttribute only with fixed attribute names
    names = set(re.findall(r"setAttribute\(\s*\"([^\"]+)\"", page))
    assert len(re.findall(r"setAttribute\(", page)) == len(re.findall(r"setAttribute\(\s*\"[^\"]+\"", page))
    assert names <= {"data-mock", "lang", "aria-label", "aria-current", "data-view", "aria-busy", "data-card",
                     "aria-labelledby", "data-state", "data-field", "data-status"}


def test_js_fetches_only_the_relative_api_path():
    core = CORE_JS.read_text(encoding="utf-8")
    page = PAGE_JS.read_text(encoding="utf-8")
    assert '"/api/v1/labels/" + encodeURIComponent(productType) + "/" + encodeURIComponent(productSn)' in core
    assert len(re.findall(r"\bfetch\(", core)) == 1 and "env.fetch(apiUrl(" in core
    assert "fetch(" not in page.replace("window.fetch.bind(window)", "")
    assert 'cache: "no-store"' in core and 'credentials: "same-origin"' in core


def test_no_background_polling_or_automatic_retry():
    page = PAGE_JS.read_text(encoding="utf-8")
    core = CORE_JS.read_text(encoding="utf-8")
    assert "setInterval" not in page + core
    assert page.count("load();") == 2          # once at start, once from the retry button click
    assert 'addEventListener("click"' in page


def test_css_has_no_external_resources():
    css = CSS.read_text(encoding="utf-8")
    assert "@import" not in css and "url(" not in css and "http" not in css


# ---------- malicious data through the real API ----------

EVIL = ["<img src=x onerror=alert(1)>", "<script>alert(document.domain)</script>", "\"><svg onload=alert(1)>",
        "javascript:alert(1)", "</dd></dl><h1>x</h1>", "&lt;b&gt;&amp;"]


def test_malicious_text_is_returned_as_json_text_and_never_in_the_shell(tmp_path):
    rec = dict(REAL_RECORDS[0])
    rec.update(manufacturer=EVIL[0], model=EVIL[1][:64], chemistry=EVIL[2], extinguishing_agent=EVIL[4],
               other_certifications=EVIL, documents=["User Manual " + EVIL[5]], disposal_recycling=EVIL[1] + "\n" + EVIL[3])
    f = tmp_path / "evil.json"
    f.write_text(json.dumps([rec], ensure_ascii=False), encoding="utf-8")
    with TestClient(create_site(provider_for(f))) as c:
        api = c.get(f"/api/v1/labels/{rec['product_type']}/{rec['product_sn']}")
        assert api.status_code == 200 and api.headers["content-type"] == "application/json"
        d = api.json()["data"]
        assert d["manufacturer"] == EVIL[0] and d["other_certifications"] == EVIL and d["chemistry"] == EVIL[2]
        shell = c.get(f"/v3/{rec['product_type']}/{rec['product_sn']}")
        assert shell.content == PAGE.read_bytes()
        for e in EVIL:
            assert e not in shell.text


def test_malicious_path_is_never_echoed_by_the_server(site_client):
    for path in ("/v3/%3Cscript%3Ealert(1)%3C%2Fscript%3E/x", "/v3/x/%22%3E%3Csvg%20onload%3Dalert(1)%3E",
                 "/v3/javascript:alert(1)/x"):
        r = site_client.get(path)
        # either the fixed shell (2 segments) or the fixed JSON 404: nothing from the path is echoed
        assert r.content == PAGE.read_bytes() or r.json() == {"ok": False, "error": {"code": "NOT_FOUND", "message": "Not found"}}
        assert "alert(" not in r.text and "onload" not in r.text
