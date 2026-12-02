"""Line breaking and font-size fitting. Nothing is ever truncated here.

Break opportunities (Demo rule):
- after a space (the space is dropped at the end of the line; it is the only character that can
  be dropped, because the line break takes its place),
- after the separators  - / _ . , ; : ) ] }  and the full-width punctuation  ） 、 ， 。 ； ：,
- before and after a wide (East Asian W/F) character, so Chinese text can break between characters,
  except that closing punctuation never starts a line and opening brackets never end a line
  (simple kinsoku rule: NO_LINE_START / NO_LINE_END).
A segment without a break opportunity (e.g. a long code) is never split inside: if it is wider
than the line, the text does not fit (the caller reports Layout Overflow).
"""

import unicodedata

from .fonts import LabelFont

BREAK_AFTER = frozenset(" -/_.,;:)]}）、，。；：")
NO_LINE_START = frozenset(")]}）」』、，。；：！？.,;:!?")
NO_LINE_END = frozenset("([{（「『")


def _wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in ("W", "F")


def split_units(text: str) -> list[str]:
    """Split text into units; a line may break after any unit."""
    units: list[str] = []
    cur = ""
    for i, ch in enumerate(text):
        cur += ch
        nxt = text[i + 1] if i + 1 < len(text) else ""
        breakable = ch in BREAK_AFTER or _wide(ch) or (nxt and _wide(nxt))
        if breakable and nxt not in NO_LINE_START and ch not in NO_LINE_END:
            units.append(cur)
            cur = ""
    if cur:
        units.append(cur)
    return units


def wrap(font: LabelFont, text: str, width_mm: float, size_mm: float, weight: str,
         max_lines: int) -> tuple[str, ...] | None:
    """Greedy wrap. Returns the lines, or None if the text cannot fit (no truncation)."""
    lines: list[str] = []
    line = ""
    for unit in split_units(text):
        candidate = line + unit
        if font.extent_mm(candidate.rstrip(" "), size_mm, weight) <= width_mm:
            line = candidate
            continue
        if line == "":
            return None  # a single unit is wider than the line
        lines.append(line.rstrip(" "))
        line = unit
        if font.extent_mm(line.rstrip(" "), size_mm, weight) > width_mm:
            return None
    if line.rstrip(" ") or not lines:
        lines.append(line.rstrip(" "))
    if len(lines) > max_lines:
        return None
    return tuple(lines)


def size_steps(start_mm: float, min_mm: float) -> list[float]:
    """start, start-0.1, ... down to min (in exact tenths of a mm)."""
    start, low = round(start_mm * 10), round(min_mm * 10)
    return [s / 10 for s in range(start, low - 1, -1)]


def fit_single_line(font: LabelFont, text: str, width_mm: float, start_mm: float, min_mm: float,
                    weight: str) -> float | None:
    """Largest size (0.1 mm steps) at which `text` fits on one line, or None."""
    for size in size_steps(start_mm, min_mm):
        if font.extent_mm(text, size, weight) <= width_mm:
            return size
    return None
