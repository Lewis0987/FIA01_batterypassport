"""Label data model and validation rules (V2 Demo, V2-B Mock Data).

All rules here are Demo rules, not the formal product specification.

JSON keys (28):
- Legacy format (8, required as in V1): product_sn, product_type, label_date, voltage,
  voltage_unit, ul_status, ul_number, ul_info.
- V2-B data keys (19, optional, may be omitted or null): model, part_number, label_version,
  last_updated, manufacturing_place, manufacturing_date, manufacturer, rated_capacity,
  rated_capacity_unit, mass, mass_unit, chemistry, other_certifications, safety_precautions,
  extinguishing_agent, hazardous_substances, disposal_recycling, collection_symbols, documents.
- Mock marker (1, optional, default false): is_mock_data.

A record that only has the 8 legacy keys is still valid. Unknown keys are rejected.
See v2/docs/DATA_FORMAT.md for the full field definition.
"""

import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

# Product Type / Product S/N: ASCII letters, digits and '-', 1-64 chars.
# tools/gen_qr.py keeps its own copy of this rule (it must not import app);
# tests/test_qr.py checks that both copies give the same result.
IDENTIFIER_RE = re.compile(r"[A-Za-z0-9-]{1,64}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
VOLTAGE_RE = re.compile(r"[0-9]+(\.[0-9]+)?")
DECIMAL_RE = VOLTAGE_RE  # same rule for every measured value: plain positive decimal string
PART_NUMBER_RE = re.compile(r"[A-Za-z0-9._/-]{1,64}")
# Date-time with an explicit UTC offset, e.g. 2026-11-30T10:00:00+08:00 (no "Z", no naive time).
DATETIME_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[+-][0-9]{2}:[0-9]{2}")
# Document titles are plain text only: no links, no file names.
DOCUMENT_FORBIDDEN_RE = re.compile(r"(?i)(://|https?:|www\.|\.(pdf|docx?|xlsx?|pptx?|zip|html?)\s*$)")

# Text limits (characters after the value is checked as non-blank).
TEXT_LIMITS = {
    "model": 64,
    "label_version": 16,
    "manufacturing_place": 100,
    "manufacturer": 200,
    "chemistry": 64,
    "extinguishing_agent": 100,
    "disposal_recycling": 500,
}
MULTILINE_FIELDS = {"disposal_recycling"}  # the only field where line breaks are allowed

# List limits: (max items, max characters per item).
LIST_LIMITS = {
    "other_certifications": (10, 120),
    "safety_precautions": (10, 200),
    "hazardous_substances": (20, 64),
    "collection_symbols": (10, 64),
    "documents": (10, 120),
}


def is_valid_identifier(value: object) -> bool:
    return isinstance(value, str) and IDENTIFIER_RE.fullmatch(value) is not None


def _check_text(value: str, max_len: int, multiline: bool = False) -> str:
    if value.strip() == "":
        raise ValueError("must not be blank; use null when there is no value")
    if len(value) > max_len:
        raise ValueError(f"must be at most {max_len} characters")
    for ch in value:
        if ch == "\n" and multiline:
            continue
        if unicodedata.category(ch).startswith("C"):
            raise ValueError("must not contain control characters" + ("" if multiline else " or line breaks"))
    return value


def _check_positive_decimal(value: str, what: str) -> str:
    # Kept as the original string so "3.60" stays "3.60".
    if DECIMAL_RE.fullmatch(value) is None:
        raise ValueError(f"must be a positive decimal string such as \"3.6\" ({what})")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError("is not a valid decimal number") from None
    if number <= 0:
        raise ValueError("must be greater than 0 (Demo rule)")
    return value


class Label(BaseModel):
    """One product label record. Unknown fields are rejected."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    # --- legacy format (V1 keys, required) ---
    product_sn: str
    product_type: str
    label_date: date
    voltage: str
    voltage_unit: Literal["V"]
    ul_status: Literal["not_provided"]
    ul_number: str | None = None
    ul_info: str | None = None

    # --- V2-B data keys (optional) ---
    model: str | None = None
    part_number: str | None = None
    label_version: str | None = None
    last_updated: datetime | None = None
    manufacturing_place: str | None = None
    manufacturing_date: date | None = None
    manufacturer: str | None = None
    rated_capacity: str | None = None
    rated_capacity_unit: Literal["mAh", "Ah"] | None = None
    mass: str | None = None
    mass_unit: Literal["g", "kg"] | None = None
    chemistry: str | None = None
    other_certifications: list[str] | None = None
    safety_precautions: list[str] | None = None
    extinguishing_agent: str | None = None
    hazardous_substances: list[str] | None = None
    disposal_recycling: str | None = None
    collection_symbols: list[str] | None = None
    documents: list[str] | None = None

    # --- mock marker (optional) ---
    is_mock_data: bool = False

    @field_validator("product_sn", "product_type")
    @classmethod
    def _check_identifier(cls, value: str) -> str:
        if not is_valid_identifier(value):
            raise ValueError("must be 1-64 characters of A-Z, a-z, 0-9 or '-'")
        return value

    @field_validator("label_date", "manufacturing_date", mode="before")
    @classmethod
    def _parse_date(cls, value: object) -> object:
        # Only the exact text form yyyy-mm-dd is accepted. No time, no timezone.
        if value is None:
            return None
        if not isinstance(value, str) or DATE_RE.fullmatch(value) is None:
            raise ValueError("must be a string in yyyy-mm-dd format")
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValueError("is not a valid calendar date") from None

    @field_validator("last_updated", mode="before")
    @classmethod
    def _parse_datetime(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, str) or DATETIME_RE.fullmatch(value) is None:
            raise ValueError("must be a string like 2026-11-30T10:00:00+08:00 (UTC offset required)")
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            raise ValueError("is not a valid date-time") from None
        if parsed.utcoffset() is None:
            raise ValueError("must include a UTC offset")
        return parsed

    @field_validator("voltage")
    @classmethod
    def _check_voltage(cls, value: str) -> str:
        return _check_positive_decimal(value, "voltage")

    @field_validator("rated_capacity", "mass")
    @classmethod
    def _check_measure(cls, value: str | None, info) -> str | None:
        return None if value is None else _check_positive_decimal(value, info.field_name)

    @field_validator("part_number")
    @classmethod
    def _check_part_number(cls, value: str | None) -> str | None:
        if value is not None and PART_NUMBER_RE.fullmatch(value) is None:
            raise ValueError("must be 1-64 characters of A-Z, a-z, 0-9, '.', '_', '/' or '-'")
        return value

    @field_validator(*TEXT_LIMITS)
    @classmethod
    def _check_text_field(cls, value: str | None, info) -> str | None:
        if value is None:
            return None
        return _check_text(value, TEXT_LIMITS[info.field_name], info.field_name in MULTILINE_FIELDS)

    @field_validator(*LIST_LIMITS)
    @classmethod
    def _check_list_field(cls, value: list[str] | None, info) -> list[str] | None:
        # [] is allowed: it means "no items" (shown as NONE); null means not provided (N/A).
        if value is None:
            return None
        max_items, max_len = LIST_LIMITS[info.field_name]
        if len(value) > max_items:
            raise ValueError(f"must have at most {max_items} items")
        for item in value:
            _check_text(item, max_len)
            if info.field_name == "documents" and DOCUMENT_FORBIDDEN_RE.search(item):
                raise ValueError("document entries are plain titles: no links or file names")
        if len(set(value)) != len(value):
            raise ValueError("must not contain duplicate items")
        return value

    @model_validator(mode="after")
    def _check_ul(self) -> "Label":
        # Only "not_provided" exists, and it must carry no UL data.
        if self.ul_status == "not_provided" and (
            self.ul_number is not None or self.ul_info is not None
        ):
            raise ValueError("ul_number and ul_info must be null when ul_status is not_provided")
        return self

    @model_validator(mode="after")
    def _check_value_unit_pairs(self) -> "Label":
        for value_key, unit_key in (("rated_capacity", "rated_capacity_unit"), ("mass", "mass_unit")):
            if (getattr(self, value_key) is None) != (getattr(self, unit_key) is None):
                raise ValueError(f"{value_key} and {unit_key} must both be given or both be null")
        return self

    @property
    def key(self) -> tuple[str, str]:
        return (self.product_type, self.product_sn)
