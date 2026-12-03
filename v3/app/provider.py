"""Label data provider for the V3 API.

The default provider reuses the V2 model and the V2 JSON repository (same products.json, same FIA01_V2_DATA_FILE
setting, same fail-closed validation, re-read on every request). No copy of the data, no cache, no database.
"""

from typing import Protocol

from v2.app import config as v2_config
from v2.app.models import Label
from v2.app.repository import JsonLabelRepository


class LabelProvider(Protocol):
    def get(self, product_type: str, product_sn: str) -> Label | None:
        """Return one label or None. Raises DataUnavailableError when the data is unusable."""

    def check(self) -> int:
        """Validate all data and return the record count. Raises DataUnavailableError when the data is unusable."""


class JsonLabelProvider:
    def __init__(self, repository: JsonLabelRepository) -> None:
        self._repository = repository

    def get(self, product_type: str, product_sn: str) -> Label | None:
        return self._repository.get(product_type, product_sn)

    def check(self) -> int:
        return len(self._repository.load_all())


def default_provider() -> LabelProvider:
    """The V2 data file: FIA01_V2_DATA_FILE, else v2/data/products.json (read when called, never changed)."""
    return JsonLabelProvider(JsonLabelRepository(v2_config.data_file()))
