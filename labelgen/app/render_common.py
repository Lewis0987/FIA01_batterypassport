"""Shared renderer code (C1-B).

Renderers only draw a finished LabelLayout (C0). They never read product data, never measure
text for layout decisions, never wrap, shrink or move anything: every line is drawn exactly as the
layout gives it (text, pen x, baseline, size, weight). A failed layout raises before any renderer
runs, so an incomplete label can never be produced.

raster() draws the layout into one 8-bit grayscale image ("L", 0 = black, 255 = white) at the
layout DPI. PNG and PDF are both made from this raster.

- Rectangles: edges converted with mm_to_px (round half up); at least 1 px.
- QR: the C0 matrix (quiet zone included) is enlarged by the whole number layout.qr.module_px
  with nearest-neighbour replication and pasted at (x_px, y_px): no interpolation, no fractional
  scaling, only the values 0 and 255.
- Text: the font file of the layout (checked by SHA256) at size_mm / 25.4 * dpi pixels, the same
  named instance (Regular / Bold), anchored at the baseline ("ls").
  Pillow's BASIC engine rounds every glyph advance to whole pixels at the output size, so a whole
  line drawn in one call would be wider or narrower than the width C0 measured (up to several px).
  Therefore every character is drawn at its own pen position x + width(text[:i]) taken from the
  same C0 measurement (1000 px/em, kerning included), i.e. the line keeps exactly the advance width
  of the layout. Lines, line breaks, sizes and baselines are not changed.
  After drawing, the real pixel ink box of every line is checked against its element box
  (1 px tolerance for rounding); if any line leaves its box the render is refused (RenderError).
"""

import math

from PIL import Image, ImageDraw, ImageFont

from .errors import LabelGenError
from .fonts import LabelFont
from .layout import LabelLayout, QrElement, RectElement, TextElement
from .units import mm_to_px

GRAY = {"black": 0, "white": 255}
INK_TOLERANCE_PX = 1


class RenderError(LabelGenError):
    """The layout cannot be drawn exactly as specified; nothing is output."""

    code = "RENDER_FAILED"


def check_font(layout: LabelLayout, font: LabelFont) -> None:
    if font.sha256 != layout.font_sha256:
        raise RenderError("font file differs from the one used for the layout (SHA256 mismatch)")


def rect_px(box, dpi: int) -> tuple[int, int, int, int]:
    """(x0, y0, x1, y1) with x1/y1 exclusive."""
    x0, y0 = mm_to_px(box.x, dpi), mm_to_px(box.y, dpi)
    x1, y1 = max(mm_to_px(box.right, dpi), x0 + 1), max(mm_to_px(box.bottom, dpi), y0 + 1)
    return x0, y0, x1, y1


class _FontCache:
    def __init__(self, font: LabelFont, dpi: int):
        self.font, self.dpi, self.cache = font, dpi, {}

    def get(self, size_mm: float, weight: str) -> ImageFont.FreeTypeFont:
        key = (size_mm, weight)
        if key not in self.cache:
            f = ImageFont.truetype(str(self.font.path), size_mm / 25.4 * self.dpi, index=self.font.index,
                                   layout_engine=ImageFont.Layout.BASIC)
            if self.font.variable:
                f.set_variation_by_name(weight)
            self.cache[key] = f
        return self.cache[key]


def qr_image(qr: QrElement) -> Image.Image:
    n = len(qr.matrix)
    small = Image.new("L", (n, n), 255)
    small.putdata([0 if dark else 255 for row in qr.matrix for dark in row])
    size = n * qr.module_px
    if size != qr.size_px:
        raise RenderError("QR size does not match the layout")
    return small.resize((size, size), Image.Resampling.NEAREST)


def raster(layout: LabelLayout, font: LabelFont) -> Image.Image:
    check_font(layout, font)
    dpi = layout.dpi
    img = Image.new("L", (layout.width_px, layout.height_px), 255)
    draw = ImageDraw.Draw(img)
    fonts = _FontCache(font, dpi)
    problems = []
    for e in layout.elements:
        if isinstance(e, RectElement):
            x0, y0, x1, y1 = rect_px(e.box, dpi)
            draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill=GRAY[e.fill])
        elif isinstance(e, QrElement):
            img.paste(qr_image(e), (e.x_px, e.y_px))
        elif isinstance(e, TextElement):
            f = fonts.get(e.size, e.weight)
            bx0, by0, bx1, by1 = (v * dpi / 25.4 for v in (e.box.x, e.box.y, e.box.right, e.box.bottom))
            for line in e.lines:
                base_y = line.baseline * dpi / 25.4
                ink = None
                for i, ch in enumerate(line.text):
                    if ch == " ":
                        continue
                    x_mm = line.x + font.width_mm(line.text[:i], e.size, e.weight)
                    xy = (x_mm * dpi / 25.4, base_y)
                    draw.text(xy, ch, font=f, fill=GRAY[e.color], anchor="ls")
                    b = draw.textbbox(xy, ch, font=f, anchor="ls")
                    ink = b if ink is None else (min(ink[0], b[0]), min(ink[1], b[1]), max(ink[2], b[2]), max(ink[3], b[3]))
                ix0, iy0, ix1, iy1 = ink
                t = INK_TOLERANCE_PX
                if ix0 < math.floor(bx0) - t or iy0 < math.floor(by0) - t or ix1 > math.ceil(bx1) + t or iy1 > math.ceil(by1) + t:
                    problems.append(f"{e.role}: [{line.text}] ink ({ix0},{iy0},{ix1},{iy1}) px outside box "
                                    f"({bx0:.1f},{by0:.1f},{bx1:.1f},{by1:.1f}) px")
        else:
            raise RenderError(f"unknown element {e!r}")
    if problems:
        raise RenderError("; ".join(problems))
    return img
