"""SVG output (C1-B): vector label in millimetres.

- <svg width="100mm" height="80mm" viewBox="0 0 100 80">: one user unit = 1 mm.
- Rectangles as <rect>; QR as one <path> of dark-module runs (horizontal runs, one row high) on the
  module grid of the layout (module size = module_px * 25.4 / dpi mm, origin = QR box), with
  shape-rendering="crispEdges"; the quiet zone is the white background around it.
- Text as <text> at the layout pen position and baseline, font-size in mm, font-weight 400/700,
  textLength = the measured advance width with lengthAdjust="spacingAndGlyphs", so every line keeps
  the width the layout reserved for it. The text is XML-escaped.
- No script, no style sheet, no links, no external resources and no embedded font: the text uses the
  font installed on the viewing system (font-family "Noto Sans TC", then sans-serif). The glyph shapes
  therefore depend on the viewer; the PNG / PDF raster is the reference. Browser rendering is verified
  in C5, not here.
"""

from xml.sax.saxutils import escape, quoteattr

from .layout import LabelLayout, QrElement, RectElement, TextElement
from .render_common import RenderError

FILL = {"black": "#000", "white": "#fff"}
WEIGHT = {"Regular": "400", "Bold": "700"}


def _n(v: float) -> str:
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def qr_path(qr: QrElement, dpi: int) -> str:
    m = qr.module_px * 25.4 / dpi
    x0, y0 = qr.x_px * 25.4 / dpi, qr.y_px * 25.4 / dpi
    parts = []
    for r, row in enumerate(qr.matrix):
        c = 0
        while c < len(row):
            if row[c]:
                start = c
                while c < len(row) and row[c]:
                    c += 1
                parts.append(f"M{_n(x0 + start * m)} {_n(y0 + r * m)}h{_n((c - start) * m)}v{_n(m)}h{_n(-(c - start) * m)}z")
            else:
                c += 1
    return "".join(parts)


def render_svg(layout: LabelLayout) -> bytes:
    family = quoteattr(f"'{layout.font_family}', sans-serif")
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(layout.width_mm)}mm" height="{_n(layout.height_mm)}mm" '
        f'viewBox="0 0 {_n(layout.width_mm)} {_n(layout.height_mm)}">',
    ]
    for e in layout.elements:
        if isinstance(e, RectElement):
            b = e.box
            out.append(f'<rect x="{_n(b.x)}" y="{_n(b.y)}" width="{_n(b.w)}" height="{_n(b.h)}" fill="{FILL[e.fill]}"/>')
        elif isinstance(e, QrElement):
            out.append(f'<path d="{qr_path(e, layout.dpi)}" fill="#000" shape-rendering="crispEdges"/>')
        elif isinstance(e, TextElement):
            for line in e.lines:
                out.append(
                    f'<text x="{_n(line.x)}" y="{_n(line.baseline)}" font-family={family} '
                    f'font-size="{_n(e.size)}" font-weight="{WEIGHT[e.weight]}" fill="{FILL[e.color]}" '
                    f'textLength="{_n(line.width)}" lengthAdjust="spacingAndGlyphs" xml:space="preserve">'
                    f'{escape(line.text)}</text>')
        else:
            raise RenderError(f"unknown element {e!r}")
    out.append("</svg>")
    return ("\n".join(out) + "\n").encode("utf-8")
