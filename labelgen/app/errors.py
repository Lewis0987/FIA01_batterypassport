"""Errors raised by the label generator core (C0).

Every error is fail-closed: when one is raised, no label (and no partial label) is produced.
`code` is a stable identifier for later layers (web UI, batch manifest).
"""


class LabelGenError(Exception):
    code = "LABELGEN_ERROR"


class ConfigError(LabelGenError):
    """A setting is missing or invalid."""

    code = "CONFIG_INVALID"


class FontUnavailableError(LabelGenError):
    """The configured font file is missing or cannot be loaded. There is no silent fallback font."""

    code = "FONT_UNAVAILABLE"


class MissingGlyphError(LabelGenError):
    """Some characters are not in the font. The label is refused instead of printing empty boxes."""

    code = "GLYPH_MISSING"

    def __init__(self, missing: dict[str, tuple[str, ...]]):
        self.missing = missing  # element/field -> characters not in the font
        detail = "; ".join(
            f"{k}: " + " ".join(f"U+{ord(c):04X}" for c in v) for k, v in missing.items()
        )
        super().__init__(f"characters not in the font: {detail}")


class DataSnapshotError(LabelGenError):
    """The product data file cannot be read, is invalid, or changed while it was being read."""

    code = "DATA_UNAVAILABLE"


class ProductNotFoundError(LabelGenError):
    code = "PRODUCT_NOT_FOUND"


class InvalidRequestError(LabelGenError):
    """A request parameter is invalid (DPI, language, field list, BASE_URL, identifiers)."""

    code = "INVALID_REQUEST"


class QrTooDenseError(LabelGenError):
    """The QR modules would be smaller than the minimum printable module size."""

    code = "QR_TOO_DENSE"


class LayoutOverflowError(LabelGenError):
    """The content does not fit the template. Nothing is truncated; no label is produced."""

    code = "LAYOUT_OVERFLOW"

    def __init__(self, details: list[dict]):
        self.details = details  # [{"element": ..., "reason": ..., ...}]
        super().__init__("layout overflow: " + "; ".join(
            f"{d['element']}: {d['reason']}" for d in details))


# --- C3-A batch errors: a batch is all or nothing, nothing partial is ever returned ---------------

class BatchValidationError(LabelGenError):
    """At least one product of a batch failed its layout check. `results` has the status of every
    product in request order (ok, or the error code / message / details), so all failures can be listed."""
    code = "BATCH_FAILED"

    def __init__(self, results: list):
        self.results = results
        failed = [r for r in results if not r.ok]
        super().__init__(f"{len(failed)} of {len(results)} products failed: " + "; ".join(
            f"{r.product_type}/{r.product_sn}: {r.error_code}" for r in failed))


class BatchLimitError(LabelGenError):
    """A batch limit is exceeded (products, ZIP members, ZIP bytes, PDF pages)."""
    code = "BATCH_TOO_LARGE"


class BatchTimeoutError(LabelGenError):
    """The batch did not finish within its time limit (cooperative check, monotonic clock)."""
    code = "BATCH_TIMEOUT"
