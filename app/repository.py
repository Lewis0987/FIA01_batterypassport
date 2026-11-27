"""JSON label repository (V1 Demo).

The data file is read and fully validated on every call. If anything is
wrong, the whole file is rejected (fail-closed): no stale data is kept and
no partial data is served.
"""

import json
from pathlib import Path

from pydantic import ValidationError

from app.models import Label


class DataUnavailableError(Exception):
    """The label data source cannot be read or is invalid.

    The message is for the server console only; never show it on a page.
    """


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise DataUnavailableError(f"duplicate JSON key {key!r} inside one object")
        result[key] = value
    return result


def _reject_constant(name: str) -> object:
    raise DataUnavailableError(f"unsupported JSON constant {name}")


def _format_validation_error(index: int, raw: object, error: ValidationError) -> str:
    ident = ""
    if isinstance(raw, dict):
        ident = f" ({raw.get('product_type')!r}, {raw.get('product_sn')!r})"
    details = "; ".join(
        f"{'.'.join(str(p) for p in e['loc']) or 'record'}: {e['msg']}" for e in error.errors()
    )
    return f"record #{index}{ident} is invalid: {details}"


class JsonLabelRepository:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def load_all(self) -> dict[tuple[str, str], Label]:
        """Read and validate the whole file. Raises DataUnavailableError."""
        try:
            # utf-8-sig also accepts files saved with a BOM (e.g. Notepad).
            text = self.path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            raise DataUnavailableError(f"cannot read data file {self.path}: {exc}") from None

        try:
            raw = json.loads(
                text,
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_constant,
            )
        except json.JSONDecodeError as exc:
            raise DataUnavailableError(f"invalid JSON in {self.path}: {exc}") from None

        if not isinstance(raw, list):
            raise DataUnavailableError("top level of the data file must be a JSON array")

        labels: dict[tuple[str, str], Label] = {}
        for index, item in enumerate(raw):
            if not isinstance(item, dict):
                raise DataUnavailableError(f"record #{index} must be a JSON object")
            try:
                label = Label.model_validate(item)
            except ValidationError as exc:
                raise DataUnavailableError(_format_validation_error(index, item, exc)) from None
            if label.key in labels:
                raise DataUnavailableError(
                    f"record #{index}: duplicate key (product_type, product_sn) = {label.key!r}"
                )
            labels[label.key] = label
        return labels

    def get(self, product_type: str, product_sn: str) -> Label | None:
        """Return one label, or None if it does not exist.

        Raises DataUnavailableError if the data file is unusable.
        """
        return self.load_all().get((product_type, product_sn))
