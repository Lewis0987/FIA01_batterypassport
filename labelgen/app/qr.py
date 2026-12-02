"""QR Code for a label: URL, module matrix and pixel-aligned size.

The URL rule, ECC level and quiet zone come unchanged from tools/gen_qr.py
(build_product_url, validate_base_url, make_qr, QR_BORDER). gen_qr.generate() is not used,
so nothing is written to output/qr/. The QR points to the V2 product page
{BASE_URL}/{ProductType}/{ProductSN}, never to the label generator.

Module size: the QR area is converted to pixels at the output DPI and every module gets the
same whole number of pixels (floor), so the symbol is sharp; the symbol is centred in the area.
Module size < QR_MODULE_MIN_MM is refused; < QR_MODULE_WARN_MM gives a warning.
"""

import ipaddress
from dataclasses import dataclass
from urllib.parse import urlsplit

from tools import gen_qr

from .config import MAX_BASE_URL_LENGTH, QR_MODULE_MIN_MM, QR_MODULE_WARN_MM
from .errors import InvalidRequestError, QrTooDenseError
from .units import check_dpi, mm_to_px, px_to_mm


def check_base_url(value: object) -> str:
    """Validate a BASE_URL with the gen_qr rules plus a length limit; returns the normalized URL."""
    if not isinstance(value, str) or not value:
        raise InvalidRequestError("BASE_URL is empty")
    if len(value) > MAX_BASE_URL_LENGTH:
        raise InvalidRequestError(f"BASE_URL must be at most {MAX_BASE_URL_LENGTH} characters")
    try:
        return gen_qr.validate_base_url(value)
    except gen_qr.QrInputError as exc:
        raise InvalidRequestError(f"invalid BASE_URL: {exc}") from None


def is_loopback(base_url: str) -> bool:
    host = urlsplit(base_url).hostname or ""
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass(frozen=True)
class QrSymbol:
    url: str
    version: int
    error: str
    border: int
    matrix: tuple[tuple[bool, ...], ...]  # includes the quiet zone; True = dark

    @property
    def modules(self) -> int:
        return len(self.matrix)


@dataclass(frozen=True)
class QrFit:
    module_px: int
    module_mm: float
    size_px: int
    x_px: int
    y_px: int
    below_recommended: bool


def make_symbol(base_url: str, product_type: str, product_sn: str) -> QrSymbol:
    base = check_base_url(base_url)
    try:
        url = gen_qr.build_product_url(base, product_type, product_sn)
    except gen_qr.QrInputError as exc:
        raise InvalidRequestError(str(exc)) from None
    qr = gen_qr.make_qr(url)
    matrix = tuple(tuple(bool(v) for v in row) for row in qr.matrix_iter(border=gen_qr.QR_BORDER))
    return QrSymbol(url=url, version=qr.version, error=qr.error, border=gen_qr.QR_BORDER, matrix=matrix)


def fit_symbol(symbol: QrSymbol, area_x_mm: float, area_y_mm: float, area_mm: float, dpi: int) -> QrFit:
    """Place the symbol in a square area with whole-pixel modules."""
    check_dpi(dpi)
    area_px = mm_to_px(area_mm, dpi)
    module_px = area_px // symbol.modules
    module_mm = px_to_mm(module_px, dpi)
    if module_px < 1 or module_mm < QR_MODULE_MIN_MM - 1e-9:
        raise QrTooDenseError(
            f"QR module would be {module_mm:.3f} mm ({symbol.modules} modules in {area_mm} mm at {dpi} DPI); "
            f"minimum is {QR_MODULE_MIN_MM} mm")
    size_px = module_px * symbol.modules
    offset = (area_px - size_px) // 2
    return QrFit(
        module_px=module_px,
        module_mm=module_mm,
        size_px=size_px,
        x_px=mm_to_px(area_x_mm, dpi) + offset,
        y_px=mm_to_px(area_y_mm, dpi) + offset,
        below_recommended=module_mm < QR_MODULE_WARN_MM - 1e-9,
    )
