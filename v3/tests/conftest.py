"""Shared fixtures for the V3 API tests.

Every test serves data from a temporary file (pytest tmp_path). The real v2/data/products.json is only READ: once here to
copy it into a temporary file and to list its records for parametrization, and by the isolation test that checks its
sha256 is unchanged.
"""

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from v2.app.models import Label
from v2.app.repository import JsonLabelRepository
from v3.app.main import create_app
from v3.app.provider import JsonLabelProvider

ROOT = Path(__file__).resolve().parent.parent.parent
REAL_DATA_FILE = ROOT / "v2" / "data" / "products.json"
REAL_DATA_SHA256 = hashlib.sha256(REAL_DATA_FILE.read_bytes()).hexdigest()
REAL_RECORDS = json.loads(REAL_DATA_FILE.read_text(encoding="utf-8-sig"))

PUBLIC_FIELDS_EXPECTED = (
    "product_type", "product_sn", "label_date", "voltage", "voltage_unit", "ul_status",
    "model", "part_number", "label_version", "last_updated",
    "manufacturing_place", "manufacturing_date", "manufacturer",
    "rated_capacity", "rated_capacity_unit", "mass", "mass_unit", "chemistry",
    "other_certifications", "safety_precautions", "extinguishing_agent", "hazardous_substances",
    "disposal_recycling", "collection_symbols", "documents", "is_mock_data",
)
EXCLUDED_FIELDS_EXPECTED = ("ul_number", "ul_info")
SECURITY_HEADERS_EXPECTED = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "x-robots-tag": "noindex, nofollow",
    "referrer-policy": "no-referrer",
}

MINIMAL_RECORD = {
    "product_sn": "9875513-04158",
    "product_type": "FIA01",
    "label_date": "2026-11-30",
    "voltage": "3.6",
    "voltage_unit": "V",
    "ul_status": "not_provided",
    "ul_number": None,
    "ul_info": None,
}

FULL_RECORD = {
    **MINIMAL_RECORD,
    "product_sn": "T-FULL-0001",
    "product_type": "TEST01",
    "voltage": "3.60",
    "model": "M-1",
    "part_number": "P/N_1.2-3",
    "label_version": "0",
    "last_updated": "2026-11-30T10:00:00+08:00",
    "manufacturing_place": "Taiwan",
    "manufacturing_date": "2026-01-02",
    "manufacturer": "Test Maker",
    "rated_capacity": "2600.0",
    "rated_capacity_unit": "mAh",
    "mass": "45.50",
    "mass_unit": "g",
    "chemistry": "Li-ion",
    "other_certifications": ["CE", "UKCA"],
    "safety_precautions": [],
    "extinguishing_agent": "Water",
    "hazardous_substances": ["Lithium"],
    "disposal_recycling": "Line 1\nLine 2",
    "collection_symbols": [],
    "documents": ["User Manual"],
    "is_mock_data": True,
}


def make_record(base=MINIMAL_RECORD, **overrides) -> dict:
    record = copy.deepcopy(base)
    record.update(overrides)
    return record


def write_json(path: Path, data) -> Path:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def provider_for(path: Path) -> JsonLabelProvider:
    return JsonLabelProvider(JsonLabelRepository(path))


def fixture_records() -> list[dict]:
    return [
        make_record(),
        make_record(product_sn="9875513-04159", voltage="3.60", is_mock_data=False),
        make_record(product_type="TEST02", label_date="2027-01-15", voltage="99.125", is_mock_data=True),
        make_record(FULL_RECORD),
    ]


class CountingProvider:
    """Wraps a provider and counts calls (to prove what is and is not read)."""

    def __init__(self, inner=None, labels=None, get_error=None):
        self.inner = inner
        self.labels = labels or {}
        self.get_error = get_error
        self.get_calls = 0
        self.check_calls = 0

    def get(self, product_type, product_sn):
        self.get_calls += 1
        if self.get_error is not None:
            raise self.get_error
        if self.inner is not None:
            return self.inner.get(product_type, product_sn)
        return self.labels.get((product_type, product_sn))

    def check(self):
        self.check_calls += 1
        return self.inner.check() if self.inner is not None else len(self.labels)


def label_of(record: dict) -> Label:
    return Label.model_validate(record)


@pytest.fixture
def data_file(tmp_path: Path) -> Path:
    return write_json(tmp_path / "products.json", fixture_records())


@pytest.fixture
def client(data_file: Path):
    with TestClient(create_app(provider_for(data_file))) as c:
        yield c


@pytest.fixture
def real_copy(tmp_path: Path) -> Path:
    """A temporary copy of the real products.json (the real file is never served or changed)."""
    dst = tmp_path / "real_copy" / "products.json"
    dst.parent.mkdir()
    shutil.copyfile(REAL_DATA_FILE, dst)
    return dst


@pytest.fixture
def real_client(real_copy: Path):
    with TestClient(create_app(provider_for(real_copy))) as c:
        yield c
