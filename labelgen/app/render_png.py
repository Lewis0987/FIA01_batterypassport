"""PNG output (C1-B): 8-bit grayscale, lossless, DPI stored in the pHYs chunk.

PNG stores resolution in pixels per metre (whole number), so 300 DPI is written as 11811 px/m
and reads back as about 299.9994 DPI; the pixel size itself is exact.
"""

import io

from .fonts import LabelFont
from .layout import LabelLayout
from .render_common import raster


def render_png(layout: LabelLayout, font: LabelFont) -> bytes:
    img = raster(layout, font)
    buf = io.BytesIO()
    img.save(buf, "PNG", dpi=(layout.dpi, layout.dpi))
    return buf.getvalue()
