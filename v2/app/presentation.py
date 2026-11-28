"""V2 presentation layer: the 8-card view model for the label page (V2-B: values from the data file).

Display rules (V2 Demo):
- None (missing / not provided)   -> state "na",   shown as "N/A".
- Empty list (no items listed)    -> state "none", shown as "NONE".
- Anything else is data           -> state "value"; 0 / "0" / 0.0 are valid values.

All 22 fields are read from the Label (JSON data file); nothing is invented here.
UL keeps its data status "not_provided" in the model; V2 always shows it as N/A.
Value + unit pairs are shown as "value unit"; last_updated as "yyyy-mm-dd HH:MM (UTC+hh:mm)".
`overrides` exists only so tests can feed presentation fixtures (NONE, 0, lists);
the web route never passes it.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from .models import Label

STATE_VALUE = "value"
STATE_NA = "na"
STATE_NONE = "none"

# (card key, field keys) in display order.
CARD_LAYOUT: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("identification", ("product_type", "product_sn", "model", "part_number")),
    ("label", ("label_date", "label_version", "last_updated")),
    ("manufacturing", ("manufacturing_place", "manufacturing_date", "manufacturer")),
    ("specifications", ("voltage", "rated_capacity", "mass", "chemistry")),
    ("certification", ("ul_information", "other_certifications")),
    ("safety", ("safety_precautions", "extinguishing_agent", "hazardous_substances")),
    ("environmental", ("disposal_recycling", "collection_symbols")),
    ("documents", ("documents",)),
)

FIELD_KEYS: tuple[str, ...] = tuple(f for _, fields in CARD_LAYOUT for f in fields)

# Shown as the main (largest) value of the page, inside the Product Identification card.
PRIMARY_FIELD = "product_type"


@dataclass(frozen=True)
class FieldView:
    key: str
    state: str
    text: str = ""
    items: tuple[str, ...] = ()


@dataclass(frozen=True)
class CardView:
    key: str
    fields: tuple[FieldView, ...]


def classify(key: str, value: object) -> FieldView:
    """Turn one raw value into a display state. Zero is a value, not empty."""
    if value is None:
        return FieldView(key, STATE_NA)
    if isinstance(value, (list, tuple)):
        if len(value) == 0:
            return FieldView(key, STATE_NONE)
        return FieldView(key, STATE_VALUE, items=tuple(str(v) for v in value))
    if isinstance(value, bool):
        raise TypeError(f"{key}: boolean is not a displayable label value")
    text = str(value)
    if text.strip() == "":
        return FieldView(key, STATE_NA)  # blank text counts as not provided
    return FieldView(key, STATE_VALUE, text=text)


def _with_unit(value: str | None, unit: str | None) -> str | None:
    return None if value is None else f"{value} {unit}"


def format_last_updated(value: datetime | None) -> str | None:
    """2026-11-30T10:00:00+08:00 -> '2026-11-30 10:00 (UTC+08:00)'. The offset is shown, not converted."""
    if value is None:
        return None
    offset = value.strftime("%z")  # e.g. +0800
    return f"{value:%Y-%m-%d %H:%M} (UTC{offset[:3]}:{offset[3:5]})"


def label_values(label: Label) -> dict[str, object]:
    """Raw display values for the 22 fields of one label, read from the data file."""
    values: dict[str, object] = {
        "product_type": label.product_type,
        "product_sn": label.product_sn,
        "model": label.model,
        "part_number": label.part_number,
        "label_date": label.label_date.isoformat(),
        "label_version": label.label_version,
        "last_updated": format_last_updated(label.last_updated),
        "manufacturing_place": label.manufacturing_place,
        "manufacturing_date": label.manufacturing_date.isoformat() if label.manufacturing_date else None,
        "manufacturer": label.manufacturer,
        "voltage": _with_unit(label.voltage, label.voltage_unit),
        "rated_capacity": _with_unit(label.rated_capacity, label.rated_capacity_unit),
        "mass": _with_unit(label.mass, label.mass_unit),
        "chemistry": label.chemistry,
        # The model only allows ul_status == "not_provided" (no UL data): show N/A.
        "ul_information": None,
        "other_certifications": label.other_certifications,
        "safety_precautions": label.safety_precautions,
        "extinguishing_agent": label.extinguishing_agent,
        "hazardous_substances": label.hazardous_substances,
        "disposal_recycling": label.disposal_recycling,
        "collection_symbols": label.collection_symbols,
        "documents": label.documents,
    }
    if tuple(values) != FIELD_KEYS:  # every UI field is mapped exactly once, in layout order
        raise RuntimeError("presentation field mapping does not match CARD_LAYOUT")
    return values


def build_cards(label: Label, overrides: Mapping[str, object] | None = None) -> tuple[CardView, ...]:
    values = label_values(label)
    if overrides:
        unknown = set(overrides) - set(FIELD_KEYS)
        if unknown:
            raise KeyError(f"unknown presentation field(s): {sorted(unknown)}")
        values.update(overrides)
    return tuple(
        CardView(card, tuple(classify(f, values[f]) for f in fields))
        for card, fields in CARD_LAYOUT
    )
