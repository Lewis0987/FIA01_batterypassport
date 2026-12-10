"""L2-A3 URL routing: product page at "/FIA01/{ProductSN}" (no version prefix) next to the legacy "/v3/{T}/{SN}".

Both paths return the same shell (page.html) with the same headers; no redirect in either direction; the API path
(/api/v1/labels/...) is unchanged; everything that is not exactly "/FIA01/{one segment}" stays a JSON 404.
"""
import pytest

from .conftest import CSP, PAGE, REAL_RECORDS, SECURITY_HEADERS

NOT_FOUND = {"ok": False, "error": {"code": "NOT_FOUND", "message": "Not found"}}
METHOD_NOT_ALLOWED = {"ok": False, "error": {"code": "METHOD_NOT_ALLOWED", "message": "Method not allowed"}}
FIA01 = [r for r in REAL_RECORDS if r["product_type"] == "FIA01"]


def test_all_demo_products_are_fia01():
    assert len(FIA01) == len(REAL_RECORDS) == 5


@pytest.mark.parametrize("rec", FIA01, ids=[r["product_sn"] for r in FIA01])
@pytest.mark.parametrize("query", ["", "?lang=en", "?lang=zh-TW"])
def test_new_and_legacy_paths_return_the_same_shell(site_client, rec, query):   # T51, T52, T57
    new = site_client.get(f"/FIA01/{rec['product_sn']}{query}", follow_redirects=False)
    old = site_client.get(f"/v3/FIA01/{rec['product_sn']}{query}", follow_redirects=False)
    for r in (new, old):
        assert r.status_code == 200 and "location" not in r.headers
        assert r.headers["content-type"] == "text/html; charset=utf-8"
        assert r.content == PAGE.read_bytes()
        assert r.headers["content-security-policy"] == CSP
        for k, v in SECURITY_HEADERS.items():
            assert r.headers[k] == v
        assert "set-cookie" not in r.headers
    assert new.content == old.content


def test_unknown_fia01_product_gets_the_shell_like_legacy(site_client):          # T63: the API answers 404
    for sn in ("9875513-09999", "A" * 65, "%3Cscript%3E"):
        assert site_client.get(f"/FIA01/{sn}").content == site_client.get(f"/v3/FIA01/{sn}").content == PAGE.read_bytes()
    r = site_client.get("/api/v1/labels/FIA01/9875513-09999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "PRODUCT_NOT_FOUND"


@pytest.mark.parametrize("path", [
    "/FIA01", "/FIA01/", "/FIA01/9875513-04158/", "/FIA01/9875513-04158/extra", "/FIA01/9875513%2F04158",
    "/fia01/9875513-04158", "/Fia01/9875513-04158", "/FIA02/9875513-04158", "/NOPE/x", "/v3/v3/FIA01/9875513-04158",
    "/v4/FIA01/9875513-04158", "/%46IA01x/9875513-04158",
])
def test_other_paths_stay_json_404(site_client, path):                            # T49, T63
    r = site_client.get(path, follow_redirects=False)
    assert r.status_code == 404 and "location" not in r.headers
    assert r.headers["content-type"] == "application/json"
    assert r.json() == NOT_FOUND


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
def test_new_path_is_get_only(site_client, method):                                # T64
    r = site_client.request(method, "/FIA01/9875513-04158")
    assert r.status_code == 405 and r.headers["allow"] == "GET"
    if method != "HEAD":
        assert r.json() == METHOD_NOT_ALLOWED


def test_encoded_traversal_is_handled_like_legacy(site_client):                   # T63
    # "/../" is resolved by the client before sending; encoded forms reach the server. The page is a fixed file and the
    # API validates identifiers, so the new path must behave exactly like the legacy one (no file is read from the path).
    for seg in ("%2e%2e", "%2E%2E%2Fsite.py", "..%2Fsite.py", "%2e%2e%5Csite.py"):
        new = site_client.get(f"/FIA01/{seg}", follow_redirects=False)
        old = site_client.get(f"/v3/FIA01/{seg}", follow_redirects=False)
        assert (new.status_code, new.content) == (old.status_code, old.content), seg
        assert new.content in (PAGE.read_bytes(),) or new.json() == NOT_FOUND


def test_api_contract_unchanged(site_client):                                      # T58
    r = site_client.get("/api/v1/labels/FIA01/9875513-04158")
    assert r.status_code == 200 and r.headers["content-type"] == "application/json"
    body = r.json()
    assert body["ok"] is True and len(body["data"]) == 26
    assert site_client.get("/api/v3/labels/FIA01/9875513-04158").status_code == 404


def test_assets_stay_under_v3_assets(site_client):                                  # T59
    page = PAGE.read_text(encoding="utf-8")
    for name in ("v3-label.css", "v3-core.js", "v3-page.js", "etica-logo-combined.svg", "etica-logo.svg"):
        assert f'"/v3-assets/{name}"' in page
        assert site_client.get(f"/v3-assets/{name}").status_code == 200
    assert site_client.get("/FIA01/v3-core.js").content == PAGE.read_bytes()      # a segment, not an asset (shell)
    assert site_client.get("/assets/v3-core.js").status_code == 404
