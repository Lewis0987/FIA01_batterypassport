"""Error responses: 404 PRODUCT_NOT_FOUND / NOT_FOUND, 405 (Allow), 503, 500 - uniform JSON, no internal details."""

import json

import pytest
from fastapi.testclient import TestClient

from v3.app.main import create_app

from .conftest import CountingProvider, make_record, provider_for, write_json

LABEL = "/api/v1/labels/FIA01/9875513-04158"
HEALTH = "/api/v1/health"
ERR = {
    "PRODUCT_NOT_FOUND": (404, "Product not found"),
    "NOT_FOUND": (404, "Not found"),
    "METHOD_NOT_ALLOWED": (405, "Method not allowed"),
    "DATA_UNAVAILABLE": (503, "Product data is temporarily unavailable"),
    "INTERNAL_ERROR": (500, "Internal error"),
}


def assert_error(r, code):
    status, message = ERR[code]
    assert r.status_code == status
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"ok": False, "error": {"code": code, "message": message}}


# ---------- 404 NOT_FOUND (path) ----------

@pytest.mark.parametrize("path", [
    "/", "/api", "/api/v1", "/api/v1/", "/api/v1/labels", "/api/v1/labels/FIA01",
    "/api/v1/labels/FIA01/9875513-04158/extra", "/api/v2/labels/FIA01/9875513-04158", "/api/v1/label/FIA01/9875513-04158",
    "/FIA01/9875513-04158", "/v3/FIA01/9875513-04158", "/static/app.css", "/api/meta", "/api/preview",
    "/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect", "/api/v1/docs", "/api/v1/openapi.json",
])
def test_unknown_path_is_not_found(client, path):
    assert_error(client.get(path), "NOT_FOUND")


@pytest.mark.parametrize("path", [LABEL + "/", HEALTH + "/"])
def test_trailing_slash_is_404_not_redirect(client, path):
    r = client.get(path, follow_redirects=False)
    assert_error(r, "NOT_FOUND")
    assert "location" not in r.headers


def test_encoded_slash_in_identifier_is_404_without_details(client):
    # %2F is decoded before routing, so the path no longer matches the route: 404, fixed body, nothing echoed.
    r = client.get("/api/v1/labels/FIA01/9875513%2F04158")
    assert r.status_code == 404
    assert r.json()["ok"] is False and r.json()["error"]["code"] in ("NOT_FOUND", "PRODUCT_NOT_FOUND")
    assert "9875513" not in r.text


@pytest.mark.parametrize("path", ["/api/v1/labels/FIA01/..%2F..%2Fv2%2Fdata%2Fproducts.json",
                                  "/api/v1/labels/..%5C..%5Cv2/products.json"])
def test_traversal_like_paths_are_404(client, path):
    r = client.get(path)
    assert r.status_code == 404 and r.json()["ok"] is False
    assert "products" not in r.text and "\\" not in r.text


# ---------- 405 ----------

@pytest.mark.parametrize("path", [LABEL, HEALTH])
@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
def test_other_methods_are_405_with_allow(client, method, path):
    r = client.request(method, path)
    assert_error(r, "METHOD_NOT_ALLOWED")
    assert r.headers["allow"] == "GET"


@pytest.mark.parametrize("path", [LABEL, HEALTH])
def test_head_is_405_with_allow(client, path):
    r = client.head(path)
    assert r.status_code == 405
    assert r.headers["allow"] == "GET"
    assert r.content == b""  # HEAD has no body (JSON body not required)


def test_405_on_valid_route_with_invalid_identifier(client):
    r = client.post("/api/v1/labels/FIA_01/x")
    assert_error(r, "METHOD_NOT_ALLOWED")


def test_post_body_is_not_processed(client):
    r = client.post(LABEL, json={"product_sn": "X", "ul_number": "Y"})
    assert_error(r, "METHOD_NOT_ALLOWED")


# ---------- 404 PRODUCT_NOT_FOUND ----------

def test_product_not_found(client):
    assert_error(client.get("/api/v1/labels/FIA01/9875513-00000"), "PRODUCT_NOT_FOUND")


def test_request_validation_error_uses_uniform_format(data_file):
    # The two API routes take only str path values, so FastAPI validation cannot fail on them; a route added to a
    # test app instance proves that the handler replaces FastAPI's default 422 {"detail": ...} body.
    app = create_app(provider_for(data_file))

    @app.get("/api/v1/_test_int/{n}")
    def _t(n: int):
        return {"n": n}

    with TestClient(app) as c:
        r = c.get("/api/v1/_test_int/abc")
    assert_error(r, "PRODUCT_NOT_FOUND")
    assert "detail" not in r.text and "abc" not in r.text


# ---------- 503 ----------

BROKEN = {  # None = delete the file
    "missing_file": None,
    "empty_file": "",
    "invalid_json": "{not json",
    "top_level_object": '{"a": 1}',
    "duplicate_json_key": '[{"product_sn": "A", "product_sn": "B"}]',
    "nan": '[{"voltage": NaN}]',
    "invalid_record": '[{"product_sn": "X"}]',
    "mock_null": json.dumps([make_record(is_mock_data=None)]),
    "duplicate_product": json.dumps([make_record(), make_record()]),
    "not_utf8": "\udcff",
}


@pytest.mark.parametrize("kind", list(BROKEN))
def test_data_unavailable_503_without_details(tmp_path, kind, caplog):
    (tmp_path / "secret-dir-name").mkdir()
    good = write_json(tmp_path / "secret-dir-name" / "products.json", [make_record()])
    with TestClient(create_app(provider_for(good))) as c:
        content = BROKEN[kind]
        if content is None:
            good.unlink()
        elif kind == "not_utf8":
            good.write_bytes(b"[\xff\xfe]")
        else:
            good.write_text(content, encoding="utf-8")
        r = c.get(LABEL)
    assert_error(r, "DATA_UNAVAILABLE")
    for leak in ("secret-dir-name", "products.json", str(tmp_path), "record #", "Traceback", "\\"):
        assert leak not in r.text
    assert any("unavailable" in m for m in caplog.messages)  # the details go to the server log only


def test_503_retry_after_is_not_sent(tmp_path):
    f = write_json(tmp_path / "p.json", [make_record()])
    with TestClient(create_app(provider_for(f))) as c:
        f.unlink()
        r = c.get(LABEL)
    assert r.status_code == 503 and "retry-after" not in r.headers


# ---------- 500 ----------

class Boom(Exception):
    pass


@pytest.mark.parametrize("error", [
    Boom("SECRET D:\\lewis_ProJ\\FIA01\\v2\\data\\products.json"),
    KeyError("SECRET-key"),
    ValueError("SECRET value /etc/passwd"),
    RuntimeError("SECRET"),
])
def test_unexpected_error_is_500_without_details(error, caplog):
    provider = CountingProvider(get_error=error)
    with TestClient(create_app(provider), raise_server_exceptions=False) as c:
        r = c.get(LABEL)
    assert_error(r, "INTERNAL_ERROR")
    for leak in ("SECRET", "Traceback", "lewis_ProJ", "products.json", "passwd", type(error).__name__, "File \""):
        assert leak not in r.text
    assert provider.get_calls == 1
    assert any("unexpected error" in m for m in caplog.messages)


def test_unexpected_error_does_not_break_the_next_request(tmp_path):
    good = provider_for(write_json(tmp_path / "p.json", [make_record()]))

    class Flaky:
        n = 0

        def check(self):
            return good.check()

        def get(self, t, s):
            Flaky.n += 1
            if Flaky.n == 1:
                raise Boom("once")
            return good.get(t, s)

    with TestClient(create_app(Flaky()), raise_server_exceptions=False) as c:
        assert c.get(LABEL).status_code == 500
        assert c.get(LABEL).status_code == 200
        assert c.get(HEALTH).status_code == 200
