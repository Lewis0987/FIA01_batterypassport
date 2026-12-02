"""C3-A: batch ZIP / manifest.json / standalone multi-page PDF (labelgen.app.bundle)."""

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import zxingcpp
from PIL import Image

from labelgen.app import bundle as bundlemod
from labelgen.app.batch import BatchSettings, Deadline, plan_batch
from labelgen.app.bundle import (MANIFEST_NAME, BundleOptions, build_multipage_pdf, build_zip, label_filename,
                                 multipage_filename, zip_filename)
from labelgen.app.config import MAX_BATCH_PDF_PAGES, MAX_BATCH_ZIP_BYTES, MAX_BATCH_ZIP_MEMBERS
from labelgen.app.errors import BatchLimitError, BatchTimeoutError, InvalidRequestError
from labelgen.app.render import render
from labelgen.app.render_common import RenderError

from .conftest import BASE, KEYS, ROOT, legacy_record
from .output_check import check_pdf_structure, read_pdf, read_pdf_pages

ALL = BundleOptions(png=True, svg=True, pdf=True, multipage_pdf=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def plan_of(snapshot, font, t="B", dpi=300, lang="en", items=KEYS, **kw):
    return plan_batch(snapshot, items, font=font, settings=BatchSettings(t, dpi, lang, BASE, **kw))


@pytest.fixture(scope="module")
def plan_b(snapshot, font):
    return plan_of(snapshot, font)


@pytest.fixture(scope="module")
def zip_b(plan_b, font):
    return build_zip(plan_b, font, ALL)


def test_limits_configured():
    assert (MAX_BATCH_ZIP_MEMBERS, MAX_BATCH_ZIP_BYTES, MAX_BATCH_PDF_PAGES) == (160, 67_108_864, 50)
    assert 50 * 3 + 1 + 1 <= MAX_BATCH_ZIP_MEMBERS                       # largest batch fits the member limit


def test_zip_members_order_names_and_settings(plan_b, zip_b):
    zf = zipfile.ZipFile(io.BytesIO(zip_b.data))
    assert zf.testzip() is None
    names = [i.filename for i in zf.infolist()]
    expected = [f"{fmt}/B_FIA01_{sn}_en_300dpi.{fmt}" for _, sn in KEYS for fmt in ("png", "svg", "pdf")]
    assert names == expected + ["labels_B_en_300dpi_5items.pdf", MANIFEST_NAME]
    assert len(set(names)) == len(names) == 17
    for i in zf.infolist():
        assert re.fullmatch(r"((png|svg|pdf)/)?[A-Za-z0-9][A-Za-z0-9._-]*", i.filename) and ".." not in i.filename
        assert i.date_time == (1980, 1, 1, 0, 0, 0) and i.create_system == 0 and not i.comment
        assert i.external_attr == 0o100644 << 16 == bundlemod.ZIP_FILE_ATTR
        deflate = i.filename.endswith((".svg", ".json"))
        assert i.compress_type == (zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED)
    assert zip_b.filename == f"labels_B_en_300dpi_5items_{plan_b.data_sha256[:8]}.zip" == zip_filename(plan_b)


def test_zip_members_equal_single_renderer(plan_b, zip_b, font):
    zf = zipfile.ZipFile(io.BytesIO(zip_b.data))
    for L in plan_b.layouts:
        for fmt in ("png", "svg", "pdf"):
            assert zf.read(f"{fmt}/{label_filename(L, fmt)}") == render(L, font, fmt)


def test_manifest(plan_b, zip_b, font):
    zf = zipfile.ZipFile(io.BytesIO(zip_b.data))
    m = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
    assert m == zip_b.manifest
    assert m["schema"] == "fia01-labelgen-batch-manifest" and m["schema_version"] == 1
    assert m["data_sha256"] == plan_b.data_sha256 and m["font"] == {"family": font.family, "sha256": font.sha256}
    L0 = plan_b.layouts[0]
    assert m["settings"] == {"template": {"id": "B", "width_mm": 100.0, "height_mm": 80.0}, "dpi": 300, "lang": "en",
                             "fields": list(L0.selected_fields), "show_na": False, "base_url": BASE}
    assert m["outputs"] == {"png": True, "svg": True, "pdf": True, "multipage_pdf": True}
    assert m["count"] == 5 and m["zip_members"] == 17
    listed = set()
    for pos, (it, L) in enumerate(zip(m["items"], plan_b.layouts), start=1):
        assert it["position"] == pos and (it["product_type"], it["product_sn"]) == (L.product_type, L.product_sn)
        assert it["qr_url"] == L.qr.url == f"{BASE}/FIA01/{L.product_sn}" and it["is_mock_data"] == L.is_mock_data
        assert it["printed_fields"] == [f.key for f in L.fields] and it["omitted_fields"] == list(L.omitted_fields)
        assert it["warnings"] == [{"code": w.code, "message": w.message} for w in L.warnings]
        assert it["qr"]["version"] == L.qr.version and it["qr"]["module_px"] == L.qr.module_px
        assert it["multipage_pdf_page"] == pos
        for f in it["files"]:
            data = zf.read(f["path"])
            assert f["bytes"] == len(data) and f["sha256"] == sha(data)
            listed.add(f["path"])
    mp = m["multipage_pdf"]
    data = zf.read(mp["path"])
    assert mp["pages"] == 5 and mp["bytes"] == len(data) and mp["sha256"] == sha(data)
    assert mp["page_order"] == [{"page": i + 1, "product_type": "FIA01", "product_sn": sn} for i, (_, sn) in enumerate(KEYS)]
    listed.add(mp["path"])
    assert listed | {MANIFEST_NAME} == set(zf.namelist())                 # everything but the manifest itself
    assert MANIFEST_NAME not in json.dumps(m["items"]) and "created" not in json.dumps(m)  # no timestamp


def test_multipage_in_zip_and_standalone(plan_b, zip_b, font):
    zf = zipfile.ZipFile(io.BytesIO(zip_b.data))
    pdf, name = build_multipage_pdf(plan_b, font)
    assert name == multipage_filename(plan_b) and pdf == zf.read(name)
    check_pdf_structure(pdf)
    pages = read_pdf_pages(pdf)
    assert len(pages) == 5
    for L, pg in zip(plan_b.layouts, pages):
        assert pg["mediabox"] == read_pdf(render(L, font, "pdf"))["mediabox"]
        assert pg["image"].tobytes() == Image.open(io.BytesIO(render(L, font, "png"))).tobytes()
        assert [r.text for r in zxingcpp.read_barcodes(pg["image"])] == [L.qr.url]


def test_reproducible(plan_b, zip_b, font):
    again = build_zip(plan_b, font, ALL)
    assert again.data == zip_b.data and again.manifest == zip_b.manifest


@pytest.mark.parametrize("t, lang, dpi", [(t, lang, 300) for t in "ABC" for lang in ("en", "zh-TW")]
                         + [(t, "en", dpi) for t in "ABC" for dpi in (203, 600)])
def test_matrix_members_equal_single(snapshot, font, t, lang, dpi):
    plan = plan_of(snapshot, font, t, dpi, lang)
    z = build_zip(plan, font, ALL)
    zf = zipfile.ZipFile(io.BytesIO(z.data))
    for L in plan.layouts:
        for fmt in ("png", "svg", "pdf"):
            assert zf.read(f"{fmt}/{label_filename(L, fmt)}") == render(L, font, fmt)
    pages = read_pdf_pages(zf.read(multipage_filename(plan)))
    assert [p["size"] for p in pages] == [(L.width_px, L.height_px) for L in plan.layouts]


@pytest.mark.parametrize("opts, folders, multipage", [
    (BundleOptions(png=True), ["png"], False), (BundleOptions(svg=True), ["svg"], False),
    (BundleOptions(pdf=True), ["pdf"], False), (BundleOptions(multipage_pdf=True), [], True),
    (BundleOptions(svg=True, multipage_pdf=True), ["svg"], True), (BundleOptions(png=True, pdf=True), ["png", "pdf"], False)])
def test_format_selection(plan_b, font, opts, folders, multipage):
    z = build_zip(plan_b, font, opts)
    names = zipfile.ZipFile(io.BytesIO(z.data)).namelist()
    expected = [f"{f}/B_FIA01_{sn}_en_300dpi.{f}" for _, sn in KEYS for f in folders]
    assert names == expected + (["labels_B_en_300dpi_5items.pdf"] if multipage else []) + [MANIFEST_NAME]
    assert (z.manifest["multipage_pdf"] is not None) == multipage


@pytest.mark.parametrize("opts", [BundleOptions(), BundleOptions(png=1)])
def test_no_or_invalid_output_refused(plan_b, font, opts):
    with pytest.raises(InvalidRequestError):
        build_zip(plan_b, font, opts)


@pytest.fixture
def no_render(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("must not render")
    monkeypatch.setattr(bundlemod, "render", boom)
    monkeypatch.setattr(bundlemod, "raster", boom)


def test_member_limit_checked_before_rendering(plan_b, font, no_render):
    with pytest.raises(BatchLimitError):
        build_zip(plan_b, font, ALL, max_members=16)                      # 17 needed


def test_member_limit_exact_boundary(plan_b, font):
    assert len(zipfile.ZipFile(io.BytesIO(build_zip(plan_b, font, ALL, max_members=17).data)).namelist()) == 17


def test_page_limit_checked_before_rendering(plan_b, font, no_render):
    with pytest.raises(BatchLimitError):
        build_zip(plan_b, font, ALL, max_pages=4)
    with pytest.raises(BatchLimitError):
        build_multipage_pdf(plan_b, font, max_pages=4)


def test_size_limit_exact_boundary(plan_b, zip_b, font):
    n = len(zip_b.data)
    assert build_zip(plan_b, font, ALL, max_bytes=n).data == zip_b.data
    with pytest.raises(BatchLimitError):
        build_zip(plan_b, font, ALL, max_bytes=n - 1)


def test_size_limit_stops_while_writing(plan_b, font, monkeypatch):
    calls = []
    real = bundlemod.render
    monkeypatch.setattr(bundlemod, "render", lambda *a: calls.append(a[2]) or real(*a))
    with pytest.raises(BatchLimitError):
        build_zip(plan_b, font, ALL, max_bytes=100_000)
    assert 0 < len(calls) < 10                                           # stopped early, not after all 5 labels


def test_timeout_during_output_gives_nothing(plan_b, font):
    t = iter(range(0, 1000, 10))
    with pytest.raises(BatchTimeoutError):
        build_zip(plan_b, font, ALL, deadline=Deadline(25, clock=lambda: next(t)))
    t2 = iter(range(0, 1000, 10))
    with pytest.raises(BatchTimeoutError):
        build_multipage_pdf(plan_b, font, deadline=Deadline(25, clock=lambda: next(t2)))


def test_render_failure_gives_nothing(plan_b, font, monkeypatch):
    real, n = bundlemod.render, []

    def failing(L, f, fmt):
        n.append(1)
        if len(n) == 5:
            raise RenderError("simulated renderer failure")
        return real(L, f, fmt)
    monkeypatch.setattr(bundlemod, "render", failing)
    with pytest.raises(RenderError):
        build_zip(plan_b, font, ALL)


def test_unsafe_names_refused():
    fake = SimpleNamespace(template_id="B", product_type="FIA01", product_sn="../x", lang="en", dpi=300)
    with pytest.raises(InvalidRequestError):
        label_filename(fake, "png")
    with pytest.raises(InvalidRequestError):
        label_filename(SimpleNamespace(template_id="B", product_type="FIA01", product_sn="1", lang="en", dpi=300), "exe")
    w = bundlemod._ZipWriter(1_000_000)
    w.add("png/a.png", b"x")
    for bad in ("png/a.png", "../a.png", "/a.png", "png/../a.png", "a/b/c.png", "png\\a.png", "png/", ".hidden"):
        with pytest.raises(InvalidRequestError):
            w.add(bad, b"x")


def test_fifty_products_within_limits(make_snapshot, font):
    snap = make_snapshot([legacy_record(sn=f"9875513-1{i:04d}") for i in range(50)])
    plan = plan_batch(snap, [("FIA01", f"9875513-1{i:04d}") for i in range(50)], font=font,
                      settings=BatchSettings("A", 203, "en", BASE))
    z = build_zip(plan, font, ALL)
    zf = zipfile.ZipFile(io.BytesIO(z.data))
    assert len(zf.namelist()) == 152 <= MAX_BATCH_ZIP_MEMBERS and len(z.data) <= MAX_BATCH_ZIP_BYTES
    assert len(read_pdf_pages(zf.read(multipage_filename(plan)))) == 50


def test_nothing_written_to_disk(plan_b, font):
    def state():
        return {p: sha(p.read_bytes()) for d in ("output", "v2/data") for p in sorted((ROOT / d).rglob("*")) if p.is_file()}
    before = state()
    build_zip(plan_b, font, ALL)
    build_multipage_pdf(plan_b, font)
    assert state() == before
