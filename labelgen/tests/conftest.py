"""Shared fixtures for the label generator tests (C0).

The real v2/data/products.json is only read. Every test that needs other data writes its own
JSON fixture under tmp_path. Nothing here writes to v1/, v2/, tools/, output/ or reports/.
"""

import json
from pathlib import Path

import pytest

from labelgen.app.config import DEFAULT_FONT_PATH
from labelgen.app.data import load_snapshot
from labelgen.app.fonts import LabelFont

ROOT = Path(__file__).resolve().parents[2]
V2_DATA = ROOT / "v2" / "data" / "products.json"
BASE = "http://localhost:8001"
KEYS = [("FIA01", f"9875513-0{n}") for n in (4158, 4159, 4160, 4161, 4162)]


def legacy_record(sn="9875513-04158", **extra):
    rec = {"product_sn": sn, "product_type": "FIA01", "label_date": "2026-11-30", "voltage": "3.6",
           "voltage_unit": "V", "ul_status": "not_provided", "ul_number": None, "ul_info": None}
    rec.update(extra)
    return rec


@pytest.fixture(scope="session")
def font():
    if not DEFAULT_FONT_PATH.is_file():
        pytest.fail(f"required system font missing: {DEFAULT_FONT_PATH} (no fallback by design)")
    return LabelFont(DEFAULT_FONT_PATH)


@pytest.fixture(scope="session")
def snapshot():
    return load_snapshot(V2_DATA)


@pytest.fixture
def make_snapshot(tmp_path):
    def _make(records, name="fixture.json"):
        p = tmp_path / name
        p.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        return load_snapshot(p)
    return _make
