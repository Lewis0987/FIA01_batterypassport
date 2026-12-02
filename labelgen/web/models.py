"""Request models of the Web API (C2). Unknown keys are rejected; sizes are bounded.

The client only sends settings (identifiers, template, DPI, language, field keys, BASE_URL).
It never sends product data or file paths: product data is always read by the server from the
configured data file.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from labelgen.app.config import MAX_BASE_URL_LENGTH
from labelgen.app.fields import SELECTABLE_FIELDS

TemplateId = Literal["A", "B", "C"]
Lang = Literal["en", "zh-TW"]
DownloadFormat = Literal["png", "svg", "pdf", "qr-png", "qr-svg"]


class LabelSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    product_type: str = Field(min_length=1, max_length=64)
    product_sn: str = Field(min_length=1, max_length=64)
    template: TemplateId
    dpi: Literal[203, 300, 600]
    lang: Lang
    fields: list[str] = Field(max_length=len(SELECTABLE_FIELDS))
    show_na: bool
    base_url: str = Field(min_length=1, max_length=MAX_BASE_URL_LENGTH)


class DownloadRequest(LabelSettings):
    format: DownloadFormat
    preview_token: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")
    data_sha256: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")


class VerifyRequest(LabelSettings):
    """C3-C: check before printing a single label (settings + the identity of the shown preview)."""
    preview_token: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")
    data_sha256: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")


# --- C3-B batch -----------------------------------------------------------------------------------
# The list length is NOT limited here: an empty list, duplicates, invalid identifiers and more than
# MAX_BATCH_LABELS products are refused by the C3-A core (labelgen.app.batch.check_items) with a clear
# error code; the 16 KiB body limit of the batch routes bounds the request size.

BatchFormat = Literal["png", "svg", "pdf"]


class BatchItemModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    product_type: str = Field(min_length=1, max_length=64)
    product_sn: str = Field(min_length=1, max_length=64)


class BatchSettingsModel(BaseModel):
    """Shared settings of a batch + the ordered product list (affects the labels -> bound to the token)."""
    model_config = ConfigDict(extra="forbid", strict=True)

    items: list[BatchItemModel]
    template: TemplateId
    dpi: Literal[203, 300, 600]
    lang: Lang
    fields: list[str] = Field(max_length=len(SELECTABLE_FIELDS))
    show_na: bool
    base_url: str = Field(min_length=1, max_length=MAX_BASE_URL_LENGTH)


class BatchDownloadRequest(BatchSettingsModel):
    """kind 'zip': formats (+ include_multipage) choose the ZIP members; kind 'multipage-pdf': one PDF.
    These packaging options do not change any label, so they are not part of the batch token."""
    kind: Literal["zip", "multipage-pdf"]
    formats: list[BatchFormat] = Field(max_length=3)
    include_multipage: bool
    batch_token: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")
    data_sha256: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")
