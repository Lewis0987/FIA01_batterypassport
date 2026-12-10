"""Shared fixtures for the V3 Frontend (CSR site) tests.

Product data is served from temporary copies (pytest tmp_path). The real v2/data/products.json is only read: to copy it,
to list its records and to check that its sha256 does not change.
"""

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from v2.app.repository import JsonLabelRepository
from v3.app.provider import JsonLabelProvider
from v3.web.site import create_site

ROOT = Path(__file__).resolve().parent.parent.parent.parent
WEB = ROOT / "v3" / "web"
ASSETS = WEB / "assets"
PAGE = WEB / "page.html"
CORE_JS = ASSETS / "v3-core.js"
PAGE_JS = ASSETS / "v3-page.js"
CSS = ASSETS / "v3-label.css"
V2_CSS = ROOT / "v2" / "app" / "static" / "css" / "label.css"
REAL_DATA_FILE = ROOT / "v2" / "data" / "products.json"
REAL_DATA_SHA256 = hashlib.sha256(REAL_DATA_FILE.read_bytes()).hexdigest()
REAL_RECORDS = json.loads(REAL_DATA_FILE.read_text(encoding="utf-8-sig"))
REAL_IDS = [f"{r['product_type']}/{r['product_sn']}" for r in REAL_RECORDS]

ASSET_TYPES = {
    "v3-label.css": "text/css; charset=utf-8",
    "v3-core.js": "text/javascript; charset=utf-8",
    "v3-page.js": "text/javascript; charset=utf-8",
    "etica-logo-combined.svg": "image/svg+xml",   # L2-A3 official logos
    "etica-logo.svg": "image/svg+xml",
}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
SECURITY_HEADERS = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "x-robots-tag": "noindex, nofollow",
    "referrer-policy": "no-referrer",
}


def js_block(name: str):
    """A JSON block of v3-core.js between /* NAME-JSON-BEGIN */ and /* NAME-JSON-END */."""
    text = CORE_JS.read_text(encoding="utf-8")
    m = re.search(rf"/\* {name}-JSON-BEGIN \*/(.*?)/\* {name}-JSON-END \*/", text, re.S)
    assert m, name
    return json.loads(m.group(1))


def provider_for(path: Path) -> JsonLabelProvider:
    return JsonLabelProvider(JsonLabelRepository(path))


class CountingProvider:
    def __init__(self, inner):
        self.inner = inner
        self.get_calls = 0
        self.check_calls = 0

    def get(self, product_type, product_sn):
        self.get_calls += 1
        return self.inner.get(product_type, product_sn)

    def check(self):
        self.check_calls += 1
        return self.inner.check()


@pytest.fixture
def real_copy(tmp_path: Path) -> Path:
    dst = tmp_path / "real_copy" / "products.json"
    dst.parent.mkdir()
    shutil.copyfile(REAL_DATA_FILE, dst)
    return dst


@pytest.fixture
def site_client(real_copy: Path):
    with TestClient(create_site(provider_for(real_copy))) as c:
        yield c
