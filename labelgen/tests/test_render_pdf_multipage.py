"""C3-A: multi-page PDF (render_pdf.build_pdf_pages / pdf_page). build_pdf() itself is unchanged."""

import io
import re

import pytest
import zxingcpp
from PIL import Image

from labelgen.app.layout import build_layout
from labelgen.app.render import render
from labelgen.app.render_common import RenderError, raster
from labelgen.app.render_pdf import PdfPage, build_pdf, build_pdf_pages, pdf_page
from labelgen.app.templates import TEMPLATES

from .conftest import BASE, KEYS
from .output_check import check_pdf_structure, read_pdf, read_pdf_pages


def layout(snapshot, font, sn, t="B", dpi=300, lang="en", **kw):
    return build_layout(snapshot, "FIA01", sn, font=font, template=TEMPLATES[t], dpi=dpi, lang=lang, base_url=BASE, **kw)


def page_of(lay, font):
    img = raster(lay, font)
    return pdf_page(img.tobytes(), img.width, img.height, lay.dpi), img


@pytest.mark.parametrize("t", "ABC")
@pytest.mark.parametrize("dpi", [203, 300, 600])
def test_one_page_equals_build_pdf_and_render_pdf(snapshot, font, t, dpi):
    for _, sn in KEYS:
        lay = layout(snapshot, font, sn, t, dpi, "zh-TW" if sn.endswith(("59", "61")) else "en")
        pg, img = page_of(lay, font)
        one = build_pdf_pages([pg])
        assert one == build_pdf(img.tobytes(), img.width, img.height, dpi) == render(lay, font, "pdf")


def test_five_pages_structure_pixels_qr(snapshot, font):
    lays = [layout(snapshot, font, sn, "C", 300, "zh-TW") for _, sn in KEYS]
    pdf = build_pdf_pages([page_of(L, font)[0] for L in lays])
    info = check_pdf_structure(pdf)
    assert info["objects"] == 2 + 3 * 5 and info["streams"] == 10
    assert pdf.count(b"/Type /Page ") == 5 and b"/Count 5 " in pdf
    assert re.search(rb"/Kids \[3 0 R 6 0 R 9 0 R 12 0 R 15 0 R\]", pdf)
    pages = read_pdf_pages(pdf)
    assert len(pages) == 5
    for L, pg in zip(lays, pages):
        single = read_pdf(render(L, font, "pdf"))
        assert pg["mediabox"] == single["mediabox"]                      # same page size as the single PDF
        assert pg["content"] == single["content"]                        # image over the whole page, no scaling
        assert pg["size"] == (L.width_px, L.height_px) and pg["bits"] == 8 and pg["decode_parms"] is None
        png = Image.open(io.BytesIO(render(L, font, "png")))
        assert pg["image"].tobytes() == png.tobytes()                    # pixels == PNG pixels
        assert [r.text for r in zxingcpp.read_barcodes(pg["image"])] == [L.qr.url]


def test_mixed_page_sizes_and_order(snapshot, font):
    lays = [layout(snapshot, font, "9875513-04158", t, d) for t, d in (("A", 203), ("B", 600), ("C", 300))]
    pages = read_pdf_pages(build_pdf_pages([page_of(L, font)[0] for L in lays]))
    assert [p["size"] for p in pages] == [(L.width_px, L.height_px) for L in lays]
    assert [p["mediabox"] for p in pages] == [read_pdf(render(L, font, "pdf"))["mediabox"] for L in lays]


def test_fifty_pages_no_extra_pages():
    gray = bytes([255]) * (20 * 10)
    pages = [pdf_page(gray, 20, 10, 300) for _ in range(50)]
    pdf = build_pdf_pages(pages)
    check_pdf_structure(pdf)
    assert len(read_pdf_pages(pdf)) == 50 and pdf.count(b"/Type /Page ") == 50


def test_refused_inputs():
    with pytest.raises(RenderError):
        build_pdf_pages([])
    with pytest.raises(RenderError):
        build_pdf_pages([b"not a page"])
    with pytest.raises(RenderError):
        pdf_page(b"\x00" * 10, 4, 4, 300)                                  # raster size mismatch
    assert isinstance(pdf_page(b"\x00" * 16, 4, 4, 300), PdfPage)
