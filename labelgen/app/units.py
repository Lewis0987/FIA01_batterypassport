"""mm / DPI / pixel / point conversion.

The layout is defined in millimetres. A renderer at a given DPI uses px = round(mm / 25.4 * dpi)
(round half up). PDF pages use points: pt = mm / 25.4 * 72.
"""

import math

from .config import ALLOWED_DPI
from .errors import InvalidRequestError

MM_PER_INCH = 25.4
PT_PER_INCH = 72


def check_dpi(dpi: object) -> int:
    if type(dpi) is not int or dpi not in ALLOWED_DPI:  # rejects bool, float, str
        raise InvalidRequestError(f"DPI must be one of {ALLOWED_DPI}")
    return dpi


def mm_to_px(mm: float, dpi: int) -> int:
    return math.floor(mm / MM_PER_INCH * dpi + 0.5)


def px_to_mm(px: int, dpi: int) -> float:
    return px * MM_PER_INCH / dpi


def mm_to_pt(mm: float) -> float:
    return mm / MM_PER_INCH * PT_PER_INCH
