"""Label templates (Demo sizes, not the formal label specification).

C0 defined template B (100 x 80 mm, accepted, unchanged). C1-AC adds template A (60 x 40 mm,
QR area 24 mm) and template C (50 x 100 mm, vertical, QR area 34 mm); their drawings are at the end
of this file. All coordinates are millimetres from the top-left corner of the label.

Template B (100 x 80 mm):

    y  2.0 ┌────────────────────────────────────────────────┐ safe area 2 mm
    y  2.5 │ ETICA (brand)                  subtitle (right)│ header, 6.0 mm
    y  9.2 │──────────────────────────────── rule 0.3 mm ───│
    y 11.0 │ ┌──────────┐  Product Type (label)             │ identification
           │ │          │  FIA01 (value, bold, 1 line)      │ x 38-97
           │ │ QR area  │  Product S/N (label)              │
           │ │ 32x32 mm │  9875513-04158 (value, bold)      │
    y 28.5 │ │          │  field region R1 (x 38-97)        │ optional fields
    y 43.0 │ └──────────┘                                   │
    y 45.0 │ field region R2 (x 3-97)                       │ optional fields
    y 69.5 │                                                │
    y 71.0 │█████ DEMO — NOT FOR PRODUCTION · Mock Data █████│ fixed band, 7 mm
    y 78.0 └────────────────────────────────────────────────┘
"""

from dataclasses import dataclass

from .config import LABEL_MM_MAX, LABEL_MM_MIN, MIN_FONT_MM
from .errors import ConfigError, InvalidRequestError
from .geometry import Box


@dataclass(frozen=True)
class FieldRegion:
    name: str
    box: Box
    label_w: float   # field-name column width
    gap: float       # space between the two columns

    @property
    def value_x(self) -> float:
        return self.box.x + self.label_w + self.gap

    @property
    def value_w(self) -> float:
        return self.box.w - self.label_w - self.gap


@dataclass(frozen=True)
class SlotSpec:
    """A single-line text slot. The size may shrink from `size` down to `min_size`."""

    box: Box
    size: float
    min_size: float
    weight: str
    align: str = "left"


@dataclass(frozen=True)
class Template:
    id: str
    width_mm: float
    height_mm: float
    safe_margin_mm: float
    brand: SlotSpec
    subtitle: SlotSpec
    header_rule: Box
    qr_area: Box                 # square
    type_label: SlotSpec
    type_value: SlotSpec
    sn_label: SlotSpec
    sn_value: SlotSpec
    regions: tuple[FieldRegion, ...]
    field_size: float            # start size for optional field rows
    field_min_size: float
    line_height: float           # x font size
    row_gap: float               # mm between field rows
    label_max_lines: int
    value_max_lines: int
    band: Box
    band_text: SlotSpec

    @property
    def canvas(self) -> Box:
        return Box(0, 0, self.width_mm, self.height_mm)

    @property
    def safe_area(self) -> Box:
        m = self.safe_margin_mm
        return Box(m, m, self.width_mm - 2 * m, self.height_mm - 2 * m)

    def check(self) -> "Template":
        if not (LABEL_MM_MIN <= self.width_mm <= LABEL_MM_MAX and LABEL_MM_MIN <= self.height_mm <= LABEL_MM_MAX):
            raise ConfigError(f"template {self.id}: size must be {LABEL_MM_MIN}-{LABEL_MM_MAX} mm")
        if self.qr_area.w != self.qr_area.h:
            raise ConfigError(f"template {self.id}: QR area must be square")
        slots = (self.brand, self.subtitle, self.type_label, self.type_value, self.sn_label,
                 self.sn_value, self.band_text)
        if min([s.min_size for s in slots] + [self.field_min_size]) < MIN_FONT_MM:
            raise ConfigError(f"template {self.id}: font sizes must be at least {MIN_FONT_MM} mm")
        boxes = [s.box for s in slots if s is not self.band_text] + [
            self.header_rule, self.qr_area, self.band] + [r.box for r in self.regions]
        if not all(b.inside(self.safe_area) for b in boxes):
            raise ConfigError(f"template {self.id}: every area must be inside the safe area")
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if a.overlaps(b):
                    raise ConfigError(f"template {self.id}: areas {a} and {b} overlap")
        if not self.band_text.box.inside(self.band):
            raise ConfigError(f"template {self.id}: band text must be inside the band")
        return self


_ID_X, _ID_W = 38.0, 59.0

TEMPLATE_B = Template(
    id="B",
    width_mm=100.0,
    height_mm=80.0,
    safe_margin_mm=2.0,
    brand=SlotSpec(Box(3.0, 2.5, 40.0, 6.0), 4.2, 4.2, "Bold"),
    subtitle=SlotSpec(Box(45.0, 2.5, 52.0, 6.0), 2.6, 2.6, "Regular", "right"),
    header_rule=Box(3.0, 9.2, 94.0, 0.3),
    qr_area=Box(3.0, 11.0, 32.0, 32.0),
    type_label=SlotSpec(Box(_ID_X, 11.0, _ID_W, 3.0), 2.2, 2.2, "Regular"),
    type_value=SlotSpec(Box(_ID_X, 14.0, _ID_W, 6.6), 5.0, 2.0, "Bold"),
    sn_label=SlotSpec(Box(_ID_X, 20.8, _ID_W, 3.0), 2.2, 2.2, "Regular"),
    sn_value=SlotSpec(Box(_ID_X, 23.8, _ID_W, 4.5), 3.4, 2.0, "Bold"),
    regions=(
        FieldRegion("R1", Box(_ID_X, 28.5, _ID_W, 14.5), label_w=19.0, gap=1.0),
        FieldRegion("R2", Box(3.0, 45.0, 94.0, 24.5), label_w=25.0, gap=1.0),
    ),
    field_size=2.6,
    field_min_size=MIN_FONT_MM,
    line_height=1.3,
    row_gap=0.6,
    label_max_lines=2,
    value_max_lines=3,
    band=Box(2.0, 71.0, 96.0, 7.0),
    band_text=SlotSpec(Box(3.0, 71.5, 94.0, 6.0), 3.0, 2.0, "Bold", "center"),
).check()

# --- C1-AC -------------------------------------------------------------------------------------
#
# Template A (60 x 40 mm, safe area 2 mm):
#
#   y  2.3 ETICA (3.2 Bold)                 subtitle (2.0, right)
#   y  6.8 ─────────────────────────────── rule 0.2 mm
#   y  7.5 ┌────────┐ Product Type (label 2.0)
#          │ QR     │ FIA01 (3.0 Bold -> 2.0)
#          │ 24x24  │ Product S/N (label 2.0)
#          │        │ 9875513-04158 (2.6 Bold -> 2.0)
#   y 20.3 │        │ field region R1 x 28-57.5 (name 14.2 + 0.6 + value 14.7), 2.2 -> 2.0 mm
#   y 31.5 └────────┘
#   y 32.4 ████ DEMO — NOT FOR PRODUCTION · Mock Data ████ (2.6 Bold -> 2.0)
#   y 38.0
TEMPLATE_A = Template(
    id="A",
    width_mm=60.0,
    height_mm=40.0,
    safe_margin_mm=2.0,
    brand=SlotSpec(Box(2.5, 2.3, 18.0, 4.2), 3.2, 3.2, "Bold"),
    subtitle=SlotSpec(Box(21.0, 2.3, 36.5, 4.2), 2.0, 2.0, "Regular", "right"),
    header_rule=Box(2.5, 6.8, 55.0, 0.2),
    qr_area=Box(2.5, 7.5, 24.0, 24.0),
    type_label=SlotSpec(Box(28.0, 7.5, 29.5, 2.6), 2.0, 2.0, "Regular"),
    type_value=SlotSpec(Box(28.0, 10.1, 29.5, 4.0), 3.0, 2.0, "Bold"),
    sn_label=SlotSpec(Box(28.0, 14.1, 29.5, 2.6), 2.0, 2.0, "Regular"),
    sn_value=SlotSpec(Box(28.0, 16.7, 29.5, 3.4), 2.6, 2.0, "Bold"),
    regions=(FieldRegion("R1", Box(28.0, 20.3, 29.5, 11.9), label_w=14.2, gap=0.6),),
    field_size=2.2,
    field_min_size=MIN_FONT_MM,
    line_height=1.3,
    row_gap=0.4,
    label_max_lines=2,
    value_max_lines=3,
    band=Box(2.0, 32.4, 56.0, 5.6),
    band_text=SlotSpec(Box(2.5, 32.7, 55.0, 5.0), 2.6, 2.0, "Bold", "center"),
).check()

# Template C (50 x 100 mm, vertical, safe area 2 mm):
#
#   y  2.5 ETICA (3.6 Bold)        subtitle (2.2 -> 2.0, right)
#   y  8.0 ─────────────────────── rule 0.3 mm
#   y  9.0      ┌──────────┐
#               │ QR 34x34 │ (x 8-42, centred)
#   y 43.0      └──────────┘
#   y 43.6 Product Type (label 2.2)
#   y 46.5 FIA01 (4.6 Bold -> 2.0)
#   y 52.5 Product S/N (label 2.2)
#   y 55.4 9875513-04158 (3.4 Bold -> 2.0)
#   y 60.4 field region R1 x 2.5-47.5 (name 13.7 + 0.6 + value 30.7), 2.6 -> 2.0 mm, value up to 4 lines
#   y 91.0
#   y 91.5 ██ DEMO — NOT FOR PRODUCTION · Mock Data ██ (3.0 Bold -> 2.0)
#   y 98.0
TEMPLATE_C = Template(
    id="C",
    width_mm=50.0,
    height_mm=100.0,
    safe_margin_mm=2.0,
    brand=SlotSpec(Box(3.0, 2.5, 19.0, 5.0), 3.6, 3.6, "Bold"),
    subtitle=SlotSpec(Box(23.0, 2.5, 24.0, 5.0), 2.2, 2.0, "Regular", "right"),
    header_rule=Box(3.0, 8.0, 44.0, 0.3),
    qr_area=Box(8.0, 9.0, 34.0, 34.0),
    type_label=SlotSpec(Box(3.0, 43.6, 44.0, 2.9), 2.2, 2.2, "Regular"),
    type_value=SlotSpec(Box(3.0, 46.5, 44.0, 6.0), 4.6, 2.0, "Bold"),
    sn_label=SlotSpec(Box(3.0, 52.5, 44.0, 2.9), 2.2, 2.2, "Regular"),
    sn_value=SlotSpec(Box(3.0, 55.4, 44.0, 4.5), 3.4, 2.0, "Bold"),
    regions=(FieldRegion("R1", Box(2.5, 60.4, 45.0, 30.6), label_w=13.7, gap=0.6),),
    field_size=2.6,
    field_min_size=MIN_FONT_MM,
    line_height=1.3,
    row_gap=0.4,
    label_max_lines=2,
    value_max_lines=4,
    band=Box(2.0, 91.5, 46.0, 6.5),
    band_text=SlotSpec(Box(2.5, 91.8, 45.0, 5.9), 3.0, 2.0, "Bold", "center"),
).check()

TEMPLATES = {"A": TEMPLATE_A, "B": TEMPLATE_B, "C": TEMPLATE_C}


def get_template(template_id: object) -> Template:
    if template_id not in TEMPLATES:
        raise InvalidRequestError(f"template must be one of {sorted(TEMPLATES)}")
    return TEMPLATES[template_id]
