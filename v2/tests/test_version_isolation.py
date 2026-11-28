"""R2 version-isolation checks between v1 and v2 (TestClient only, temp fixtures only).

This is the only v2 test module that imports v1, on purpose and read-only:
it proves the two versions do not share data, configuration, templates or state.
It never writes v1/data/products.json or v2/data/products.json.
"""

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.routing import Mount

import v1.app.config as v1_config
import v1.app.main as v1_main
import v1.app.models as v1_models
import v1.app.repository as v1_repository
import v2.app.config as v2_config
import v2.app.main as v2_main
import v2.app.models as v2_models
import v2.app.repository as v2_repository

ROOT = Path(__file__).resolve().parents[2]
URL = "/FIA01/9875513-04158"
ENV_VARS = ("FIA01_DATA_FILE", "FIA01_V2_DATA_FILE")


def record(voltage):
    return {
        "product_sn": "9875513-04158", "product_type": "FIA01", "label_date": "2026-11-30",
        "voltage": voltage, "voltage_unit": "V", "ul_status": "not_provided",
        "ul_number": None, "ul_info": None,
    }


def write(path, voltage):
    path.write_text(json.dumps([record(voltage)]), encoding="utf-8")


def voltage(html):
    m = re.search(r'data-field="voltage">([^<]*)<', html)
    return m.group(1) if m else None


@pytest.fixture
def clean_env(monkeypatch):
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


@pytest.fixture
def fixtures(tmp_path):
    f1, f2 = tmp_path / "v1_fixture.json", tmp_path / "v2_fixture.json"
    write(f1, "1.1")
    write(f2, "2.2")
    return f1, f2


# 1. distinct modules, classes and app instances
def test_modules_and_apps_are_distinct():
    assert v1_main is not v2_main and v1_main.__name__ == "v1.app.main" and v2_main.__name__ == "v2.app.main"
    assert v1_main.app is not v2_main.app
    assert v1_models.Label is not v2_models.Label
    assert v1_repository.JsonLabelRepository is not v2_repository.JsonLabelRepository
    assert v1_main.create_app().__class__ is v2_main.create_app().__class__  # both FastAPI
    assert v1_main.create_app() is not v2_main.create_app()


def test_v2_app_package_files_live_under_v2():
    for mod in (v2_main, v2_config, v2_models, v2_repository):
        assert Path(mod.__file__).resolve().is_relative_to(ROOT / "v2" / "app")
    for mod in (v1_main, v1_config, v1_models, v1_repository):
        assert Path(mod.__file__).resolve().is_relative_to(ROOT / "v1" / "app")


# 2. separate template / static / data paths, env var names and loggers
def test_config_paths_are_separate():
    assert v1_config.TEMPLATES_DIR == ROOT / "v1" / "app" / "templates"
    assert v2_config.TEMPLATES_DIR == ROOT / "v2" / "app" / "templates"
    assert v1_config.STATIC_DIR == ROOT / "v1" / "app" / "static"
    assert v2_config.STATIC_DIR == ROOT / "v2" / "app" / "static"
    assert v1_config.DATA_FILE_ENV == "FIA01_DATA_FILE"
    assert v2_config.DATA_FILE_ENV == "FIA01_V2_DATA_FILE"
    assert v1_main.logger.name == "fia01" and v2_main.logger.name == "fia01.v2"


def test_static_mounts_point_to_own_directory():
    def static_dir(app):
        mount = next(r for r in app.routes if isinstance(r, Mount) and r.path == "/static")
        return Path(mount.app.directory)

    assert static_dir(v1_main.create_app()) == ROOT / "v1" / "app" / "static"
    assert static_dir(v2_main.create_app()) == ROOT / "v2" / "app" / "static"


def test_v2_templates_come_from_v2_config(clean_env, tmp_path):
    alt = tmp_path / "templates"
    shutil.copytree(v2_config.TEMPLATES_DIR, alt)
    label = alt / "label.html"
    label.write_text(label.read_text(encoding="utf-8").replace("{% block content %}",
                     "{% block content %}<p>V2-TEMPLATE-MARKER</p>", 1), encoding="utf-8")
    clean_env.setattr(v2_config, "TEMPLATES_DIR", alt)
    with TestClient(v2_main.create_app()) as c2, TestClient(v1_main.create_app()) as c1:
        assert "V2-TEMPLATE-MARKER" in c2.get(URL).text
        assert "V2-TEMPLATE-MARKER" not in c1.get(URL).text


# 3/4. default data files
def test_default_data_files(clean_env):
    assert v1_config.data_file() == ROOT / "v1" / "data" / "products.json"
    assert v2_config.data_file() == ROOT / "v2" / "data" / "products.json"


# 5/6. each env var affects only its own version
def test_v1_env_does_not_affect_v2(clean_env, fixtures):
    clean_env.setenv("FIA01_DATA_FILE", str(fixtures[0]))
    assert v1_config.data_file() == fixtures[0]
    assert v2_config.data_file() == ROOT / "v2" / "data" / "products.json"


def test_v2_env_does_not_affect_v1(clean_env, fixtures):
    clean_env.setenv("FIA01_V2_DATA_FILE", str(fixtures[1]))
    assert v2_config.data_file() == fixtures[1]
    assert v1_config.data_file() == ROOT / "v1" / "data" / "products.json"


# 7/10. two fixtures, both apps in one process, alternating queries
def test_each_version_reads_own_fixture_in_same_process(clean_env, fixtures):
    clean_env.setenv("FIA01_DATA_FILE", str(fixtures[0]))
    clean_env.setenv("FIA01_V2_DATA_FILE", str(fixtures[1]))
    with TestClient(v1_main.create_app()) as c1, TestClient(v2_main.create_app()) as c2:
        for _ in range(3):
            assert voltage(c1.get(URL).text) == "1.1 V"
            assert voltage(c2.get(URL).text) == "2.2 V"


# 8. v1 data update / failure does not affect v2
def test_v1_update_and_failure_do_not_affect_v2(clean_env, fixtures):
    clean_env.setenv("FIA01_DATA_FILE", str(fixtures[0]))
    clean_env.setenv("FIA01_V2_DATA_FILE", str(fixtures[1]))
    with TestClient(v1_main.create_app()) as c1, TestClient(v2_main.create_app()) as c2:
        write(fixtures[0], "1.5")
        assert voltage(c1.get(URL).text) == "1.5 V"
        assert voltage(c2.get(URL).text) == "2.2 V"
        fixtures[0].write_text('[{"broken": ', encoding="utf-8")
        assert c1.get(URL).status_code == 503
        r2 = c2.get(URL)
        assert r2.status_code == 200 and voltage(r2.text) == "2.2 V"
        write(fixtures[0], "1.1")
        assert c1.get(URL).status_code == 200


# 9. v2 data update / failure does not affect v1
def test_v2_update_and_failure_do_not_affect_v1(clean_env, fixtures):
    clean_env.setenv("FIA01_DATA_FILE", str(fixtures[0]))
    clean_env.setenv("FIA01_V2_DATA_FILE", str(fixtures[1]))
    with TestClient(v1_main.create_app()) as c1, TestClient(v2_main.create_app()) as c2:
        write(fixtures[1], "2.5")
        assert voltage(c2.get(URL).text) == "2.5 V"
        assert voltage(c1.get(URL).text) == "1.1 V"
        fixtures[1].write_text('[{"broken": ', encoding="utf-8")
        assert c2.get(URL).status_code == 503
        r1 = c1.get(URL)
        assert r1.status_code == 200 and voltage(r1.text) == "1.1 V"
        write(fixtures[1], "2.2")
        assert c2.get(URL).status_code == 200


def test_v2a_ui_does_not_change_v1_page(clean_env, fixtures):
    # V2-A changed only the v2 presentation layer; the v1 page keeps its V1 UI.
    clean_env.setenv("FIA01_DATA_FILE", str(fixtures[0]))
    clean_env.setenv("FIA01_V2_DATA_FILE", str(fixtures[1]))
    with TestClient(v1_main.create_app()) as c1, TestClient(v2_main.create_app()) as c2:
        h1, h2 = c1.get(URL).text, c2.get(URL).text
    assert "V1 Demo" in h1 and "V2 Demo" not in h1
    assert "UL Information not yet available" in h1
    assert "data-card=" not in h1 and "lang-menu" not in h1 and "<svg" not in h1
    assert "V2 Demo" in h2 and "V1 Demo" not in h2 and len(re.findall(r'data-card="', h2)) == 8
    assert v1_config.TEMPLATES_DIR != v2_config.TEMPLATES_DIR
    assert not (v1_config.TEMPLATES_DIR / "_icons.html").exists()
    assert not (ROOT / "v1" / "app" / "presentation.py").exists()


def test_official_demo_files_untouched_by_isolation_tests():
    # V1 baseline (unchanged since R0): the accepted v1 demo data.
    v1_baseline = "a18b5f53fdd0ab40518230c0be32d609af47372f1eaab920b9b5db16cb64678f"
    # V2-B baseline: v2 demo data is the V2-B Mock Data file (fixed value, recorded at V2-B development).
    v2_baseline = "c3dcf2a49bc7d0c23faeebf6be22a32486a1b2679d97476561ab56335fc568b3"
    for version, baseline in (("v1", v1_baseline), ("v2", v2_baseline)):
        data = (ROOT / version / "data" / "products.json").read_bytes()
        assert hashlib.sha256(data).hexdigest() == baseline, version


def test_v2_mock_data_failure_does_not_affect_v1(clean_env, tmp_path):
    # V2-B: a broken V2 Mock Data file gives 503 on v2 only; v1 keeps serving its own data.
    v2_file = tmp_path / "v2_mock.json"
    good = json.loads((ROOT / "v2" / "data" / "products.json").read_text(encoding="utf-8"))
    v2_file.write_text(json.dumps(good), encoding="utf-8")
    clean_env.setenv("FIA01_V2_DATA_FILE", str(v2_file))
    with TestClient(v1_main.create_app()) as c1, TestClient(v2_main.create_app()) as c2:
        assert c2.get(URL).status_code == 200 and 'data-mock="true"' in c2.get(URL).text
        broken = [dict(good[0], manufacturer="   ")] + good[1:]  # blank text is rejected
        v2_file.write_text(json.dumps(broken), encoding="utf-8")
        assert c2.get(URL).status_code == 503
        r1 = c1.get(URL)
        assert r1.status_code == 200 and voltage(r1.text) == "3.6 V" and "Mock Data" not in r1.text
        v2_file.write_text(json.dumps(good), encoding="utf-8")
        assert c2.get(URL).status_code == 200
