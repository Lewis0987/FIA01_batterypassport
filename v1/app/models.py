"""Label data model and validation rules (V1 Demo).

All rules here are Demo rules, not the formal product specification.
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

# Product Type / Product S/N: ASCII letters, digits and '-', 1-64 chars.
# tools/gen_qr.py keeps its own copy of this rule (it must not import app);
# tests/test_qr.py checks that both copies give the same result.
IDENTIFIER_RE = re.compile(r"[A-Za-z0-9-]{1,64}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
VOLTAGE_RE = re.compile(r"[0-9]+(\.[0-9]+)?")


def is_valid_identifier(value: object) -> bool:
    return isinstance(value, str) and IDENTIFIER_RE.fullmatch(value) is not None


class Label(BaseModel):
    """One product label record. Unknown fields are rejected."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    product_sn: str
    product_type: str
    label_date: date
    voltage: str
    voltage_unit: Literal["V"]
    ul_status: Literal["not_provided"]
    ul_number: str | None = None
    ul_info: str | None = None

    @field_validator("product_sn", "product_type")
    @classmethod
    def _check_identifier(cls, value: str) -> str:
        if not is_valid_identifier(value):
            raise ValueError("must be 1-64 characters of A-Z, a-z, 0-9 or '-'")
        return value

    @field_validator("label_date", mode="before")
    @classmethod
    def _parse_date(cls, value: object) -> date:
        # Only the exact text form yyyy-mm-dd is accepted. No time, no timezone.
        if not isinstance(value, str) or DATE_RE.fullmatch(value) is None:
            raise ValueError("must be a string in yyyy-mm-dd format")
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValueError("is not a valid calendar date") from None

    @field_validator("voltage")
    @classmethod
    def _check_voltage(cls, value: str) -> str:
        # Kept as the original string so "3.60" stays "3.60".
        if VOLTAGE_RE.fullmatch(value) is None:
            raise ValueError("must be a positive decimal string such as \"3.6\"")
        try:
            number = Decimal(value)
        except InvalidOperation:
            raise ValueError("is not a valid decimal number") from None
        if number <= 0:
            raise ValueError("must be greater than 0 (V1 Demo rule)")
        return value

    @model_validator(mode="after")
    def _check_ul(self) -> "Label":
        # V1 Demo: only "not_provided" exists, and it must carry no UL data.
        if self.ul_status == "not_provided" and (
            self.ul_number is not None or self.ul_info is not None
        ):
            raise ValueError("ul_number and ul_info must be null when ul_status is not_provided")
        return self

    @property
    def key(self) -> tuple[str, str]:
        return (self.product_type, self.product_sn)
