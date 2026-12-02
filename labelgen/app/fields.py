"""Which product fields a label shows, and their display text.

Values come only from the V2-B presentation layer (presentation.label_values + classify), so the
label shows exactly the same text as the product page and keeps its meaning:
- value  -> the data text; zero ("0", 0) is a valid value and is printed,
- na     -> None / not provided: NOT printed by default; printed as "N/A" when show_na=True,
- none   -> an empty list: printed as "NONE" (it states that there are no items).
Nothing is invented: a field that has no data is omitted or shown as N/A, never filled in.

UL Information: the data model only allows ul_status "not_provided", so it is always N/A
(text only; no UL or certification mark is ever drawn).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from v2.app import presentation
from v2.app.models import Label

from .errors import InvalidRequestError

FIXED_FIELDS = ("product_type", "product_sn")  # always printed, never selectable
SELECTABLE_FIELDS = (
    "model", "part_number", "voltage", "rated_capacity", "mass", "chemistry",
    "manufacturing_date", "label_date", "label_version", "manufacturing_place",
    "manufacturer", "ul_information", "other_certifications",
)
DEFAULT_FIELDS = (
    "model", "part_number", "voltage", "rated_capacity", "mass",
    "manufacturing_date", "label_date", "manufacturer", "ul_information",
)
# C1-AC: default fields per template (Demo). B keeps the accepted DEFAULT_FIELDS unchanged.
# A (60 x 40): identification + basic specification only.
# C (50 x 100): identification and specification rows; manufacturer / UL are not in the default
# because the narrow value column cannot hold long manufacturer names (they can still be selected;
# what does not fit is refused with Layout Overflow).
DEFAULT_FIELDS_A = ("model", "voltage", "rated_capacity")
DEFAULT_FIELDS_C = ("model", "part_number", "voltage", "rated_capacity", "mass", "manufacturing_date", "label_date")
DEFAULT_FIELDS_BY_TEMPLATE = {"A": DEFAULT_FIELDS_A, "B": DEFAULT_FIELDS, "C": DEFAULT_FIELDS_C}
# C0: no field is ever truncated. Every field that does not fit causes Layout Overflow.
# (A later stage may allow truncating general description text only with an explicit
#  warning and operator confirmation; identification, specification and date fields never.)
NO_TRUNCATE_FIELDS = FIXED_FIELDS + SELECTABLE_FIELDS
LIST_SEPARATOR = "; "


@dataclass(frozen=True)
class ResolvedField:
    key: str
    state: str  # presentation.STATE_VALUE / STATE_NA / STATE_NONE
    text: str


def check_selection(fields: object) -> tuple[str, ...]:
    if isinstance(fields, (str, bytes)) or not isinstance(fields, Sequence):
        raise InvalidRequestError("fields must be a list of field keys")
    fields = tuple(fields)
    for f in fields:
        if not isinstance(f, str) or f not in SELECTABLE_FIELDS:
            raise InvalidRequestError(f"field {f!r} cannot be selected; allowed: {SELECTABLE_FIELDS}")
    if len(set(fields)) != len(fields):
        raise InvalidRequestError("fields must not contain duplicates")
    return fields


def resolve(label: Label, fields: Sequence[str], strings: Mapping[str, str], show_na: bool,
            overrides: Mapping[str, object] | None = None) -> tuple[tuple[ResolvedField, ...], tuple[str, ...]]:
    """Return (printed fields in the requested order, omitted N/A field keys).

    `overrides` is for tests only (same contract as presentation.build_cards).
    """
    fields = check_selection(fields)
    values = presentation.label_values(label)
    if overrides:
        unknown = set(overrides) - set(presentation.FIELD_KEYS)
        if unknown:
            raise KeyError(f"unknown presentation field(s): {sorted(unknown)}")
        values.update(overrides)
    printed, omitted = [], []
    for key in fields:
        view = presentation.classify(key, values[key])
        if view.state == presentation.STATE_VALUE:
            text = view.text if not view.items else LIST_SEPARATOR.join(view.items)
        elif view.state == presentation.STATE_NONE:
            text = strings["none"]
        else:
            if not show_na:
                omitted.append(key)
                continue
            text = strings["na"]
        printed.append(ResolvedField(key, view.state, text))
    return tuple(printed), tuple(omitted)


def fixed_values(label: Label) -> dict[str, str]:
    values = presentation.label_values(label)
    return {k: values[k] for k in FIXED_FIELDS}
