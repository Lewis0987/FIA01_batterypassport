"""Security headers on every response (success and error) and no CORS headers."""

import pytest
from fastapi.testclient import TestClient

from v3.app.main import create_app

from .conftest import SECURITY_HEADERS_EXPECTED, CountingProvider, make_record, provider_for, write_json

LABEL = "/api/v1/labels/FIA01/9875513-04158"
HEALTH = "/api/v1/health"
ORIGIN = {"Origin": "http://evil.example"}
PREFLIGHT = {"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"}


def check(r):
    for name, value in SECURITY_HEADERS_EXPECTED.items():
        assert r.headers.get(name) == value, name
        assert len(r.headers.get_list(name)) == 1, name          # not duplicated
    assert not [h for h in r.headers if h.lower().startswith("access-control-")]
    assert "set-cookie" not in r.headers


CASES = [
    ("GET", LABEL, {}, 200),
    ("GET", HEALTH, {}, 200),
    ("GET", "/api/v1/labels/FIA01/9875513-00000", {}, 404),      # PRODUCT_NOT_FOUND
    ("GET", "/api/v1/labels/FIA_01/x", {}, 404),                # invalid identifier
    ("GET", "/nope", {}, 404),                                  # NOT_FOUND
    ("GET", LABEL + "/", {}, 404),
    ("GET", "/docs", {}, 404),
    ("POST", LABEL, {}, 405),
    ("HEAD", LABEL, {}, 405),
    ("HEAD", HEALTH, {}, 405),
    ("OPTIONS", LABEL, PREFLIGHT, 405),                          # CORS preflight is not answered
    ("GET", LABEL, ORIGIN, 200),                                # cross-origin request: no CORS headers
    ("GET", HEALTH, ORIGIN, 200),
]


@pytest.mark.parametrize("method,path,headers,status", CASES)
def test_security_headers_and_no_cors(client, method, path, headers, status):
    r = client.request(method, path, headers=headers, follow_redirects=False)
    assert r.status_code == status
    check(r)


def test_headers_on_503(tmp_path):
    f = write_json(tmp_path / "p.json", [make_record()])
    with TestClient(create_app(provider_for(f))) as c:
        f.unlink()
        r = c.get(LABEL, headers=ORIGIN)
    assert r.status_code == 503
    check(r)


def test_headers_on_500():
    with TestClient(create_app(CountingProvider(get_error=RuntimeError("x"))), raise_server_exceptions=False) as c:
        r = c.get(LABEL, headers=ORIGIN)
    assert r.status_code == 500
    check(r)


def test_json_content_type_on_success_and_error(client):
    for path in (LABEL, HEALTH, "/nope", "/api/v1/labels/FIA01/9875513-00000"):
        assert client.get(path).headers["content-type"] == "application/json"
