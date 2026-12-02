"""LabelLayout: the single, format-independent description of one label.

C1 renderers (PNG, SVG, PDF) will only draw what a LabelLayout contains; they never measure,
wrap or move anything themselves. The preview and every download format therefore come from the
same layout object (same data snapshot SHA256, same positions, same QR matrix).

Coordinates are millimetres from the top-left corner. Text lines carry their pen position
(x, baseline). Line slots are `line_height` x size high and the baseline sits LINE_BASELINE x size
below the slot top; validate() checks the real ink box of every line against its element box.

build_layout() is fail-closed: on any problem it raises (LayoutOverflowError, MissingGlyphError,
QrTooDenseError, ProductNotFoundError, InvalidRequestError, ...) and returns nothing.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from . import fields as fieldmod
from . import i18n
from .config import DEFAULT_DPI, MAX_OUTPUT_PIXELS
from .data import DataSnapshot
from .errors import InvalidRequestError, LayoutOverflowError, MissingGlyphError
from .fonts import LabelFont
from .geometry import Box
from .qr import check_base_url, fit_symbol, is_loopback, make_symbol
from .templates import TEMPLATE_B, FieldRegion, SlotSpec, Template
from .textfit import fit_single_line, size_steps, wrap
from .units import check_dpi, mm_to_px, px_to_mm

LINE_BASELINE = 1.02  # baseline position inside a line slot, x font size (from the slot top)
ND = 4                # decimals kept for mm values (deterministic output)

W_QR_LOOPBACK = "QR_BASE_URL_LOOPBACK"
W_QR_MODULE_SMALL = "QR_MODULE_BELOW_RECOMMENDED"
W_FONT_REDUCED = "FONT_SIZE_REDUCED"


@dataclass(frozen=True)
class TextLine:
    text: str
    x: float          # pen x (mm)
    baseline: float   # baseline y (mm)
    width: float      # advance width (mm)


@dataclass(frozen=True)
class TextElement:
    role: str
    box: Box
    size: float
    weight: str
    align: str
    color: str
    lines: tuple[TextLine, ...]
    fixed: bool       # part of the fixed content (brand, identification, DEMO band)

    @property
    def text(self) -> str:
        return "\n".join(l.text for l in self.lines)


@dataclass(frozen=True)
class RectElement:
    role: str
    box: Box
    fill: str
    fixed: bool = True


@dataclass(frozen=True)
class QrElement:
    role: str
    area: Box                 # reserved square area of the template
    box: Box                  # actual symbol incl. quiet zone, pixel aligned at `dpi`
    x_px: int
    y_px: int
    size_px: int
    module_px: int
    module_mm: float
    url: str
    version: int
    error: str
    border: int
    matrix: tuple[tuple[bool, ...], ...]
    fixed: bool = True


@dataclass(frozen=True)
class FieldPlacement:
    key: str
    state: str
    text: str
    region: str
    label: TextElement
    value: TextElement


@dataclass(frozen=True)
class LabelWarning:
    code: str
    message: str


@dataclass(frozen=True)
class LabelLayout:
    template_id: str
    width_mm: float
    height_mm: float
    dpi: int
    width_px: int
    height_px: int
    lang: str
    product_type: str
    product_sn: str
    is_mock_data: bool
    data_sha256: str
    base_url: str
    font_family: str
    font_sha256: str
    show_na: bool
    selected_fields: tuple[str, ...]
    omitted_fields: tuple[str, ...]     # selected but N/A and show_na=False
    field_size: float
    elements: tuple = field(default=())  # paint order
    fields: tuple[FieldPlacement, ...] = ()
    warnings: tuple[LabelWarning, ...] = ()

    @property
    def qr(self) -> QrElement:
        return next(e for e in self.elements if isinstance(e, QrElement))

    def element(self, role: str):
        return next(e for e in self.elements if e.role == role)

    def describe(self) -> list[str]:
        """Human readable coordinate listing (used for evidence and debugging)."""
        out = [f"template {self.template_id} {self.width_mm}x{self.height_mm} mm, {self.dpi} DPI "
               f"= {self.width_px}x{self.height_px} px, lang {self.lang}, "
               f"{self.product_type}/{self.product_sn}, mock={self.is_mock_data}, field size {self.field_size} mm"]
        for e in self.elements:
            b = e.box
            head = f"{e.role:<22} x={b.x:7.3f} y={b.y:7.3f} w={b.w:7.3f} h={b.h:7.3f}"
            if isinstance(e, TextElement):
                out.append(f"{head}  {e.weight} {e.size}mm {e.align} {e.color}  " +
                           " | ".join(f"[{l.text}] base={l.baseline:.3f} w={l.width:.3f}" for l in e.lines))
            elif isinstance(e, QrElement):
                out.append(f"{head}  px=({e.x_px},{e.y_px}) size={e.size_px}px module={e.module_px}px"
                           f"={e.module_mm:.4f}mm v{e.version}-{e.error} modules={len(e.matrix)} url={e.url}")
            else:
                out.append(f"{head}  fill={e.fill}")
        for w in self.warnings:
            out.append(f"warning {w.code}: {w.message}")
        if self.omitted_fields:
            out.append(f"omitted (N/A, show_na=False): {', '.join(self.omitted_fields)}")
        return out


# ---------------------------------------------------------------------------------------------

def _r(v: float) -> float:
    return round(v, ND)


def _line_x(box: Box, width: float, align: str) -> float:
    if align == "right":
        return box.right - width
    if align == "center":
        return box.x + (box.w - width) / 2
    return box.x


def _single_line(font: LabelFont, tpl: Template, role: str, spec: SlotSpec, text: str,
                 color: str = "black", fixed: bool = True) -> TextElement:
    size = fit_single_line(font, text, spec.box.w, spec.size, spec.min_size, spec.weight)
    if size is None:
        raise LayoutOverflowError([{
            "element": role, "reason": "does not fit on one line at the minimum font size",
            "text": text, "min_size_mm": spec.min_size,
            "width_at_min_mm": _r(font.extent_mm(text, spec.min_size, spec.weight)), "available_mm": spec.box.w}])
    width = font.width_mm(text, size, spec.weight)
    left = _line_x(spec.box, font.extent_mm(text, size, spec.weight), spec.align)
    slot_h = size * tpl.line_height
    if slot_h > spec.box.h + 1e-9:
        raise LayoutOverflowError([{"element": role, "reason": "slot is lower than one text line"}])
    top = spec.box.y + (spec.box.h - slot_h) / 2
    line = TextLine(text, _r(_pen_x(font, text, size, spec.weight, left)), _r(top + LINE_BASELINE * size), _r(width))
    return TextElement(role, spec.box, size, spec.weight, spec.align, color, (line,), fixed)



def _pen_x(font: LabelFont, text: str, size: float, weight: str, left: float) -> float:
    """Pen position so that the ink never starts left of `left` (glyphs with a negative left bearing)."""
    return left - min(0.0, font.ink_mm(text, size, weight)[0]) if text else left


def _block(font: LabelFont, role: str, box_x: float, top: float, width: float, size: float, weight: str,
           lines: tuple[str, ...], widths: list[float], line_height: float) -> TextElement:
    lh = line_height * size
    tl = tuple(TextLine(t, _r(_pen_x(font, t, size, weight, box_x)), _r(top + i * lh + LINE_BASELINE * size), _r(w))
               for i, (t, w) in enumerate(zip(lines, widths)))
    return TextElement(role, Box(box_x, top, width, len(lines) * lh).rounded(ND), size, weight, "left",
                       "black", tl, False)


def _place_fields(font: LabelFont, tpl: Template, resolved, strings, size: float):
    """Try to place every field at one font size. Returns (placements, None) or (None, problem)."""
    placements: list[FieldPlacement] = []
    lh = tpl.line_height * size
    region_index = 0
    cursor = tpl.regions[0].box.y
    for f in resolved:
        name = strings[f.key]
        while True:
            if region_index >= len(tpl.regions):
                return None, {"element": f"field:{f.key}", "reason": "no space left in the field regions"}
            region: FieldRegion = tpl.regions[region_index]
            name_lines = wrap(font, name, region.label_w, size, "Regular", tpl.label_max_lines)
            value_lines = wrap(font, f.text, region.value_w, size, "Bold", tpl.value_max_lines)
            fits_width = name_lines is not None and value_lines is not None
            if fits_width:
                height = max(len(name_lines), len(value_lines)) * lh
                if cursor + height <= region.box.bottom + 1e-9:
                    break
            # move to the next (wider) region; fields keep their order
            region_index += 1
            if region_index < len(tpl.regions):
                cursor = tpl.regions[region_index].box.y
            elif not fits_width:
                return None, {"element": f"field:{f.key}", "reason":
                              "value or field name cannot be wrapped into the allowed lines "
                              "(a segment without a break point is too wide, or too many lines)",
                              "text": f.text}
        label_el = _block(font, f"field_label:{f.key}", region.box.x, cursor, region.label_w, size, "Regular",
                          name_lines, [font.width_mm(t, size, "Regular") for t in name_lines], tpl.line_height)
        value_el = _block(font, f"field_value:{f.key}", region.value_x, cursor, region.value_w, size, "Bold",
                          value_lines, [font.width_mm(t, size, "Bold") for t in value_lines], tpl.line_height)
        placements.append(FieldPlacement(f.key, f.state, f.text, region.name, label_el, value_el))
        cursor += max(len(name_lines), len(value_lines)) * lh + tpl.row_gap
    return placements, None


def _check_glyphs(font: LabelFont, texts: Mapping[str, str]) -> None:
    missing = {k: m for k, v in texts.items() if (m := font.missing(v))}
    if missing:
        raise MissingGlyphError(missing)


def validate(layout: LabelLayout, font: LabelFont, tpl: Template) -> None:
    """Geometry self-check: inside the safe area, no overlaps, ink inside the element boxes."""
    problems = []
    safe = tpl.safe_area
    content = [e for e in layout.elements if e.role != "background"]
    for e in content:
        if not e.box.inside(safe):
            problems.append({"element": e.role, "reason": "outside the safe area"})
        if isinstance(e, TextElement):
            if e.size < tpl.field_min_size - 1e-9:
                problems.append({"element": e.role, "reason": "font smaller than the minimum"})
            for line in e.lines:
                x0, y0, x1, y1 = font.ink_mm(line.text, e.size, e.weight)
                ink = Box(line.x + min(0.0, x0), line.baseline + y0,
                          max(x1, line.width) - min(0.0, x0), y1 - y0)
                if not ink.inside(e.box, tol=1e-4):  # positions are rounded to 4 decimals
                    problems.append({"element": e.role, "reason": "text ink outside its box", "text": line.text})
    if not layout.qr.box.inside(layout.qr.area, tol=px_to_mm(1, layout.dpi)):
        problems.append({"element": "qr", "reason": "QR symbol outside its area"})
    boxes = [(e.role, e.box) for e in content if e.role not in ("band_text",)]
    for i, (ra, a) in enumerate(boxes):
        for rb, b in boxes[i + 1:]:
            if a.overlaps(b):
                problems.append({"element": f"{ra} / {rb}", "reason": "elements overlap"})
    band, band_text = layout.element("demo_band"), layout.element("band_text")
    if not band_text.box.inside(band.box):
        problems.append({"element": "band_text", "reason": "outside the DEMO band"})
    if problems:
        raise LayoutOverflowError(problems)


def build_layout(snapshot: DataSnapshot, product_type: str, product_sn: str, *, font: LabelFont,
                 template: Template = TEMPLATE_B, dpi: int = DEFAULT_DPI, lang: str = "en",
                 base_url: str, fields: Sequence[str] | None = None, show_na: bool = False,
                 overrides: Mapping[str, object] | None = None) -> LabelLayout:
    tpl = template
    dpi = check_dpi(dpi)
    strings = i18n.strings(lang)
    if type(show_na) is not bool:
        raise InvalidRequestError("show_na must be true or false")
    base = check_base_url(base_url)
    if fields is None:  # C1-AC: each template has its own default fields (B keeps DEFAULT_FIELDS)
        if tpl.id not in fieldmod.DEFAULT_FIELDS_BY_TEMPLATE:
            raise InvalidRequestError(f"no default fields for template {tpl.id!r}")
        fields = fieldmod.DEFAULT_FIELDS_BY_TEMPLATE[tpl.id]
    selected = fieldmod.check_selection(fields)
    width_px, height_px = mm_to_px(tpl.width_mm, dpi), mm_to_px(tpl.height_mm, dpi)
    if width_px * height_px > MAX_OUTPUT_PIXELS:
        raise InvalidRequestError(f"label would have more than {MAX_OUTPUT_PIXELS} pixels")

    label = snapshot.get(product_type, product_sn)  # InvalidRequestError / ProductNotFoundError
    fixed = fieldmod.fixed_values(label)
    resolved, omitted = fieldmod.resolve(label, selected, strings, show_na, overrides)
    band = i18n.band_text(lang, label.is_mock_data)

    texts = {"brand": strings["brand"], "subtitle": strings["subtitle"],
             "product_type_label": strings["product_type"], "product_type": fixed["product_type"],
             "product_sn_label": strings["product_sn"], "product_sn": fixed["product_sn"], "band_text": band}
    for f in resolved:
        texts[f"field_label:{f.key}"] = strings[f.key]
        texts[f"field_value:{f.key}"] = f.text
    _check_glyphs(font, texts)

    warnings: list[LabelWarning] = []
    elements: list = [RectElement("background", tpl.canvas, "white")]
    elements.append(_single_line(font, tpl, "brand", tpl.brand, texts["brand"]))
    elements.append(_single_line(font, tpl, "subtitle", tpl.subtitle, texts["subtitle"]))
    elements.append(RectElement("header_rule", tpl.header_rule, "black"))

    symbol = make_symbol(base, label.product_type, label.product_sn)
    q = tpl.qr_area
    fit = fit_symbol(symbol, q.x, q.y, q.w, dpi)
    elements.append(QrElement(
        "qr", q, Box(px_to_mm(fit.x_px, dpi), px_to_mm(fit.y_px, dpi),
                     px_to_mm(fit.size_px, dpi), px_to_mm(fit.size_px, dpi)).rounded(ND),
        fit.x_px, fit.y_px, fit.size_px, fit.module_px, round(fit.module_mm, 6),
        symbol.url, symbol.version, symbol.error, symbol.border, symbol.matrix))
    if is_loopback(base):
        warnings.append(LabelWarning(W_QR_LOOPBACK, f"BASE_URL {base} is a loopback address: "
                                     "other devices (phones) cannot open the QR link"))
    if fit.below_recommended:
        warnings.append(LabelWarning(W_QR_MODULE_SMALL, f"QR module {fit.module_mm:.3f} mm is below the "
                                     "recommended 0.5 mm"))

    elements.append(_single_line(font, tpl, "product_type_label", tpl.type_label, texts["product_type_label"]))
    elements.append(_single_line(font, tpl, "product_type", tpl.type_value, texts["product_type"]))
    elements.append(_single_line(font, tpl, "product_sn_label", tpl.sn_label, texts["product_sn_label"]))
    elements.append(_single_line(font, tpl, "product_sn", tpl.sn_value, texts["product_sn"]))
    for role, spec in (("product_type", tpl.type_value), ("product_sn", tpl.sn_value)):
        el = next(e for e in elements if e.role == role)
        if el.size < spec.size:
            warnings.append(LabelWarning(W_FONT_REDUCED, f"{role} printed at {el.size} mm (start {spec.size} mm)"))

    placements, problem = None, None
    used_size = None
    for size in size_steps(tpl.field_size, tpl.field_min_size):
        placements, problem = _place_fields(font, tpl, resolved, strings, size)
        if placements is not None:
            used_size = size
            break
    if placements is None:
        raise LayoutOverflowError([{**problem, "min_size_mm": tpl.field_min_size}])
    if used_size < tpl.field_size:
        warnings.append(LabelWarning(W_FONT_REDUCED, f"optional fields printed at {used_size} mm "
                                     f"(start {tpl.field_size} mm)"))
    for p in placements:
        elements.extend((p.label, p.value))

    elements.append(RectElement("demo_band", tpl.band, "black"))
    elements.append(_single_line(font, tpl, "band_text", tpl.band_text, band, color="white"))

    layout = LabelLayout(
        template_id=tpl.id, width_mm=tpl.width_mm, height_mm=tpl.height_mm, dpi=dpi,
        width_px=width_px, height_px=height_px, lang=lang,
        product_type=label.product_type, product_sn=label.product_sn, is_mock_data=label.is_mock_data,
        data_sha256=snapshot.sha256, base_url=base, font_family=font.family, font_sha256=font.sha256,
        show_na=show_na, selected_fields=selected, omitted_fields=omitted, field_size=used_size,
        elements=tuple(elements), fields=tuple(placements), warnings=tuple(warnings))
    validate(layout, font, tpl)
    return layout
