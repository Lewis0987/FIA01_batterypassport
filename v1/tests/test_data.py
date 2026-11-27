"""Data model and repository tests (D-12, D-14, T-04, T-05)."""

from datetime import date
from pathlib import Path

import pytest

from v1.app.repository import DataUnavailableError, JsonLabelRepository
from v1.tests.conftest import DEMO_DATA_FILE, make_record, write_json


def load(tmp_path: Path, data):
    return JsonLabelRepository(write_json(tmp_path / "p.json", data)).load_all()


def test_demo_data_file_is_valid():
    labels = JsonLabelRepository(DEMO_DATA_FILE).load_all()
    assert len(labels) == 5
    assert {sn for _, sn in labels} == {f"9875513-0415{i}" for i in range(8, 10)} | {
        f"9875513-0416{i}" for i in range(0, 3)
    }


def test_valid_record_parsed(tmp_path):
    labels = load(tmp_path, [make_record(voltage="3.60")])
    label = labels[("FIA01", "9875513-04158")]
    assert label.label_date == date(2026, 11, 30)
    assert label.voltage == "3.60"  # original precision kept


# D-12 duplicate composite key
def test_D12_duplicate_composite_key_rejected(tmp_path):
    with pytest.raises(DataUnavailableError, match="duplicate key"):
        load(tmp_path, [make_record(), make_record(voltage="5")])


def test_D12_same_sn_different_type_is_not_duplicate(tmp_path):
    labels = load(tmp_path, [make_record(), make_record(product_type="TEST02")])
    assert len(labels) == 2


# T-05 duplicate JSON key inside one object
def test_T05_duplicate_json_key_in_object_rejected(tmp_path):
    p = tmp_path / "p.json"
    p.write_text(
        '[{"product_sn": "9875513-04158", "product_type": "FIA01", "label_date": "2026-11-30",'
        ' "voltage": "3.6", "voltage": "9.9", "voltage_unit": "V", "ul_status": "not_provided",'
        ' "ul_number": null, "ul_info": null}]',
        encoding="utf-8",
    )
    with pytest.raises(DataUnavailableError, match="duplicate JSON key 'voltage'"):
        JsonLabelRepository(p).load_all()


# T-04 data file missing
def test_T04_missing_file(tmp_path):
    with pytest.raises(DataUnavailableError, match="cannot read data file"):
        JsonLabelRepository(tmp_path / "nope.json").load_all()


# D-14 invalid data
INVALID_RECORDS = {
    "date_wrong_format": make_record(label_date="2026/11/30"),
    "date_not_calendar": make_record(label_date="2026-02-30"),
    "date_compact": make_record(label_date="20261130"),
    "date_with_time": make_record(label_date="2026-11-30T00:00:00"),
    "date_as_number": make_record(label_date=20261130),
    "voltage_float": make_record(voltage=3.6),
    "voltage_int": make_record(voltage=48),
    "voltage_negative": make_record(voltage="-3.6"),
    "voltage_zero": make_record(voltage="0"),
    "voltage_zero_decimal": make_record(voltage="0.00"),
    "voltage_text": make_record(voltage="3.6V"),
    "voltage_comma": make_record(voltage="3,6"),
    "voltage_exponent": make_record(voltage="3e1"),
    "voltage_unicode_digit": make_record(voltage="３.６"),
    "voltage_empty": make_record(voltage=""),
    "unit_not_V": make_record(voltage_unit="mV"),
    "ul_status_certified": make_record(ul_status="certified"),
    "ul_status_unknown": make_record(ul_status="pending"),
    "ul_number_with_not_provided": make_record(ul_number="E000000"),
    "ul_info_with_not_provided": make_record(ul_info="some text"),
    "unknown_field": make_record(extra_field="x"),
    "sn_bad_chars": make_record(product_sn="9875513/04158"),
    "sn_empty": make_record(product_sn=""),
    "sn_too_long": make_record(product_sn="A" * 65),
    "type_space": make_record(product_type="FIA 01"),
    "sn_as_number": make_record(product_sn=987551304158),
}


@pytest.mark.parametrize("record", INVALID_RECORDS.values(), ids=INVALID_RECORDS.keys())
def test_D14_invalid_record_rejected(tmp_path, record):
    with pytest.raises(DataUnavailableError):
        load(tmp_path, [make_record(product_sn="OTHER-1"), record])


@pytest.mark.parametrize("field", ["product_sn", "product_type", "label_date", "voltage", "voltage_unit", "ul_status"])
def test_D14_missing_required_field_rejected(tmp_path, field):
    record = make_record()
    del record[field]
    with pytest.raises(DataUnavailableError):
        load(tmp_path, [record])


@pytest.mark.parametrize(
    "text",
    ["", "not json", "{}", '{"a": 1}', "[1, 2]", '[{"voltage": NaN}]', '[{"product_sn": "x",}]'],
    ids=["empty", "garbage", "object", "object2", "non_objects", "nan", "trailing_comma"],
)
def test_D14_invalid_file_structure_rejected(tmp_path, text):
    p = tmp_path / "p.json"
    p.write_text(text, encoding="utf-8")
    with pytest.raises(DataUnavailableError):
        JsonLabelRepository(p).load_all()


def test_utf8_bom_accepted(tmp_path):
    p = tmp_path / "p.json"
    p.write_text('[{"product_sn": "A-1", "product_type": "FIA01", "label_date": "2026-11-30",'
                 ' "voltage": "3.6", "voltage_unit": "V", "ul_status": "not_provided"}]',
                 encoding="utf-8-sig")
    assert ("FIA01", "A-1") in JsonLabelRepository(p).load_all()
