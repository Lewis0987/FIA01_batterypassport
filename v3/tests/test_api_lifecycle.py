"""Lifespan (startup / shutdown) through TestClient, runtime failure and recovery, default provider."""

import logging
import os

import pytest
from fastapi.testclient import TestClient

from v2.app import config as v2_config
from v3.app.main import create_app
from v3.app.provider import JsonLabelProvider, default_provider

from .conftest import CountingProvider, fixture_records, make_record, provider_for, write_json

LABEL = "/api/v1/labels/FIA01/9875513-04158"
HEALTH = "/api/v1/health"


@pytest.mark.parametrize("content", [None, "", "[", '{"a": 1}', '[{"product_sn": "X"}]'],
                         ids=["missing", "empty", "invalid_json", "not_array", "invalid_record"])
def test_startup_refused_on_unusable_data(tmp_path, content, caplog):
    f = tmp_path / "p.json"
    if content is not None:
        f.write_text(content, encoding="utf-8")
    app = create_app(provider_for(f))
    with pytest.raises(RuntimeError, match="FIA01 V3 startup aborted: label data is unusable") as ei:
        with TestClient(app):
            pass
    assert str(tmp_path) not in str(ei.value)
    assert any("startup aborted" in m for m in caplog.messages)


def test_startup_and_shutdown_logged(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="fia01.v3")
    f = write_json(tmp_path / "p.json", fixture_records())
    counting = CountingProvider(provider_for(f))
    with TestClient(create_app(counting)) as c:
        assert "FIA01 V3 API started: 4 label record(s) valid" in caplog.messages
        assert "FIA01 V3 API stopped" not in caplog.messages
        assert c.get(LABEL).status_code == 200
    assert "FIA01 V3 API stopped" in caplog.messages
    assert counting.check_calls == 1


def test_app_can_start_again_after_stop(tmp_path):
    app = create_app(provider_for(write_json(tmp_path / "p.json", [make_record()])))
    for _ in range(2):
        with TestClient(app) as c:
            assert c.get(LABEL).status_code == 200


def test_runtime_failure_then_recovery(tmp_path):
    f = write_json(tmp_path / "p.json", [make_record()])
    original = f.read_bytes()
    with TestClient(create_app(provider_for(f))) as c:
        assert c.get(LABEL).status_code == 200
        f.write_text("[", encoding="utf-8")                       # broken after startup
        assert c.get(LABEL).status_code == 503
        assert c.get(HEALTH).status_code == 200                  # still alive
        f.unlink()
        assert c.get(LABEL).status_code == 503
        assert c.get(HEALTH).status_code == 200
        f.write_bytes(original)                                  # repaired
        r = c.get(LABEL)
        assert r.status_code == 200 and r.json()["data"]["product_sn"] == "9875513-04158"


def test_data_change_is_seen_on_next_request(tmp_path):
    # Re-read on every request (no cache): an updated record is returned without restart.
    f = write_json(tmp_path / "p.json", [make_record()])
    with TestClient(create_app(provider_for(f))) as c:
        assert c.get(LABEL).json()["data"]["voltage"] == "3.6"
        write_json(f, [make_record(voltage="3.65")])
        assert c.get(LABEL).json()["data"]["voltage"] == "3.65"
        write_json(f, [make_record(product_sn="OTHER")])
        assert c.get(LABEL).status_code == 404


def test_default_provider_uses_fia01_v2_data_file(tmp_path, monkeypatch):
    f = write_json(tmp_path / "env.json", [make_record(voltage="7.77")])
    monkeypatch.setenv("FIA01_V2_DATA_FILE", str(f))
    env_before = dict(os.environ)
    p = default_provider()
    assert isinstance(p, JsonLabelProvider)
    with TestClient(create_app()) as c:
        assert c.get(LABEL).json()["data"]["voltage"] == "7.77"
    assert dict(os.environ) == env_before                         # V3 does not change the environment
    assert v2_config.DATA_FILE_ENV == "FIA01_V2_DATA_FILE"         # nor the V2 settings
    assert v2_config.DEFAULT_DATA_FILE == v2_config.PROJECT_ROOT / "data" / "products.json"


def test_default_provider_startup_refused_on_bad_env_file(tmp_path, monkeypatch):
    monkeypatch.setenv("FIA01_V2_DATA_FILE", str(tmp_path / "does-not-exist.json"))
    with pytest.raises(RuntimeError):
        with TestClient(create_app()):
            pass


def test_module_level_app_has_only_the_two_api_routes():
    from v3.app import main

    paths = sorted((r.path, tuple(sorted(r.methods))) for r in main.app.routes if hasattr(r, "methods"))
    assert paths == [("/api/v1/health", ("GET",)), ("/api/v1/labels/{product_type}/{product_sn}", ("GET",))]
    assert main.app.docs_url is None and main.app.redoc_url is None and main.app.openapi_url is None
    assert main.app.router.redirect_slashes is False
