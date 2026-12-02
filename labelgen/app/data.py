"""Read-only product data access for the label generator.

Uses the V2-B JsonLabelRepository unchanged, so the full validation (fail-closed on any invalid
record, duplicate key, unknown field, bad JSON) is exactly the one of the product page.

A DataSnapshot is one consistent version of the data file: its SHA256 is taken before and after
the repository has read the file; if the two differ, the file changed while it was being read and
the snapshot is refused. Later stages use the snapshot SHA256 to make sure the preview, the download
and every label of a batch come from the same data version.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from v2.app.models import Label, is_valid_identifier
from v2.app.repository import DataUnavailableError, JsonLabelRepository

from .errors import DataSnapshotError, InvalidRequestError, ProductNotFoundError


def _file_sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise DataSnapshotError(f"cannot read data file {path}: {exc}") from None


@dataclass(frozen=True)
class DataSnapshot:
    path: Path
    sha256: str
    labels: MappingProxyType  # (product_type, product_sn) -> Label

    def get(self, product_type: str, product_sn: str) -> Label:
        if not (is_valid_identifier(product_type) and is_valid_identifier(product_sn)):
            raise InvalidRequestError("Product Type and Product S/N must be 1-64 characters of A-Z, a-z, 0-9 or '-'")
        label = self.labels.get((product_type, product_sn))
        if label is None:
            raise ProductNotFoundError(f"product not found: {product_type} / {product_sn}")
        return label

    def keys(self) -> list[tuple[str, str]]:
        return list(self.labels)


def load_snapshot(path: Path | str) -> DataSnapshot:
    path = Path(path)
    before = _file_sha256(path)
    try:
        labels = JsonLabelRepository(path).load_all()
    except DataUnavailableError as exc:
        raise DataSnapshotError(str(exc)) from None
    after = _file_sha256(path)
    if before != after:
        raise DataSnapshotError("data file changed while it was being read; try again")
    return DataSnapshot(path=path, sha256=before, labels=MappingProxyType(dict(labels)))
