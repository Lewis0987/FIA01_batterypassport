"""V3 isolation: no change to V1 / V2 / Label Generator / tools / product data; no import of V1 or the Label Generator;
the V2 app and the Label Generator app are unaffected; tests serve temporary data only."""

import hashlib
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from v3.app.main import create_app

from .conftest import REAL_DATA_FILE, REAL_DATA_SHA256, REAL_RECORDS, ROOT, provider_for

V3_APP = ROOT / "v3" / "app"
PROTECTED_TREES = ("v1", "v2", "labelgen", "tools", "output")


def _tree_hashes():
    out = {}
    for top in PROTECTED_TREES:
        base = ROOT / top
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                out[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def test_real_products_json_unchanged_by_the_v3_tests():
    # REAL_DATA_SHA256 was taken when conftest was imported (before any V3 test ran).
    assert hashlib.sha256(REAL_DATA_FILE.read_bytes()).hexdigest() == REAL_DATA_SHA256


def test_serving_all_real_records_writes_nothing(real_copy):
    before = _tree_hashes()
    assert "v2/data/products.json" in before
    with TestClient(create_app(provider_for(real_copy))) as c:
        for rec in REAL_RECORDS:
            assert c.get(f"/api/v1/labels/{rec['product_type']}/{rec['product_sn']}").status_code == 200
        c.get("/api/v1/health")
        c.get("/api/v1/labels/FIA01/none")
        c.post("/api/v1/labels/FIA01/9875513-04158")
    assert _tree_hashes() == before
    assert real_copy.read_bytes() == REAL_DATA_FILE.read_bytes()


def test_v3_imports_no_v1_labelgen_tools_or_v2_web_app():
    code = ("import sys, v3.app.main;"
            "mods = sorted(m for m in sys.modules if m.split('.')[0] in ('v1', 'labelgen', 'tools')"
            " or m in ('v2.app.main', 'v2.app.presentation', 'v2.app.i18n', 'jinja2'));"
            "print(mods)")
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "[]"


def test_v3_source_has_no_data_copy_or_forbidden_dependency():
    files = sorted(V3_APP.rglob("*"))
    assert sorted(p.name for p in files if p.is_file() and "__pycache__" not in p.parts) == [
        "__init__.py", "errors.py", "main.py", "provider.py", "schema.py"]
    text = "\n".join(p.read_text(encoding="utf-8") for p in files if p.suffix == ".py")
    for word in ("labelgen", "import v1", "from v1", "CORSMiddleware", "products.json\"",
                 "open(", "write_text", "write_bytes", "os.environ[", "setenv", "putenv", "sqlite", "requests."):
        assert word not in text, word
    assert not list((ROOT / "v3").rglob("*.json"))


def test_v3_does_not_change_v2_settings_or_environment():
    code = ("import os, v2.app.config as c;"
            "b = (c.DATA_FILE_ENV, str(c.DEFAULT_DATA_FILE), str(c.data_file()), dict(os.environ));"
            "import v3.app.main;"
            "a = (c.DATA_FILE_ENV, str(c.DEFAULT_DATA_FILE), str(c.data_file()), dict(os.environ));"
            "print(a == b)")
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "True"


def test_v2_app_unaffected_by_v3(real_copy):
    import v3.app.main  # noqa: F401  (V3 loaded in the same process)
    from v2.app.main import create_app as create_v2_app

    with TestClient(create_v2_app(data_file=real_copy)) as c:
        r = c.get("/FIA01/9875513-04158")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
        # V2 has no JSON API: /api/v1/... is just an unknown two-segment page there
        assert c.get("/api/v1/health").status_code == 404
        assert c.get("/api/v1/labels/FIA01/9875513-04158").status_code == 404


def test_labelgen_app_unaffected_by_v3(real_copy):
    import v3.app.main  # noqa: F401  (V3 loaded in the same process)
    from labelgen.app.config import DEFAULT_FONT_PATH, LabelGenConfig
    from labelgen.web.app import HOST, PORT, create_app as create_labelgen_app

    assert (HOST, PORT) == ("127.0.0.1", 8002)
    app = create_labelgen_app(LabelGenConfig(data_file=real_copy, font_path=DEFAULT_FONT_PATH, font_index=0,
                                             base_url="http://localhost:8001"))
    paths = {getattr(r, "path", None) for r in app.routes}
    assert "/api/meta" in paths
    assert not any(p and p.startswith("/api/v1") for p in paths)
    # the Label Generator keeps its own host check: a V3-style host is refused
    with TestClient(app, base_url="http://127.0.0.1:8003") as c:
        assert c.get("/api/meta").status_code != 200


def test_v3_app_has_no_v2_or_labelgen_routes():
    app = create_app(provider_for(REAL_DATA_FILE))  # not started: no request, no read
    paths = {getattr(r, "path", None) for r in app.routes}
    assert paths == {"/api/v1/health", "/api/v1/labels/{product_type}/{product_sn}"}
