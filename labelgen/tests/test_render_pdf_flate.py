"""C1-B PDF optimization: FlateDecode structure, losslessness and equality with the earlier output.

The earlier PDF (Pillow writer: Indexed gray palette + ASCIIHexDecode) is rebuilt here from the same
raster as a test-only reference, so page size, content stream and pixels can be compared directly.
"""

import io
import re
import zlib

import pytest
import zxingcpp
from PIL import PdfParser

from labelgen.app.render_common import RenderError, raster
from labelgen.app.render_pdf import COMPRESSION_LEVEL, build_pdf, render_pdf
from labelgen.app.render_png import render_png

from .conftest import BASE, KEYS
from .output_check import check_pdf_structure, png_info, read_pdf
from .test_render_b import layout_of

CASES = [(k, dpi) for k in (KEYS[0], KEYS[2], KEYS[4]) for dpi in (203, 300, 600)]
CASE_IDS = [f"{k[1][-5:]}-{dpi}" for k, dpi in CASES]


def pillow_reference_pdf(img, dpi):
    """The C1-B (before optimization) way: Pillow PDF writer on the palette image."""
    buf = io.BytesIO()
    img.convert("P").save(buf, "PDF", resolution=float(dpi))
    return buf.getvalue()


@pytest.mark.parametrize("key, dpi", CASES, ids=CASE_IDS)
def test_same_page_and_pixels_as_before(snapshot, font, key, dpi):
    layout = layout_of(snapshot, font, key, dpi=dpi)
    img = raster(layout, font)
    new, old = read_pdf(render_pdf(layout, font)), read_pdf(pillow_reference_pdf(img, dpi))
    assert old["filter"] == "ASCIIHexDecode" and new["filter"] == "FlateDecode"
    assert new["mediabox"] == pytest.approx(old["mediabox"], abs=1e-9)
    assert new["content"] == old["content"]                       # same cm matrix: full page, no offset
    assert new["size"] == old["size"] == img.size
    assert new["image"].tobytes() == old["image"].tobytes() == img.tobytes()


@pytest.mark.parametrize("key, dpi", CASES, ids=CASE_IDS)
def test_flate_stream_is_the_raster(snapshot, font, key, dpi):
    layout = layout_of(snapshot, font, key, dpi=dpi)
    img = raster(layout, font)
    data = render_pdf(layout, font)
    facts = check_pdf_structure(data)
    assert facts["objects"] == 5 and facts["streams"] == 2
    pp = PdfParser.PdfParser(buf=data)
    page = pp.read_indirect(pp.pages[0])
    image = pp.read_indirect(page[b"Resources"][b"XObject"][b"image"])
    d = image.dictionary
    assert d[b"Filter"] == PdfParser.PdfName(b"FlateDecode")
    assert d[b"ColorSpace"] == PdfParser.PdfName(b"DeviceGray") and d[b"BitsPerComponent"] == 8
    assert d[b"Width"] == layout.width_px and d[b"Height"] == layout.height_px
    assert d[b"Length"] == len(image.buf)
    assert zlib.decompress(image.buf) == img.tobytes()            # lossless, rows top to bottom
    assert image.buf == zlib.compress(img.tobytes(), COMPRESSION_LEVEL)
    assert len(image.buf) < len(img.tobytes()) // 5
    png_img, _ = png_info(render_png(layout, font))
    assert png_img.tobytes() == img.tobytes()
    assert [r.text for r in zxingcpp.read_barcodes(read_pdf(data)["image"])] == [layout.qr.url]


def test_deterministic_and_no_extra_content(snapshot, font):
    layout = layout_of(snapshot, font, KEYS[4], lang="zh-TW")
    data = render_pdf(layout, font)
    assert render_pdf(layout, font) == data
    img_start = data.index(b"stream" + bytes([10]), data.index(b"5 0 obj")) + 7
    img_end = data.rindex(bytes([10]) + b"endstream")
    text_part = data[:img_start] + data[img_end:]               # everything except the compressed image
    for word in (b"/Info", b"/JavaScript", b"/JS", b"/OpenAction", b"/AA", b"/URI", b"/Annots",
                 b"/EmbeddedFile", b"/Launch", b"/AcroForm", b"/DecodeParms"):
        assert word not in text_part
    assert data.startswith(b"%PDF-1.4" + bytes([10]) + b"%" + bytes([0xE2, 0xE3, 0xCF, 0xD3, 10]))
    assert re.search(rb"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n\d+\n%%EOF\n$", data)


def test_structure_checker_detects_damage(snapshot, font):
    data = render_pdf(layout_of(snapshot, font), font)
    check_pdf_structure(data)
    m = re.search(rb"/Length (\d+) >>\nstream\n", data[data.index(b"5 0 obj"):])
    wrong_length = data.replace(b"/Length %s >>" % m.group(1), b"/Length %d >>" % (int(m.group(1)) + 1), 1)
    shifted = data.replace(b"%PDF-1.4\n", b"%PDF-1.4\n\n", 1)
    xref_at = data.rindex(b"startxref\n") + len(b"startxref\n")
    bad_startxref = data[:xref_at] + b"1" + data[xref_at:]
    for bad in (wrong_length, shifted, bad_startxref, data[:-6]):
        with pytest.raises(AssertionError):
            check_pdf_structure(bad)


def test_build_pdf_rejects_size_mismatch():
    with pytest.raises(RenderError):
        build_pdf(b"\xff" * 10, 4, 3, 300)


@pytest.mark.parametrize("dpi, size", [(203, (799, 639)), (300, (1181, 945)), (600, (2362, 1890))])
def test_mediabox_per_dpi(snapshot, font, dpi, size):
    layout = layout_of(snapshot, font, dpi=dpi, base_url=BASE)
    pdf = read_pdf(render_pdf(layout, font))
    assert pdf["size"] == size
    assert pdf["mediabox"] == pytest.approx([0, 0, size[0] * 72 / dpi, size[1] * 72 / dpi], abs=1e-6)
