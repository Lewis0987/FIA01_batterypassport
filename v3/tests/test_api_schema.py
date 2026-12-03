"""Response schema: field set and JSON types, data semantics, is_mock_data tri-state, model extension."""

import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from v2.app.models import Label
from v2.app.repository import DataUnavailableError, JsonLabelRepository
from v3.app.main import create_app
from v3.app.schema import EXCLUDED_FIELDS, PUBLIC_FIELDS, PublicLabel, to_public

from .conftest import (
    EXCLUDED_FIELDS_EXPECTED,
    FULL_RECORD,
    MINIMAL_RECORD,
    PUBLIC_FIELDS_EXPECTED,
    CountingProvider,
    label_of,
    make_record,
    provider_for,
    write_json,
)

URL = "/api/v1/labels/{}/{}"

STR = (str,)
STR_OR_NULL = (str, type(None))
LIST_OR_NULL = (list, type(None))
JSON_TYPES = {
    "product_type": STR, "product_sn": STR, "label_date": STR, "voltage": STR, "voltage_unit": STR, "ul_status": STR,
    "model": STR_OR_NULL, "part_number": STR_OR_NULL, "label_version": STR_OR_NULL, "last_updated": STR_OR_NULL,
    "manufacturing_place": STR_OR_NULL, "manufacturing_date": STR_OR_NULL, "manufacturer": STR_OR_NULL,
    "rated_capacity": STR_OR_NULL, "rated_capacity_unit": STR_OR_NULL, "mass": STR_OR_NULL, "mass_unit": STR_OR_NULL,
    "chemistry": STR_OR_NULL, "other_certifications": LIST_OR_NULL, "safety_precautions": LIST_OR_NULL,
    "extinguishing_agent": STR_OR_NULL, "hazardous_substances": LIST_OR_NULL, "disposal_recycling": STR_OR_NULL,
    "collection_symbols": LIST_OR_NULL, "documents": LIST_OR_NULL, "is_mock_data": (bool, type(None)),
}
NON_NULLABLE = {"product_type", "product_sn", "label_date", "voltage", "voltage_unit", "ul_status"}


def serve(tmp_path, records):
    f = write_json(tmp_path / "p.json", records)
    return TestClient(create_app(provider_for(f)))


def get_data(c, record):
    r = c.get(URL.format(record["product_type"], record["product_sn"]))
    assert r.status_code == 200, r.text
    return r.json()["data"]


# ---------- field set ----------

def test_schema_declares_exactly_the_approved_26_fields():
    assert PUBLIC_FIELDS == PUBLIC_FIELDS_EXPECTED
    assert EXCLUDED_FIELDS == EXCLUDED_FIELDS_EXPECTED
    assert set(JSON_TYPES) == set(PUBLIC_FIELDS_EXPECTED)


def test_schema_rejects_unknown_fields():
    data = to_public(label_of(FULL_RECORD)).model_dump()
    with pytest.raises(ValidationError):
        PublicLabel(**data, ul_number="X")
    with pytest.raises(ValidationError):
        PublicLabel(**data, internal_note="X")


@pytest.mark.parametrize("record", [MINIMAL_RECORD, FULL_RECORD], ids=["minimal", "full"])
def test_json_types_per_field(tmp_path, record):
    with serve(tmp_path, [record]) as c:
        data = get_data(c, record)
    assert set(data) == set(PUBLIC_FIELDS_EXPECTED)  # order is not part of the contract
    for name, types in JSON_TYPES.items():
        assert isinstance(data[name], types), name
        if name in NON_NULLABLE:
            assert data[name] is not None, name
        if isinstance(data[name], list):
            assert all(isinstance(x, str) for x in data[name]), name


def test_full_record_every_field_value(tmp_path):
    with serve(tmp_path, [FULL_RECORD]) as c:
        data = get_data(c, FULL_RECORD)
    assert data == {f: FULL_RECORD[f] for f in PUBLIC_FIELDS_EXPECTED}


def test_minimal_record_optional_fields_are_null(tmp_path):
    rec = make_record(is_mock_data=False)
    with serve(tmp_path, [rec]) as c:
        data = get_data(c, rec)
    for f in PUBLIC_FIELDS_EXPECTED:
        if f not in NON_NULLABLE and f != "is_mock_data":
            assert data[f] is None, f
    assert data["is_mock_data"] is False


@pytest.mark.parametrize("field", ["ul_number", "ul_info"])
def test_excluded_fields_never_returned(tmp_path, field):
    # In the source they must be null (V2 rule); they are not returned even as null.
    with serve(tmp_path, [FULL_RECORD]) as c:
        r = c.get(URL.format(FULL_RECORD["product_type"], FULL_RECORD["product_sn"]))
    assert field not in r.json()["data"] and field not in r.text


@pytest.mark.parametrize("field", ["ul_number", "ul_info"])
def test_excluded_fields_with_a_value_are_still_rejected_by_v2(tmp_path, field):
    # Not loosened: a UL value with ul_status not_provided makes the data unusable (startup refused).
    f = write_json(tmp_path / "p.json", [make_record(**{field: "UL-123"})])
    with pytest.raises(RuntimeError):
        with TestClient(create_app(provider_for(f))):
            pass


# ---------- data semantics ----------

@pytest.mark.parametrize("field", ["other_certifications", "safety_precautions", "hazardous_substances",
                                   "collection_symbols", "documents"])
@pytest.mark.parametrize("value", [None, [], ["A"]], ids=["null", "empty", "one"])
def test_list_null_and_empty_are_kept(tmp_path, field, value):
    rec = make_record(**{field: value})
    with serve(tmp_path, [rec]) as c:
        assert get_data(c, rec)[field] == value


@pytest.mark.parametrize("field,value", [
    ("voltage", "3.60"), ("voltage", "99.125"), ("voltage", "48"), ("voltage", "0.5"), ("voltage", "007.10"),
])
def test_voltage_precision_and_text_kept(tmp_path, field, value):
    rec = make_record(**{field: value})
    with serve(tmp_path, [rec]) as c:
        assert get_data(c, rec)[field] == value


@pytest.mark.parametrize("value,unit", [("2600", "mAh"), ("2.50", "Ah"), ("0.001", "mAh")])
def test_rated_capacity_pair_kept(tmp_path, value, unit):
    rec = make_record(rated_capacity=value, rated_capacity_unit=unit)
    with serve(tmp_path, [rec]) as c:
        d = get_data(c, rec)
    assert (d["rated_capacity"], d["rated_capacity_unit"]) == (value, unit)


@pytest.mark.parametrize("value,unit", [("45.50", "g"), ("1.25", "kg")])
def test_mass_pair_kept(tmp_path, value, unit):
    rec = make_record(mass=value, mass_unit=unit)
    with serve(tmp_path, [rec]) as c:
        d = get_data(c, rec)
    assert (d["mass"], d["mass_unit"]) == (value, unit)


@pytest.mark.parametrize("field,value", [("label_version", "0"), ("model", "0"), ("manufacturer", "0"),
                                         ("documents", ["0"]), ("other_certifications", ["0"])])
def test_zero_text_values_are_kept_not_null(tmp_path, field, value):
    rec = make_record(**{field: value})
    with serve(tmp_path, [rec]) as c:
        assert get_data(c, rec)[field] == value


@pytest.mark.parametrize("overrides", [
    {"voltage": "0"}, {"voltage": "0.0"},
    {"rated_capacity": "0", "rated_capacity_unit": "mAh"},
    {"mass": "0.00", "mass_unit": "g"},
    {"rated_capacity": "1"},                       # value without unit
    {"mass_unit": "g"},                            # unit without value
])
def test_v2_numeric_rules_are_not_loosened(tmp_path, overrides):
    # V2 rule: measured values must be > 0 and come with their unit. V3 keeps the rule (the data is refused).
    f = write_json(tmp_path / "p.json", [make_record(**overrides)])
    with pytest.raises(DataUnavailableError):
        JsonLabelRepository(f).load_all()
    with pytest.raises(RuntimeError):
        with TestClient(create_app(provider_for(f))):
            pass


@pytest.mark.parametrize("value", ["2026-11-30", "2024-02-29", "1999-12-31"])
def test_dates_kept(tmp_path, value):
    rec = make_record(label_date=value, manufacturing_date=value)
    with serve(tmp_path, [rec]) as c:
        d = get_data(c, rec)
    assert d["label_date"] == d["manufacturing_date"] == value


@pytest.mark.parametrize("value", [
    "2026-11-30T10:00:00+08:00", "2026-12-04T08:30:00+00:00", "2026-06-30T23:59:59-05:30",
    "2026-11-30T10:00:00+05:45", "2026-01-01T00:00:00+14:00", "2026-01-01T00:00:00-12:00",
])
def test_last_updated_text_round_trip(tmp_path, value):
    rec = make_record(last_updated=value)
    with serve(tmp_path, [rec]) as c:
        assert get_data(c, rec)["last_updated"] == value


def test_last_updated_minus_zero_offset_is_written_plus_zero(tmp_path):
    # The only normalization: "-00:00" (allowed by the V2 rule) is the same offset as "+00:00".
    rec = make_record(last_updated="2026-12-04T08:30:00-00:00")
    with serve(tmp_path, [rec]) as c:
        out = get_data(c, rec)["last_updated"]
    assert out == "2026-12-04T08:30:00+00:00"
    from datetime import datetime
    assert datetime.fromisoformat(out) == datetime.fromisoformat(rec["last_updated"])
    assert datetime.fromisoformat(out).utcoffset() == datetime.fromisoformat(rec["last_updated"]).utcoffset()


def test_multiline_text_kept(tmp_path):
    rec = make_record(disposal_recycling="A\nB\n\nC")
    with serve(tmp_path, [rec]) as c:
        assert get_data(c, rec)["disposal_recycling"] == "A\nB\n\nC"


def test_non_ascii_text_kept(tmp_path):
    rec = make_record(manufacturer="台灣製造 股份有限公司", chemistry="鋰離子")
    with serve(tmp_path, [rec]) as c:
        r = c.get(URL.format(rec["product_type"], rec["product_sn"]))
    assert r.json()["data"]["manufacturer"] == "台灣製造 股份有限公司"
    assert json.loads(r.content.decode("utf-8"))["data"]["chemistry"] == "鋰離子"


# ---------- is_mock_data tri-state ----------

@pytest.mark.parametrize("source,expected", [(True, True), (False, False), ("MISSING", None)])
def test_is_mock_data_tri_state_through_v2_repository(tmp_path, source, expected):
    rec = make_record() if source == "MISSING" else make_record(is_mock_data=source)
    assert ("is_mock_data" in rec) == (source != "MISSING")
    f = write_json(tmp_path / "p.json", [rec])
    label = JsonLabelRepository(f).get("FIA01", "9875513-04158")  # V2 validation path
    assert label.is_mock_data is (source is True)              # V2 model value: missing -> default False
    assert ("is_mock_data" in label.model_fields_set) == (source != "MISSING")
    with serve(tmp_path, [rec]) as c:
        assert get_data(c, rec)["is_mock_data"] is expected


def test_is_mock_data_explicit_null_is_rejected(tmp_path):
    f = write_json(tmp_path / "p.json", [make_record(is_mock_data=None)])
    with pytest.raises(DataUnavailableError):
        JsonLabelRepository(f).load_all()
    with pytest.raises(RuntimeError):
        with TestClient(create_app(provider_for(f))):
            pass


@pytest.mark.parametrize("bad", ["true", 1, 0, "false"])
def test_is_mock_data_non_bool_is_rejected(tmp_path, bad):
    f = write_json(tmp_path / "p.json", [make_record(is_mock_data=bad)])
    with pytest.raises(DataUnavailableError):
        JsonLabelRepository(f).load_all()


# ---------- model extension does not widen the API ----------

class ExtendedLabel(Label):
    """A V2 model with an extra internal field (subclass in the test only; V2 source is not changed)."""

    internal_cost: str = "SECRET-COST-123"
    supplier_note: str | None = "SECRET-NOTE"


def test_extended_model_field_is_not_returned():
    ext = ExtendedLabel.model_validate(dict(FULL_RECORD))
    assert "internal_cost" in ext.model_dump()  # the model itself has it
    counting = CountingProvider(labels={("TEST01", "T-FULL-0001"): ext})
    with TestClient(create_app(counting)) as c:
        r = c.get(URL.format("TEST01", "T-FULL-0001"))
    assert r.status_code == 200
    assert set(r.json()["data"]) == set(PUBLIC_FIELDS_EXPECTED)
    assert "SECRET" not in r.text and "internal_cost" not in r.text and "supplier_note" not in r.text


def test_to_public_does_not_use_model_dump(monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError("model_dump used")

    lab = label_of(FULL_RECORD)
    monkeypatch.setattr(Label, "model_dump", forbidden)
    monkeypatch.setattr(Label, "model_dump_json", forbidden)
    assert to_public(lab).product_sn == "T-FULL-0001"


def test_returned_lists_are_copies():
    lab = label_of(FULL_RECORD)
    pub = to_public(lab)
    assert pub.other_certifications == lab.other_certifications
    assert pub.other_certifications is not lab.other_certifications
