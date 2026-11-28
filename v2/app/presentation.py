"""V2 presentation layer: the 8-card view model for the label page (V2-A, UI only).

Display rules (V2 Demo):
- None (missing / not confirmed)  -> state "na",   shown as "N/A".
- Empty list (confirmed no items) -> state "none", shown as "NONE".
- Anything else is real data      -> state "value"; 0 / "0" / 0.0 are valid values.

Only Product Type, Product S/N, Label Date and Voltage come from the data file.
UL keeps its data status "not_provided" in the model; V2 only shows it as N/A.
Every other field is None in V2-A: no data is invented here (V2-B adds real data).
`overrides` exists only so tests can feed presentation fixtures (NONE, 0, lists);
the web route never passes it.
"""

from collections.abc import Mapping
from dataclasses import dataclass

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


def label_values(label: Label) -> dict[str, object]:
    """Raw field values for one label. Unknown / not yet modelled fields are None."""
    values: dict[str, object] = dict.fromkeys(FIELD_KEYS)
    values["product_type"] = label.product_type
    values["product_sn"] = label.product_sn
    values["label_date"] = label.label_date.isoformat()
    values["voltage"] = f"{label.voltage} {label.voltage_unit}"
    # The model only allows ul_status == "not_provided" (no UL data): show N/A.
    values["ul_information"] = None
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
