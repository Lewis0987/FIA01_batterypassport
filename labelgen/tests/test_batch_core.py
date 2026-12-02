"""C3-A: batch core (labelgen.app.batch). One snapshot, shared settings, all-or-nothing validation."""

import json

import pytest

from labelgen.app import batch as batchmod
from labelgen.app import data as datamod
from labelgen.app.batch import (BatchItem, BatchPlan, BatchSettings, Deadline, check_items, plan_batch,
                                plan_batch_from_file)
from labelgen.app.config import MAX_BATCH_LABELS
from labelgen.app.data import load_snapshot
from labelgen.app.errors import (BatchLimitError, BatchTimeoutError, BatchValidationError, DataSnapshotError,
                                 InvalidRequestError)
from labelgen.app.layout import build_layout
from labelgen.app.templates import TEMPLATES

from .conftest import BASE, KEYS, V2_DATA, legacy_record

MAX_URL = "https://labels.example.com/" + "a" * 173


def settings(t="B", dpi=300, lang="en", **kw):
    return BatchSettings(template=t, dpi=dpi, lang=lang, base_url=kw.pop("base_url", BASE), **kw)


def single(snapshot, font, sn, s: BatchSettings):
    return build_layout(snapshot, "FIA01", sn, font=font, template=TEMPLATES[s.template], dpi=s.dpi, lang=s.lang,
                        base_url=s.base_url, fields=s.fields, show_na=s.show_na)


@pytest.fixture
def count_layouts(monkeypatch):
    calls = []
    real = batchmod.build_layout

    def counting(*a, **k):
        calls.append(a[1:3])
        return real(*a, **k)
    monkeypatch.setattr(batchmod, "build_layout", counting)
    return calls


def test_check_items_order_and_forms():
    items = check_items([("FIA01", "9875513-04160"), BatchItem("FIA01", "9875513-04158"), ["FIA01", "9875513-04159"]])
    assert items == (BatchItem("FIA01", "9875513-04160"), BatchItem("FIA01", "9875513-04158"),
                     BatchItem("FIA01", "9875513-04159"))


@pytest.mark.parametrize("items, error", [
    ([], InvalidRequestError),
    ("FIA01", InvalidRequestError),
    (None, InvalidRequestError),
    ([("FIA01", "9875513-04158"), ("FIA01", "9875513-04158")], InvalidRequestError),   # duplicate
    ([("FIA01", "9875513 04158")], InvalidRequestError),
    ([("FIA01", "../x")], InvalidRequestError),
    ([("FIA01",)], InvalidRequestError),
    ([("FIA01", 4158)], InvalidRequestError),
    ([("FIA01", f"S-{i}") for i in range(MAX_BATCH_LABELS + 1)], BatchLimitError),
])
def test_check_items_refused(items, error):
    with pytest.raises(error):
        check_items(items)


def test_limit_is_fifty():
    assert MAX_BATCH_LABELS == 50
    assert len(check_items([("FIA01", f"S-{i}") for i in range(50)])) == 50


def test_fifty_ok_fifty_one_refused_before_any_layout(make_snapshot, font, count_layouts):
    snap = make_snapshot([legacy_record(sn=f"9875513-1{i:04d}") for i in range(51)])
    items = [("FIA01", f"9875513-1{i:04d}") for i in range(51)]
    plan = plan_batch(snap, items[:50], font=font, settings=settings("A", 203))
    assert len(plan.layouts) == 50 and [L.product_sn for L in plan.layouts] == [sn for _, sn in items[:50]]
    count_layouts.clear()
    with pytest.raises(BatchLimitError):
        plan_batch(snap, items, font=font, settings=settings("A", 203))
    assert count_layouts == []


@pytest.mark.parametrize("t", "ABC")
@pytest.mark.parametrize("lang", ["en", "zh-TW"])
@pytest.mark.parametrize("dpi", [203, 300, 600])
def test_plan_equals_single_layouts(snapshot, font, t, lang, dpi):
    s = settings(t, dpi, lang)
    items = list(reversed(KEYS))                                         # request order is kept
    plan = plan_batch(snapshot, items, font=font, settings=s)
    assert [(L.product_type, L.product_sn) for L in plan.layouts] == items
    assert plan.data_sha256 == snapshot.sha256 and plan.font_sha256 == font.sha256
    for L, (_, sn), r in zip(plan.layouts, items, plan.results):
        assert repr(L) == repr(single(snapshot, font, sn, s))
        assert r.ok and r.warnings == L.warnings and r.product_sn == sn


@pytest.mark.parametrize("show_na", [False, True])
def test_na_none_zero(snapshot, font, show_na):
    s = settings("B", fields=("model", "other_certifications", "label_version"), show_na=show_na)
    plan = plan_batch(snapshot, [("FIA01", "9875513-04161"), ("FIA01", "9875513-04158")], font=font, settings=s)
    L = plan.layouts[0]
    assert repr(L) == repr(single(snapshot, font, "9875513-04161", s))
    printed = [f.key for f in L.fields]
    assert "other_certifications" in printed and "label_version" in printed      # NONE and the valid zero "0"
    assert ("model" in printed) == show_na and ("model" in L.omitted_fields) == (not show_na)


def test_several_failures_all_listed_nothing_planned(snapshot, font):
    items = [("FIA01", "9875513-04158"), ("FIA01", "9875513-09999"), ("FIA01", "9875513-04162"),
             ("FIA02", "9875513-04158")]
    with pytest.raises(BatchValidationError) as ei:
        plan_batch(snapshot, items, font=font, settings=settings("A", fields=("part_number",)))
    res = ei.value.results
    assert [(r.index, r.product_sn, r.ok, r.error_code) for r in res] == [
        (0, "9875513-04158", True, None), (1, "9875513-09999", False, "PRODUCT_NOT_FOUND"),
        (2, "9875513-04162", False, "LAYOUT_OVERFLOW"), (3, "9875513-04158", False, "PRODUCT_NOT_FOUND")]
    assert res[2].error_details and all({"element", "reason"} <= set(d) for d in res[2].error_details)
    assert ei.value.code == "BATCH_FAILED" and "3 of 4" in str(ei.value)


def test_long_text_overflow_refused(snapshot, font):
    with pytest.raises(BatchValidationError) as ei:
        plan_batch(snapshot, KEYS, font=font, settings=settings("A", show_na=True))
    bad = [r for r in ei.value.results if not r.ok]
    assert [r.product_sn for r in bad] == ["9875513-04162"] and bad[0].error_code == "LAYOUT_OVERFLOW"


def test_missing_glyph_listed(make_snapshot, font):
    snap = make_snapshot([legacy_record(manufacturer="Demo \U0001F600"), legacy_record(sn="9875513-04159")])
    with pytest.raises(BatchValidationError) as ei:
        plan_batch(snap, [("FIA01", "9875513-04158"), ("FIA01", "9875513-04159")], font=font,
                   settings=settings(fields=("manufacturer",)))
    r0, r1 = ei.value.results
    assert r0.error_code == "GLYPH_MISSING" and r0.error_details == {"field_value:manufacturer": ["U+1F600"]}
    assert r1.ok


def test_qr_too_dense_every_product(snapshot, font):
    with pytest.raises(BatchValidationError) as ei:
        plan_batch(snapshot, KEYS, font=font, settings=settings("A", fields=("voltage",), base_url=MAX_URL))
    assert {r.error_code for r in ei.value.results} == {"QR_TOO_DENSE"}


def test_qr_warning_kept(snapshot, font):
    plan = plan_batch(snapshot, KEYS[:2], font=font, settings=settings("C", base_url=MAX_URL))
    assert all("QR_MODULE_BELOW_RECOMMENDED" in [w.code for w in r.warnings] for r in plan.results)


@pytest.mark.parametrize("bad", [
    {"base_url": "javascript:alert(1)"}, {"base_url": "ftp://example.com"}, {"base_url": "http://"},
    {"t": "D"}, {"dpi": 150}, {"lang": "fr"}, {"fields": ("model", "nope")}, {"show_na": 1}])
def test_invalid_shared_settings_refuse_whole_batch(snapshot, font, count_layouts, bad):
    kw = dict(bad)
    s = settings(kw.pop("t", "B"), kw.pop("dpi", 300), kw.pop("lang", "en"), **kw)
    with pytest.raises(InvalidRequestError):
        plan_batch(snapshot, KEYS, font=font, settings=s)
    assert count_layouts == []                                           # not repeated per product


def test_data_file_read_once(monkeypatch, font):
    calls = []
    real = datamod.JsonLabelRepository.load_all

    def counting(self):
        calls.append(1)
        return real(self)
    monkeypatch.setattr(datamod.JsonLabelRepository, "load_all", counting)
    plan = plan_batch_from_file(V2_DATA, KEYS, font=font, settings=settings())
    assert len(plan.layouts) == 5 and len(calls) == 1


def test_invalid_data_file_refused(tmp_path, font, count_layouts):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(DataSnapshotError):
        plan_batch_from_file(bad, KEYS, font=font, settings=settings())
    with pytest.raises(DataSnapshotError):
        plan_batch_from_file(tmp_path / "missing.json", KEYS, font=font, settings=settings())
    assert count_layouts == []


def test_one_snapshot_even_if_file_changes(tmp_path, font):
    data = tmp_path / "p.json"
    data.write_bytes(V2_DATA.read_bytes())
    snap = load_snapshot(data)
    recs = json.loads(data.read_text(encoding="utf-8"))
    recs[0]["voltage"] = "9.9"
    data.write_text(json.dumps(recs, ensure_ascii=False), encoding="utf-8")   # file changes after the snapshot
    plan = plan_batch(snap, KEYS, font=font, settings=settings())
    assert {L.data_sha256 for L in plan.layouts} == {snap.sha256} == {plan.data_sha256}
    assert repr(plan.layouts[0]) == repr(single(load_snapshot(V2_DATA), font, "9875513-04158", settings()))


def test_timeout_during_layout(snapshot, font):
    t = iter(range(0, 1000, 10))
    with pytest.raises(BatchTimeoutError):
        plan_batch(snapshot, KEYS, font=font, settings=settings(), deadline=Deadline(25, clock=lambda: next(t)))
    assert Deadline().clock is __import__("time").monotonic
    with pytest.raises(ValueError):
        Deadline(0)


def test_plan_invariants(snapshot, font):
    plan = plan_batch(snapshot, KEYS[:2], font=font, settings=settings())
    with pytest.raises(ValueError):
        BatchPlan(plan.data_sha256, plan.font_family, plan.font_sha256, plan.settings, plan.items[::-1], plan.layouts)
    with pytest.raises(ValueError):
        BatchPlan("0" * 64, plan.font_family, plan.font_sha256, plan.settings, plan.items, plan.layouts)
