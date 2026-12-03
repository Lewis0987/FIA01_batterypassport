"""GET /api/v1/health: liveness only, no product data read, no internal information."""

import pytest
from fastapi.testclient import TestClient

from v3.app.main import create_app

from .conftest import CountingProvider, make_record, provider_for, write_json

HEALTH = "/api/v1/health"
BODY = {"ok": True, "api_version": "v1", "status": "alive"}


def test_health_body(client):
    r = client.get(HEALTH)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/json"
    assert r.json() == BODY


def test_health_does_not_read_product_data(tmp_path):
    counting = CountingProvider(provider_for(write_json(tmp_path / "p.json", [make_record()])))
    with TestClient(create_app(counting)) as c:
        assert counting.check_calls == 1  # startup validation only
        for _ in range(5):
            assert c.get(HEALTH).json() == BODY
    assert counting.get_calls == 0 and counting.check_calls == 1


@pytest.mark.parametrize("damage", ["delete", "invalid_json", "invalid_record"])
def test_health_alive_while_data_is_unavailable(tmp_path, damage):
    f = write_json(tmp_path / "p.json", [make_record()])
    with TestClient(create_app(provider_for(f))) as c:
        if damage == "delete":
            f.unlink()
        elif damage == "invalid_json":
            f.write_text("[", encoding="utf-8")
        else:
            f.write_text('[{"product_sn": "X"}]', encoding="utf-8")
        assert c.get("/api/v1/labels/FIA01/9875513-04158").status_code == 503
        r = c.get(HEALTH)
        assert r.status_code == 200 and r.json() == BODY


def test_health_exposes_no_internal_information(client, data_file):
    r = client.get(HEALTH)
    text = r.text
    for leak in (str(data_file), "products.json", "FIA01", "9875513", "fastapi", "starlette", "python", "uvicorn",
                 "8003", "127.0.0.1", "FIA01_V2_DATA_FILE", "version\":\"0", "record"):
        assert leak.lower() not in text.lower(), leak
    assert set(r.json()) == {"ok", "api_version", "status"}
    assert "server" not in r.headers and "x-powered-by" not in r.headers


def test_health_ignores_query(client):
    assert client.get(HEALTH + "?verbose=1&debug=true").json() == BODY
