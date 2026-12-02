"""One entry point for the three output formats (C1-B, template B only).

render_label() first builds the C0 LabelLayout (which raises on any problem: product not found,
invalid request, missing glyph, QR too dense, Layout Overflow) and only then draws it, so a failed
layout never produces any output. Nothing is written to disk here; callers get bytes.
"""

from .data import DataSnapshot
from .fonts import LabelFont
from .layout import LabelLayout, build_layout
from .render_common import RenderError
from .render_pdf import render_pdf
from .render_png import render_png
from .render_svg import render_svg

FORMATS = ("png", "svg", "pdf")
MEDIA_TYPES = {"png": "image/png", "svg": "image/svg+xml", "pdf": "application/pdf"}


def render(layout: LabelLayout, font: LabelFont, fmt: str) -> bytes:
    if fmt == "png":
        return render_png(layout, font)
    if fmt == "pdf":
        return render_pdf(layout, font)
    if fmt == "svg":
        if font.family != layout.font_family or font.sha256 != layout.font_sha256:
            raise RenderError("font differs from the one used for the layout")
        return render_svg(layout)
    raise RenderError(f"format must be one of {FORMATS}")


def render_label(snapshot: DataSnapshot, product_type: str, product_sn: str, *, font: LabelFont, fmt: str,
                 **layout_kw) -> tuple[LabelLayout, bytes]:
    if fmt not in FORMATS:
        raise RenderError(f"format must be one of {FORMATS}")
    layout = build_layout(snapshot, product_type, product_sn, font=font, **layout_kw)
    return layout, render(layout, font, fmt)
