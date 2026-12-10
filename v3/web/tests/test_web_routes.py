"""V3 site routes: the CSR page shell, the 3 whitelisted assets, and the unchanged API (pure backend vs site)."""

import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from v3.app.main import create_app
from v3.web.site import create_site

from .conftest import (
    ASSET_TYPES,
    ASSETS,
    PAGE,
    REAL_IDS,
    REAL_RECORDS,
    ROOT,
    CountingProvider,
    provider_for,
)

API_PATHS = {"/api/v1/health", "/api/v1/labels/{product_type}/{product_sn}"}
SITE_PATHS = API_PATHS | {"/v3/{product_type}/{product_sn}", "/FIA01/{product_sn}", "/v3-assets/{name}"}  # L2-A3: + /FIA01/
NOT_FOUND = {"ok": False, "error": {"code": "NOT_FOUND", "message": "Not found"}}
METHOD_NOT_ALLOWED = {"ok": False, "error": {"code": "METHOD_NOT_ALLOWED", "message": "Method not allowed"}}


def method_paths(app):
    return {r.path for r in app.routes if hasattr(r, "methods")}


# ---------- application separation ----------

def test_site_is_a_separate_application_instance():
    from v3.app import main as backend
    from v3.web import site

    assert site.app is not backend.app
    assert method_paths(site.app) == SITE_PATHS
    assert method_paths(backend.app) == API_PATHS                 # backend module-level app unchanged
    assert method_paths(create_app()) == API_PATHS                # a fresh backend app has only the 2 API routes
    assert all(sorted(r.methods) == ["GET"] for r in site.app.routes if hasattr(r, "methods"))
    assert site.app.docs_url is None and site.app.redoc_url is None and site.app.openapi_url is None
    assert site.app.router.redirect_slashes is False


def test_importing_the_site_does_not_change_the_backend_app():
    code = ("import v3.app.main as m; before = sorted(r.path for r in m.app.routes);"
            "import v3.web.site;"
            "after = sorted(r.path for r in m.app.routes); print(before == after, len(after))")
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split()[0] == "True"


def test_each_create_site_call_builds_a_new_app(real_copy):
    a, b = create_site(provider_for(real_copy)), create_site(provider_for(real_copy))
    assert a is not b
    assert method_paths(a) == method_paths(b) == SITE_PATHS


# ---------- page shell ----------

@pytest.mark.parametrize("rec", REAL_RECORDS, ids=REAL_IDS)
def test_product_page_is_the_fixed_shell(site_client, rec):
    r = site_client.get(f"/v3/{rec['product_type']}/{rec['product_sn']}")
    assert r.status_code == 200
    assert r.headers["content-type"] == "text/html; charset=utf-8"
    assert r.content == PAGE.read_bytes()


def test_all_product_pages_are_byte_identical(site_client):
    bodies = {site_client.get(f"/v3/{r['product_type']}/{r['product_sn']}").content for r in REAL_RECORDS}
    bodies |= {site_client.get(p).content for p in ("/v3/FIA01/9875513-09999", "/v3/NOPE/x", "/v3/FIA_01/x",
                                                     "/v3/FIA01/9875513-04158?lang=zh-TW")}
    assert len(bodies) == 1


def test_shell_contains_no_product_data(site_client):
    shell = site_client.get("/v3/FIA01/9875513-04158").text
    values = set()
    for rec in REAL_RECORDS:
        for v in rec.values():
            for item in (v if isinstance(v, list) else [v]):
                if isinstance(item, str) and len(item) >= 4:
                    values.add(item)
    assert values, "real data has text values"
    leaked = sorted(v for v in values if v in shell)
    assert leaked == []
    for word in ("FIA01", "9875513", "is_mock_data", "products.json", "\"data\""):
        assert word not in shell


def test_page_request_reads_no_product_data(real_copy):
    counting = CountingProvider(provider_for(real_copy))
    with TestClient(create_site(counting)) as c:
        assert counting.check_calls == 1                          # startup validation only
        for rec in REAL_RECORDS:
            assert c.get(f"/v3/{rec['product_type']}/{rec['product_sn']}").status_code == 200
        for name in ASSET_TYPES:
            assert c.get(f"/v3-assets/{name}").status_code == 200
        assert counting.get_calls == 0
        c.get("/api/v1/labels/FIA01/9875513-04158")
        assert counting.get_calls == 1                            # only the API reads data


def test_unknown_or_invalid_product_still_gets_the_shell(site_client):
    # Demo behaviour (documented in FRONTEND.md): the shell is HTTP 200; the API answers 404 and the page shows it.
    for path in ("/v3/FIA01/9875513-09999", "/v3/fia01/9875513-04158", "/v3/FIA_01/x", "/v3/" + "A" * 65 + "/x",
                 "/v3/%3Cscript%3E/x"):
        r = site_client.get(path)
        assert r.status_code == 200 and r.content == PAGE.read_bytes(), path


@pytest.mark.parametrize("path", ["/v3", "/v3/", "/v3/FIA01", "/v3/FIA01/", "/v3/FIA01/9875513-04158/",
                                  "/v3/FIA01/9875513-04158/extra", "/v3/FIA01/9875513%2F04158", "/V3/FIA01/9875513-04158",
                                  "/v3-assets", "/v3-assets/", "/static/css/label.css"])
def test_non_page_paths_are_json_404(site_client, path):
    r = site_client.get(path, follow_redirects=False)
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/json"
    assert r.json() == NOT_FOUND
    assert "location" not in r.headers


@pytest.mark.parametrize("path", ["/v3/FIA01/9875513-04158", "/v3-assets/v3-page.js"])
@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
def test_page_and_assets_are_get_only(site_client, method, path):
    r = site_client.request(method, path)
    assert r.status_code == 405
    assert r.headers["allow"] == "GET"
    if method != "HEAD":
        assert r.json() == METHOD_NOT_ALLOWED


# ---------- assets ----------

@pytest.mark.parametrize("name", sorted(ASSET_TYPES))
def test_whitelisted_assets(site_client, name):
    r = site_client.get(f"/v3-assets/{name}")
    assert r.status_code == 200
    assert r.headers["content-type"] == ASSET_TYPES[name]
    assert r.content == (ASSETS / name).read_bytes()


def test_assets_directory_has_exactly_the_whitelisted_files():
    assert sorted(p.name for p in ASSETS.iterdir()) == sorted(ASSET_TYPES)


@pytest.mark.parametrize("path", [
    "/v3-assets/V3-PAGE.JS", "/v3-assets/v3-page.JS", "/v3-assets/v3-page.js.map", "/v3-assets/v3-page",
    "/v3-assets/page.html", "/v3-assets/site.py", "/v3-assets/__init__.py", "/v3-assets/products.json",
    "/v3-assets/label.css", "/v3-assets/core.test.cjs", "/v3-assets/conftest.py",
    "/v3-assets/..%2Fsite.py", "/v3-assets/%2e%2e%2fsite.py", "/v3-assets/..%5Csite.py", "/v3-assets/%2e%2e",
    "/v3-assets/assets%2Fv3-page.js", "/v3-assets/v3-page.js%00", "/v3-assets/v3-page.js%20",
    "/v3-assets/v3-page.js/", "/v3-assets/x/v3-page.js",
    "/v3-assets/..%2F..%2Fv2%2Fdata%2Fproducts.json", "/v3-assets/%2E%2E%2F%2E%2E%2Fapp%2Fmain.py",
])
def test_other_asset_names_and_traversal_are_404(site_client, path):
    r = site_client.get(path, follow_redirects=False)
    assert r.status_code == 404, path
    assert r.headers["content-type"] == "application/json"
    assert r.json() == NOT_FOUND
    for leak in (b"import ", b"def ", b"product_sn", b"<!doctype", b"pytest"):
        assert leak not in r.content


# ---------- API through the site == pure backend ----------

API_REQUESTS = (
    [("GET", f"/api/v1/labels/{r['product_type']}/{r['product_sn']}") for r in REAL_RECORDS]
    + [("GET", "/api/v1/health"), ("GET", "/api/v1/labels/FIA01/9875513-09999"), ("GET", "/api/v1/labels/FIA_01/x"),
       ("GET", "/api/v1/labels/FIA01/9875513-04158/"), ("GET", "/api/v1/nope"), ("GET", "/docs"),
       ("GET", "/redoc"), ("GET", "/openapi.json"), ("POST", "/api/v1/labels/FIA01/9875513-04158"),
       ("HEAD", "/api/v1/health"), ("OPTIONS", "/api/v1/health")]
)


def test_api_responses_identical_on_site_and_backend(real_copy):
    with TestClient(create_site(provider_for(real_copy))) as s, TestClient(create_app(provider_for(real_copy))) as b:
        for method, path in API_REQUESTS:
            rs, rb = s.request(method, path, follow_redirects=False), b.request(method, path, follow_redirects=False)
            assert rs.status_code == rb.status_code, path
            assert rs.content == rb.content, path
            hs = {k: v for k, v in rs.headers.items() if k not in ("date",)}
            hb = {k: v for k, v in rb.headers.items() if k not in ("date",)}
            assert hs == hb, path


def test_api_data_through_site_matches_source(site_client):
    for rec in REAL_RECORDS:
        body = site_client.get(f"/api/v1/labels/{rec['product_type']}/{rec['product_sn']}").json()
        assert set(body) == {"ok", "api_version", "data"}
        assert len(body["data"]) == 26
        assert body["data"]["product_sn"] == rec["product_sn"]
        assert body["data"]["is_mock_data"] == rec.get("is_mock_data")


def test_site_refuses_to_start_on_unusable_data(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("[", encoding="utf-8")
    with pytest.raises(RuntimeError, match="FIA01 V3 startup aborted"):
        with TestClient(create_site(provider_for(bad))):
            pass


def test_site_uses_fia01_v2_data_file_like_the_backend(tmp_path, monkeypatch):
    rec = dict(REAL_RECORDS[0], voltage="7.77")
    f = tmp_path / "env.json"
    f.write_text(json.dumps([rec]), encoding="utf-8")
    monkeypatch.setenv("FIA01_V2_DATA_FILE", str(f))
    with TestClient(create_site()) as c:
        assert c.get(f"/api/v1/labels/{rec['product_type']}/{rec['product_sn']}").json()["data"]["voltage"] == "7.77"
        assert c.get(f"/v3/{rec['product_type']}/{rec['product_sn']}").content == PAGE.read_bytes()
