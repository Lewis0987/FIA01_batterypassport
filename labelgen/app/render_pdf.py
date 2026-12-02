"""PDF output (C1-B, optimized): one page with the label raster, lossless FlateDecode.

The PDF is written here directly (standard library only: zlib), because Pillow's PDF writer only
offers JPEG (lossy) for grayscale or uncompressed ASCIIHex for palette images.

- Image: the 8-bit grayscale raster from render_common.raster() (the same pixels as the PNG),
  /ColorSpace /DeviceGray, /BitsPerComponent 8, /Filter /FlateDecode (zlib level 9, no predictor),
  rows top to bottom as PDF expects. Decompressing the stream gives the raster bytes exactly.
- Page: MediaBox = [0 0 width_px*72/dpi height_px*72/dpi] points, i.e. exactly the raster, with no
  margin; the content stream "q W 0 0 H 0 0 cm /image Do Q" paints the image over the whole page
  (no offset, no other scaling). Both use the same number format as the earlier Pillow-written
  PDF (MediaBox: str(float); content stream: 6 decimals), so the values are identical.
- Structure: %PDF-1.4 header with a binary comment line, objects 1-5 (Catalog, Pages, Page,
  content stream, image), a classic xref table with exact byte offsets, trailer and startxref.
  Every stream has an exact /Length. No /Info dictionary, so the same layout gives the same bytes.
- C3-A multi-page: build_pdf_pages() writes one page per PdfPage with the same objects per page
  (page k = 1..n: Page 3k, content 3k+1, image 3k+2; Catalog 1, Pages 2), each page with its own
  MediaBox, so a one-page document is byte for byte the output of build_pdf(). pdf_page() compresses
  one raster (same zlib level) so batch code keeps only compressed pages, never all rasters at once.
  build_pdf() and render_pdf() are unchanged.
"""

import zlib
from dataclasses import dataclass

from .fonts import LabelFont
from .layout import LabelLayout
from .render_common import RenderError, raster

COMPRESSION_LEVEL = 9


def _num(v: float) -> bytes:
    """Content stream number: fixed 6 decimals (same form as Pillow's content stream)."""
    return b"%f" % v


def _real(v: float) -> bytes:
    """Dictionary number: Python str(float), the same form Pillow's PDF writer uses for MediaBox."""
    return str(v).encode("ascii")


def build_pdf(gray_bytes: bytes, width_px: int, height_px: int, dpi: int) -> bytes:
    if len(gray_bytes) != width_px * height_px:
        raise RenderError("raster size does not match the page")
    w_pt, h_pt = width_px * 72 / dpi, height_px * 72 / dpi
    data = zlib.compress(gray_bytes, COMPRESSION_LEVEL)
    content = b"q " + _num(w_pt) + b" 0 0 " + _num(h_pt) + b" 0 0 cm /image Do Q\n"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + _real(w_pt) + b" " + _real(h_pt) + b"] "
        b"/Resources << /ProcSet [/PDF /ImageB] /XObject << /image 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray "
        b"/BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n" % (width_px, height_px, len(data))
        + data + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def render_pdf(layout: LabelLayout, font: LabelFont) -> bytes:
    img = raster(layout, font)
    if img.mode != "L":
        raise RenderError("raster must be 8-bit grayscale")
    return build_pdf(img.tobytes(), img.width, img.height, layout.dpi)


# --- C3-A: multi-page PDF (new functions; build_pdf() / render_pdf() above are unchanged) -------------

@dataclass(frozen=True)
class PdfPage:
    """One page: the zlib-compressed 8-bit gray raster and its size; the page is exactly the raster."""
    data: bytes
    width_px: int
    height_px: int
    dpi: int


def pdf_page(gray_bytes: bytes, width_px: int, height_px: int, dpi: int) -> PdfPage:
    if len(gray_bytes) != width_px * height_px:
        raise RenderError("raster size does not match the page")
    return PdfPage(zlib.compress(gray_bytes, COMPRESSION_LEVEL), width_px, height_px, dpi)


def build_pdf_pages(pages) -> bytes:
    """One PDF with one page per PdfPage, in the given order (same objects per page as build_pdf())."""
    pages = list(pages)
    if not pages:
        raise RenderError("a PDF needs at least one page")
    if not all(isinstance(pg, PdfPage) for pg in pages):
        raise RenderError("pages must be PdfPage objects")
    kids = b" ".join(b"%d 0 R" % (3 * k) for k in range(1, len(pages) + 1))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [" + kids + b"] /Count %d >>" % len(pages),
    ]
    for k, pg in enumerate(pages, start=1):
        w_pt, h_pt = pg.width_px * 72 / pg.dpi, pg.height_px * 72 / pg.dpi
        content = b"q " + _num(w_pt) + b" 0 0 " + _num(h_pt) + b" 0 0 cm /image Do Q\n"
        objects += [
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + _real(w_pt) + b" " + _real(h_pt) + b"] "
            b"/Resources << /ProcSet [/PDF /ImageB] /XObject << /image %d 0 R >> >> /Contents %d 0 R >>"
            % (3 * k + 2, 3 * k + 1),
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
            b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray "
            b"/BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n" % (pg.width_px, pg.height_px, len(pg.data))
            + pg.data + b"\nendstream",
        ]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)
