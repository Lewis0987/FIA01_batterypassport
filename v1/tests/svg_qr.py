"""Test-only helper: rebuild the QR module matrix from a Segno SVG file.

This is NOT a general SVG renderer. It understands only the subset Segno
writes for a plain QR code:

    <svg width=W height=H ...>
      <path [transform="scale(k)"] d="M x y h n m dx dy h n ..."/>
    </svg>

Anything else (other elements, other path commands, other transforms)
raises UnsupportedSvgError so the test fails loudly instead of guessing.
"""

import re
import xml.etree.ElementTree as ET

from PIL import Image

SVG_NS = "{http://www.w3.org/2000/svg}"
_TOKEN_RE = re.compile(r"[A-Za-z]|-?[0-9]+(?:\.[0-9]+)?")
_SCALE_RE = re.compile(r"scale\(([0-9]+(?:\.[0-9]+)?)\)")
_SUPPORTED_COMMANDS = {"M", "m", "h"}


class UnsupportedSvgError(ValueError):
    pass


def parse_segno_svg(svg_bytes: bytes) -> list[list[bool]]:
    """Return the module matrix (including quiet zone) as rows of booleans."""
    root = ET.fromstring(svg_bytes)  # raises ParseError if not well-formed XML
    if root.tag != f"{SVG_NS}svg":
        raise UnsupportedSvgError(f"root element is {root.tag}, expected svg")

    children = list(root)
    if len(children) != 1 or children[0].tag != f"{SVG_NS}path":
        raise UnsupportedSvgError("expected exactly one <path> element")
    path = children[0]

    scale = 1.0
    transform = path.get("transform")
    if transform is not None:
        match = _SCALE_RE.fullmatch(transform.strip())
        if not match:
            raise UnsupportedSvgError(f"unsupported transform {transform!r}")
        scale = float(match.group(1))

    width = float(root.get("width"))
    height = float(root.get("height"))
    size_w, size_h = width / scale, height / scale
    if size_w != size_h or size_w != int(size_w):
        raise UnsupportedSvgError(f"unexpected symbol size {size_w} x {size_h}")
    size = int(size_w)

    tokens = _TOKEN_RE.findall(path.get("d", ""))
    if "".join(tokens) != re.sub(r"\s+", "", path.get("d", "")):
        raise UnsupportedSvgError("path data contains unexpected characters")

    matrix = [[False] * size for _ in range(size)]
    x = y = 0.0
    i = 0

    def number() -> float:
        nonlocal i
        if i >= len(tokens) or tokens[i].isalpha():
            raise UnsupportedSvgError("missing number in path data")
        value = float(tokens[i])
        i += 1
        return value

    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd not in _SUPPORTED_COMMANDS:
            raise UnsupportedSvgError(f"unsupported path command {cmd!r}")
        if cmd == "M":
            x, y = number(), number()
        elif cmd == "m":
            x, y = x + number(), y + number()
        else:  # "h": horizontal stroke of width 1 centred on y
            length = number()
            if length <= 0 or length != int(length) or x != int(x) or y - int(y) != 0.5:
                raise UnsupportedSvgError("stroke not aligned to the module grid")
            row = int(y)
            for col in range(int(x), int(x + length)):
                if not (0 <= row < size and 0 <= col < size):
                    raise UnsupportedSvgError("stroke outside the symbol area")
                matrix[row][col] = True
            x += length
    return matrix


def segno_matrix_with_border(qr, border: int) -> list[list[bool]]:
    inner = [[bool(v) for v in row] for row in qr.matrix]
    size = len(inner) + 2 * border
    blank = [False] * size
    rows = [list(blank) for _ in range(border)]
    rows += [[False] * border + row + [False] * border for row in inner]
    rows += [list(blank) for _ in range(border)]
    return rows


def matrix_to_image(matrix: list[list[bool]], scale: int = 10) -> Image.Image:
    size = len(matrix)
    img = Image.new("L", (size * scale, size * scale), 255)
    pixels = img.load()
    for r, row in enumerate(matrix):
        for c, dark in enumerate(row):
            if dark:
                for dy in range(scale):
                    for dx in range(scale):
                        pixels[c * scale + dx, r * scale + dy] = 0
    return img
