import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from v2.app.main import create_app

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEMO_DATA_FILE = PROJECT_ROOT / "data" / "products.json"

VALID_RECORD = {
    "product_sn": "9875513-04158",
    "product_type": "FIA01",
    "label_date": "2026-11-30",
    "voltage": "3.6",
    "voltage_unit": "V",
    "ul_status": "not_provided",
    "ul_number": None,
    "ul_info": None,
}


def make_record(**overrides) -> dict:
    record = copy.deepcopy(VALID_RECORD)
    record.update(overrides)
    return record


def fixture_records() -> list[dict]:
    """Temporary test data. Includes the same S/N under a second type."""
    return [
        make_record(),
        make_record(product_sn="9875513-04159", label_date="2026-12-01", voltage="3.60"),
        make_record(product_type="TEST02", label_date="2027-01-15", voltage="99.125"),
    ]


def write_json(path: Path, data) -> Path:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


@pytest.fixture
def data_file(tmp_path: Path) -> Path:
    return write_json(tmp_path / "products.json", fixture_records())


@pytest.fixture
def client(data_file: Path):
    with TestClient(create_app(data_file=data_file)) as c:
        yield c


@pytest.fixture
def demo_client():
    """Client on the real demo data file (read only, never modified)."""
    with TestClient(create_app(data_file=DEMO_DATA_FILE)) as c:
        yield c
