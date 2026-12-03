"""Public response schema of the V3 API (explicit field whitelist).

Only the 26 fields declared in PublicLabel are ever returned. to_public() copies them one by one from the V2 Label;
the V2 model is never dumped as a whole, so a field added to the V2 model later is NOT returned until it is declared
here (after approval). Excluded on purpose: ul_number, ul_info (always null while ul_status is "not_provided").

Data semantics:
- null = not provided (frontend shows N/A); [] = no items (frontend shows NONE); non-null values are returned as is.
- Measured values (voltage, rated_capacity, mass) stay the original strings ("3.60" stays "3.60").
- Dates: "YYYY-MM-DD". last_updated: "YYYY-MM-DDTHH:MM:SS+HH:MM" (datetime.isoformat() of the parsed value; the V2
  input rule allows no fraction and requires an offset, so the text is the original text, except that an offset of
  "-00:00" is written as "+00:00" - the same offset).
- is_mock_data: true / false when the source record has the key, null when the source record does not have it.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from v2.app.models import Label

API_VERSION = "v1"
EXCLUDED_FIELDS = ("ul_number", "ul_info")


class PublicLabel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    product_type: str
    product_sn: str
    label_date: str
    voltage: str
    voltage_unit: str
    ul_status: str
    model: str | None
    part_number: str | None
    label_version: str | None
    last_updated: str | None
    manufacturing_place: str | None
    manufacturing_date: str | None
    manufacturer: str | None
    rated_capacity: str | None
    rated_capacity_unit: str | None
    mass: str | None
    mass_unit: str | None
    chemistry: str | None
    other_certifications: list[str] | None
    safety_precautions: list[str] | None
    extinguishing_agent: str | None
    hazardous_substances: list[str] | None
    disposal_recycling: str | None
    collection_symbols: list[str] | None
    documents: list[str] | None
    is_mock_data: bool | None


PUBLIC_FIELDS = tuple(PublicLabel.model_fields)


class LabelResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ok: Literal[True] = True
    api_version: Literal["v1"] = API_VERSION
    data: PublicLabel


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ok: Literal[True] = True
    api_version: Literal["v1"] = API_VERSION
    status: Literal["alive"] = "alive"


def _list(value: list[str] | None) -> list[str] | None:
    return None if value is None else list(value)


def _iso(value) -> str | None:
    return None if value is None else value.isoformat()


def to_public(label: Label) -> PublicLabel:
    """Explicit field-by-field mapping. Never label.model_dump()."""
    return PublicLabel(
        product_type=label.product_type,
        product_sn=label.product_sn,
        label_date=label.label_date.isoformat(),
        voltage=label.voltage,
        voltage_unit=label.voltage_unit,
        ul_status=label.ul_status,
        model=label.model,
        part_number=label.part_number,
        label_version=label.label_version,
        last_updated=_iso(label.last_updated),
        manufacturing_place=label.manufacturing_place,
        manufacturing_date=_iso(label.manufacturing_date),
        manufacturer=label.manufacturer,
        rated_capacity=label.rated_capacity,
        rated_capacity_unit=label.rated_capacity_unit,
        mass=label.mass,
        mass_unit=label.mass_unit,
        chemistry=label.chemistry,
        other_certifications=_list(label.other_certifications),
        safety_precautions=_list(label.safety_precautions),
        extinguishing_agent=label.extinguishing_agent,
        hazardous_substances=_list(label.hazardous_substances),
        disposal_recycling=label.disposal_recycling,
        collection_symbols=_list(label.collection_symbols),
        documents=_list(label.documents),
        # The V2 model fills a missing key with False; model_fields_set tells whether the source record had it.
        is_mock_data=label.is_mock_data if "is_mock_data" in label.model_fields_set else None,
    )
