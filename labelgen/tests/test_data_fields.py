"""C0: read-only data snapshot (V2-B repository) and field resolution (N/A, NONE, zero)."""

import hashlib
import json

import pytest

from labelgen.app import fields as F
from labelgen.app import i18n
from labelgen.app.data import load_snapshot
from labelgen.app.errors import DataSnapshotError, InvalidRequestError, ProductNotFoundError

from .conftest import KEYS, V2_DATA, legacy_record

EN, ZH = i18n.strings("en"), i18n.strings("zh-TW")


def test_snapshot_of_v2_data(snapshot):
    assert sorted(snapshot.keys()) == KEYS
    assert snapshot.sha256 == hashlib.sha256(V2_DATA.read_bytes()).hexdigest()
    with pytest.raises(TypeError):
        snapshot.labels[("X", "Y")] = None  # read-only mapping


def test_product_not_found(snapshot):
    with pytest.raises(ProductNotFoundError):
        snapshot.get("FIA01", "0000000-00000")
    with pytest.raises(ProductNotFoundError):
        snapshot.get("FIA02", "9875513-04158")


@pytest.mark.parametrize("ptype, sn", [("FIA01", "9875513 04158"), ("", "1"), ("FIA01", "../x"), (None, "1")])
def test_invalid_key(snapshot, ptype, sn):
    with pytest.raises(InvalidRequestError):
        snapshot.get(ptype, sn)


@pytest.mark.parametrize("content", [
    "{not json", "", "{}", "[1]", "[NaN]",
    json.dumps([legacy_record(), legacy_record()]),                       # duplicate product key
    json.dumps([legacy_record(colour="red")]),                            # unknown field
    json.dumps([legacy_record(voltage="0")]),                             # invalid value
    '[{"product_sn": "1", "product_sn": "2"}]',                           # duplicate JSON key
])
def test_invalid_data_file_refused(tmp_path, content):
    p = tmp_path / "bad.json"
    p.write_text(content, encoding="utf-8")
    with pytest.raises(DataSnapshotError):
        load_snapshot(p)


def test_missing_data_file(tmp_path):
    with pytest.raises(DataSnapshotError):
        load_snapshot(tmp_path / "missing.json")


def test_file_changed_while_reading(tmp_path, monkeypatch):
    p = tmp_path / "d.json"
    p.write_text(json.dumps([legacy_record()]), encoding="utf-8")
    import labelgen.app.data as data

    real = data.JsonLabelRepository.load_all

    def load_and_modify(self):
        result = real(self)
        p.write_text(json.dumps([legacy_record(voltage="3.7")]), encoding="utf-8")
        return result

    monkeypatch.setattr(data.JsonLabelRepository, "load_all", load_and_modify)
    with pytest.raises(DataSnapshotError, match="changed while"):
        load_snapshot(p)


def test_selection_rules():
    assert F.check_selection(F.DEFAULT_FIELDS) == F.DEFAULT_FIELDS
    assert set(F.DEFAULT_FIELDS) <= set(F.SELECTABLE_FIELDS)
    for bad in (["product_type"], ["product_sn"], ["colour"], ["model", "model"], "model", None, [1]):
        with pytest.raises(InvalidRequestError):
            F.check_selection(bad)
    assert F.check_selection([]) == ()


def _texts(resolved):
    return {r.key: (r.state, r.text) for r in resolved}


def test_04158_full_record(snapshot):
    printed, omitted = F.resolve(snapshot.get("FIA01", "9875513-04158"), F.DEFAULT_FIELDS, EN, False)
    t = _texts(printed)
    assert t["voltage"] == ("value", "3.6 V") and t["rated_capacity"] == ("value", "2600 mAh")
    assert t["mass"] == ("value", "45.50 g") and t["manufacturing_date"] == ("value", "2026-11-20")
    assert t["part_number"] == ("value", "MOCK-PN-0001") and t["label_date"] == ("value", "2026-11-30")
    assert omitted == ("ul_information",)  # UL is never provided: N/A, not printed by default


def test_04160_legacy_record(snapshot):
    label = snapshot.get("FIA01", "9875513-04160")
    assert label.is_mock_data is False and label.model is None
    printed, omitted = F.resolve(label, F.DEFAULT_FIELDS, EN, False)
    assert _texts(printed) == {"voltage": ("value", "3.8 V"), "label_date": ("value", "2026-12-02")}
    assert omitted == ("model", "part_number", "rated_capacity", "mass", "manufacturing_date",
                       "manufacturer", "ul_information")
    printed, omitted = F.resolve(label, F.DEFAULT_FIELDS, EN, True)
    assert omitted == () and [r.key for r in printed] == list(F.DEFAULT_FIELDS)
    assert all(r.text == "N/A" for r in printed if r.state == "na")


def test_04161_na_none_and_zero(snapshot):
    label = snapshot.get("FIA01", "9875513-04161")
    sel = ("label_version", "other_certifications", "model", "voltage")
    printed, omitted = F.resolve(label, sel, EN, False)
    t = _texts(printed)
    assert t["label_version"] == ("value", "0")             # "0" is a valid value
    assert t["other_certifications"] == ("none", "NONE")    # [] -> NONE, always printed
    assert "model" not in t and omitted == ("model",)       # null -> N/A, omitted by default
    printed, _ = F.resolve(label, sel, ZH, True)
    t = _texts(printed)
    assert t["model"] == ("na", "N/A") and t["other_certifications"] == ("none", "NONE")


def test_zero_overrides_stay_values(snapshot):
    label = snapshot.get("FIA01", "9875513-04160")
    printed, _ = F.resolve(label, ("voltage", "mass", "chemistry"), EN, False,
                           overrides={"voltage": "0", "mass": 0, "chemistry": 0.0})
    assert _texts(printed) == {"voltage": ("value", "0"), "mass": ("value", "0"), "chemistry": ("value", "0.0")}
    with pytest.raises(KeyError):
        F.resolve(label, ("voltage",), EN, False, overrides={"colour": "x"})


def test_ul_is_text_only_na(snapshot):
    for key in KEYS:
        printed, _ = F.resolve(snapshot.get(*key), ("ul_information",), EN, True)
        assert _texts(printed) == {"ul_information": ("na", "N/A")}


def test_list_values_joined(snapshot):
    printed, _ = F.resolve(snapshot.get("FIA01", "9875513-04158"), ("other_certifications",), EN, True)
    assert _texts(printed) == {"other_certifications": ("na", "N/A")}  # null in 04158


def test_languages():
    assert i18n.check_lang("en") == "en" and i18n.check_lang("zh-TW") == "zh-TW"
    for bad in ("zh", "fr", "", None):
        with pytest.raises(InvalidRequestError):
            i18n.strings(bad)
    assert EN["model"] == "Model" and ZH["model"] == "型號" and ZH["product_sn"] == "產品序號"
    assert i18n.band_text("en", False) == "DEMO — NOT FOR PRODUCTION"
    assert i18n.band_text("en", True) == "DEMO — NOT FOR PRODUCTION · Mock Data"
    assert i18n.band_text("zh-TW", True) == "DEMO — NOT FOR PRODUCTION · 模擬資料"
