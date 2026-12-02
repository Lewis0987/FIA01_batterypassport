"""Font loading, glyph coverage and text measurement (C0).

One font file is used for every character (Latin, digits and Traditional Chinese together).
There is no fallback font: a missing font file raises FontUnavailableError and a character
that the font does not contain raises MissingGlyphError (checked against the font's cmap table),
so a label can never be printed with empty boxes or with a different font.

Measurements are made at a reference size of 1000 px per em and scaled to millimetres,
so the layout does not depend on the output DPI. Pillow's BASIC layout engine is used
explicitly (raqm is not installed; the BASIC engine is deterministic for CJK + Latin text).

Variable fonts (e.g. NotoSansTC-VF.ttf, whose default instance is "Thin") are set to the named
instances "Regular" and "Bold". A static font is used as-is for both weights.
"""

import hashlib
import struct
from pathlib import Path

from PIL import ImageFont

from .errors import FontUnavailableError

REF_SIZE = 1000
WEIGHTS = ("Regular", "Bold")


def _u16(b: bytes, o: int) -> int:
    return struct.unpack_from(">H", b, o)[0]


def _u32(b: bytes, o: int) -> int:
    return struct.unpack_from(">I", b, o)[0]


def read_cmap(data: bytes, index: int = 0) -> frozenset[int]:
    """Return the Unicode code points that map to a real glyph (not .notdef).

    Supports TrueType/OpenType files and TrueType collections (TTC), cmap formats 4 and 12,
    Unicode subtables only (platform 0, or platform 3 encodings 1 and 10).
    """
    try:
        offset = 0
        if data[:4] == b"ttcf":
            count = _u32(data, 8)
            if index >= count:
                raise FontUnavailableError(f"font collection has {count} fonts; index {index} is out of range")
            offset = _u32(data, 12 + 4 * index)
        elif index != 0:
            raise FontUnavailableError("font index > 0 is only valid for a font collection (.ttc)")
        num_tables = _u16(data, offset + 4)
        cmap = None
        for i in range(num_tables):
            rec = offset + 12 + 16 * i
            if data[rec:rec + 4] == b"cmap":
                cmap = _u32(data, rec + 8)
        if cmap is None:
            raise FontUnavailableError("font has no cmap table")
        points: set[int] = set()
        for i in range(_u16(data, cmap + 2)):
            rec = cmap + 4 + 8 * i
            platform, encoding, sub = _u16(data, rec), _u16(data, rec + 2), cmap + _u32(data, rec + 4)
            if not (platform == 0 or (platform == 3 and encoding in (1, 10))):
                continue
            fmt = _u16(data, sub)
            if fmt == 4:
                seg2 = _u16(data, sub + 6)
                ends, starts = sub + 14, sub + 16 + seg2
                deltas, ranges = starts + seg2, starts + 2 * seg2
                for s in range(seg2 // 2):
                    end, start = _u16(data, ends + 2 * s), _u16(data, starts + 2 * s)
                    delta, ro = _u16(data, deltas + 2 * s), _u16(data, ranges + 2 * s)
                    for c in range(start, end + 1):
                        if c == 0xFFFF:
                            continue
                        if ro == 0:
                            glyph = (c + delta) & 0xFFFF
                        else:
                            glyph = _u16(data, ranges + 2 * s + ro + 2 * (c - start))
                            if glyph:
                                glyph = (glyph + delta) & 0xFFFF
                        if glyph:
                            points.add(c)
            elif fmt == 12:
                for g in range(_u32(data, sub + 12)):
                    grp = sub + 16 + 12 * g
                    start, end, glyph = _u32(data, grp), _u32(data, grp + 4), _u32(data, grp + 8)
                    for c in range(start, end + 1):
                        if glyph + (c - start):
                            points.add(c)
        if not points:
            raise FontUnavailableError("font has no usable Unicode cmap subtable")
        return frozenset(points)
    except struct.error:
        raise FontUnavailableError("font file is damaged or not a TrueType/OpenType font") from None


class LabelFont:
    """A loaded font: coverage, metrics and measurement in millimetres."""

    def __init__(self, path: Path | str, index: int = 0):
        self.path = Path(path)
        if not self.path.is_file():
            raise FontUnavailableError(f"font file not found: {self.path}")
        data = self.path.read_bytes()
        self.sha256 = hashlib.sha256(data).hexdigest()
        self.index = index
        self.codepoints = read_cmap(data, index)
        self._fonts: dict[str, ImageFont.FreeTypeFont] = {}
        for weight in WEIGHTS:
            try:
                font = ImageFont.truetype(str(self.path), REF_SIZE, index=index,
                                          layout_engine=ImageFont.Layout.BASIC)
            except OSError as exc:
                raise FontUnavailableError(f"cannot load font {self.path}: {exc}") from None
            try:
                names = [n.decode() if isinstance(n, bytes) else n for n in font.get_variation_names()]
            except OSError:
                names = []  # static font
            if names:
                if weight not in names:
                    raise FontUnavailableError(f"variable font has no named instance {weight!r}")
                font.set_variation_by_name(weight)
            self._fonts[weight] = font
        self.variable = bool(names)
        self.family = self._fonts["Regular"].getname()[0]

    def missing(self, text: str) -> tuple[str, ...]:
        """Characters of `text` that the font cannot show (sorted, unique)."""
        return tuple(sorted({ch for ch in text if ord(ch) not in self.codepoints}))

    def width_mm(self, text: str, size_mm: float, weight: str = "Regular") -> float:
        """Advance width of one line of text."""
        return self._fonts[weight].getlength(text) / REF_SIZE * size_mm

    def extent_mm(self, text: str, size_mm: float, weight: str = "Regular") -> float:
        """Horizontal space a line really needs: the larger of the advance width and the ink box
        (some glyphs, e.g. '/', reach past their advance). Used for every fit decision."""
        if not text:
            return 0.0
        x0, _, x1, _ = self.ink_mm(text, size_mm, weight)
        return max(self.width_mm(text, size_mm, weight), x1) - min(0.0, x0)

    def ink_mm(self, text: str, size_mm: float, weight: str = "Regular") -> tuple[float, float, float, float]:
        """Ink box (left, top, right, bottom) relative to the pen origin on the baseline (y down)."""
        x0, y0, x1, y1 = self._fonts[weight].getbbox(text, anchor="ls")
        k = size_mm / REF_SIZE
        return (x0 * k, y0 * k, x1 * k, y1 * k)
