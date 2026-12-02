"""C0: QR URL, matrix, ECC / quiet zone and module size limits (shared gen_qr rules)."""

import pytest
import zxingcpp
from PIL import Image

from labelgen.app.config import QR_MODULE_MIN_MM, QR_MODULE_WARN_MM
from labelgen.app.errors import InvalidRequestError, QrTooDenseError
from labelgen.app.qr import check_base_url, fit_symbol, is_loopback, make_symbol
from labelgen.app.units import px_to_mm
from tools import gen_qr

from .conftest import BASE


def _decode(symbol, module_px=4):
    """Test-only rasterisation of the matrix (not a C1 renderer) to prove it decodes."""
    n = symbol.modules
    img = Image.new("L", (n * module_px, n * module_px), 255)
    px = img.load()
    for y, row in enumerate(symbol.matrix):
        for x, dark in enumerate(row):
            if dark:
                for dy in range(module_px):
                    for dx in range(module_px):
                        px[x * module_px + dx, y * module_px + dy] = 0
    return [r.text for r in zxingcpp.read_barcodes(img)]


def test_url_points_to_v2_product_page():
    s = make_symbol(BASE, "FIA01", "9875513-04158")
    assert s.url == "http://localhost:8001/FIA01/9875513-04158"
    assert s.url == gen_qr.build_product_url(BASE, "FIA01", "9875513-04158")
    assert ":8002" not in s.url


def test_matrix_equals_gen_qr_rules():
    s = make_symbol(BASE, "FIA01", "9875513-04158")
    ref = gen_qr.make_qr(s.url)
    assert s.error == ref.error == "M"
    assert s.version == ref.version == 3
    assert s.border == gen_qr.QR_BORDER == 4
    assert s.matrix == tuple(tuple(bool(v) for v in r) for r in ref.matrix_iter(border=4))
    assert s.modules == 21 + 4 * (s.version - 1) + 2 * 4 == 37
    # quiet zone is light on all four sides
    assert not any(any(r) for r in s.matrix[:4] + s.matrix[-4:])
    assert not any(any(r[:4]) or any(r[-4:]) for r in s.matrix)


@pytest.mark.parametrize("base", [BASE, "http://192.168.100.200:8001", "https://labels.example.com/fia01"])
def test_matrix_decodes_to_url(base):
    s = make_symbol(base, "FIA01", "9875513-04162")
    assert _decode(s) == [f"{base}/FIA01/9875513-04162"]


@pytest.mark.parametrize("dpi, module_px", [(203, 6), (300, 10), (600, 20)])
def test_template_b_module_size(dpi, module_px):
    s = make_symbol(BASE, "FIA01", "9875513-04158")
    fit = fit_symbol(s, 3.0, 11.0, 32.0, dpi)
    assert fit.module_px == module_px
    assert fit.module_mm == pytest.approx(px_to_mm(module_px, dpi))
    assert fit.size_px == module_px * 37 and not fit.below_recommended
    assert fit.module_mm >= QR_MODULE_WARN_MM


def test_module_size_boundaries():
    s = make_symbol(BASE, "FIA01", "9875513-04158")  # 37 modules
    def area_for(module_px):  # area exactly module_px * 37 pixels at 300 DPI
        return px_to_mm(module_px * 37, 300)
    ok = fit_symbol(s, 0, 0, area_for(6), 300)           # 0.508 mm
    assert ok.module_px == 6 and not ok.below_recommended
    warn = fit_symbol(s, 0, 0, area_for(5), 300)         # 0.423 mm: allowed, warning
    assert warn.module_px == 5 and warn.below_recommended
    assert QR_MODULE_MIN_MM <= warn.module_mm < QR_MODULE_WARN_MM
    with pytest.raises(QrTooDenseError):                 # 0.339 mm: refused
        fit_symbol(s, 0, 0, area_for(4), 300)
    with pytest.raises(QrTooDenseError):                 # not even one pixel per module
        fit_symbol(s, 0, 0, 1.0, 300)


def test_symbol_is_centred_and_pixel_aligned():
    s = make_symbol(BASE, "FIA01", "9875513-04158")
    fit = fit_symbol(s, 3.0, 11.0, 32.0, 300)   # area 378 px, symbol 370 px
    assert (fit.x_px, fit.y_px) == (35 + 4, 130 + 4)


@pytest.mark.parametrize("base", [
    "", "ftp://x", "http://", "http://user:pw@host", "http://host/?q=1", "http://host/#f",
    "http://host:0", "http://host:99999", "http://ho st", "http://host/a/../b", "localhost:8001",
    "http://" + "a" * 190 + ".com",  # over 200 characters
    None, 8001,
])
def test_invalid_base_url(base):
    with pytest.raises(InvalidRequestError):
        check_base_url(base)
    with pytest.raises(InvalidRequestError):
        make_symbol(base, "FIA01", "9875513-04158")


def test_base_url_normalized_and_loopback():
    assert check_base_url("HTTP://localhost:8001/") == "http://localhost:8001"
    for b in ("http://localhost:8001", "http://127.0.0.1:8001", "http://[::1]:8001", "http://LOCALHOST"):
        assert is_loopback(check_base_url(b))
    for b in ("http://192.168.1.10:8001", "https://labels.example.com"):
        assert not is_loopback(check_base_url(b))


@pytest.mark.parametrize("ptype, sn", [("FIA01", ""), ("FIA 01", "1"), ("FIA01", "a/b"), ("F" * 65, "1")])
def test_invalid_identifiers(ptype, sn):
    with pytest.raises(InvalidRequestError):
        make_symbol(BASE, ptype, sn)
