"""Batch core (C3-A): many products, one data snapshot, one set of shared settings. No web code here.

A batch is all or nothing:
1. check_items(): the product list (Product Type + Product S/N) must be non-empty, at most
   MAX_BATCH_LABELS long, without duplicates, every identifier valid. The order is kept.
2. The shared settings (template, DPI, language, fields, show_na, BASE_URL) are checked once; an invalid
   shared setting refuses the whole batch with InvalidRequestError (it is not repeated per product).
3. plan_batch(): every product is laid out with the existing C0 build_layout() from the SAME DataSnapshot
   (the data file is read once, never again per product). All products are tried; the status of every
   product (ok + warnings, or error code / message / details) is collected in request order.
   If any product fails, BatchValidationError(results) is raised and nothing is produced.
4. Only a complete BatchPlan (all layouts valid) can be rendered / packed (labelgen.app.bundle).

Time limit: a Deadline (monotonic clock) is checked before every product and at every output stage;
BatchTimeoutError ends the batch without any partial result. Nothing is written to disk.
"""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from v2.app.models import is_valid_identifier

from . import fields as fieldmod
from . import i18n
from .config import BATCH_TIME_LIMIT_S, MAX_BATCH_LABELS
from .data import DataSnapshot, load_snapshot
from .errors import (BatchLimitError, BatchTimeoutError, BatchValidationError, InvalidRequestError, LabelGenError,
                     LayoutOverflowError, MissingGlyphError)
from .fonts import LabelFont
from .layout import LabelLayout, LabelWarning, build_layout
from .qr import check_base_url
from .templates import get_template
from .units import check_dpi


@dataclass(frozen=True)
class BatchItem:
    product_type: str
    product_sn: str


@dataclass(frozen=True)
class BatchSettings:
    """Settings shared by every label of the batch. fields=None: the template's default fields."""
    template: str
    dpi: int
    lang: str
    base_url: str
    fields: tuple[str, ...] | None = None
    show_na: bool = False


@dataclass(frozen=True)
class ItemResult:
    index: int                       # 0-based position in the request
    product_type: str
    product_sn: str
    ok: bool
    warnings: tuple[LabelWarning, ...] = ()
    error_code: str | None = None
    error_message: str | None = None
    error_details: object = None


@dataclass(frozen=True)
class BatchPlan:
    """A fully validated batch: one layout per product, all from one data snapshot."""
    data_sha256: str
    font_family: str
    font_sha256: str
    settings: BatchSettings
    items: tuple[BatchItem, ...]
    layouts: tuple[LabelLayout, ...]
    results: tuple[ItemResult, ...] = field(default=())

    def __post_init__(self):
        if len(self.items) != len(self.layouts) or not self.layouts:
            raise ValueError("a batch plan needs one layout per item")
        for item, lay in zip(self.items, self.layouts):
            if (lay.product_type, lay.product_sn) != (item.product_type, item.product_sn):
                raise ValueError("layout order differs from the item order")
            if lay.data_sha256 != self.data_sha256 or lay.font_sha256 != self.font_sha256:
                raise ValueError("all layouts of a batch must come from one data snapshot and one font")


class Deadline:
    """Cooperative time limit on a monotonic clock (the clock can be replaced in tests)."""

    def __init__(self, seconds: float = BATCH_TIME_LIMIT_S, clock: Callable[[], float] = time.monotonic):
        if not seconds > 0:
            raise ValueError("the time limit must be positive")
        self.seconds = seconds
        self.clock = clock
        self.start = clock()

    def check(self, stage: str) -> None:
        if self.clock() - self.start > self.seconds:
            raise BatchTimeoutError(f"batch time limit of {self.seconds:g} s exceeded at {stage}")


def check_items(items: object) -> tuple[BatchItem, ...]:
    """Validate the product list: 1..MAX_BATCH_LABELS products, valid identifiers, no duplicates."""
    if not isinstance(items, Sequence) or isinstance(items, (str, bytes)):
        raise InvalidRequestError("items must be a list of (Product Type, Product S/N)")
    if not items:
        raise InvalidRequestError("the batch has no products")
    if len(items) > MAX_BATCH_LABELS:
        raise BatchLimitError(f"a batch can have at most {MAX_BATCH_LABELS} products ({len(items)} given)")
    out, seen = [], set()
    for i, it in enumerate(items):
        if isinstance(it, BatchItem):
            pt, sn = it.product_type, it.product_sn
        elif isinstance(it, Sequence) and not isinstance(it, (str, bytes)) and len(it) == 2:
            pt, sn = it
        else:
            raise InvalidRequestError(f"item {i}: expected (Product Type, Product S/N)")
        if not (isinstance(pt, str) and isinstance(sn, str) and is_valid_identifier(pt) and is_valid_identifier(sn)):
            raise InvalidRequestError(f"item {i}: Product Type and Product S/N must be 1-64 characters of A-Z, a-z, 0-9 or '-'")
        if (pt, sn) in seen:
            raise InvalidRequestError(f"item {i}: duplicate product {pt} / {sn}")
        seen.add((pt, sn))
        out.append(BatchItem(pt, sn))
    return tuple(out)


def check_settings(settings: BatchSettings) -> None:
    """Shared settings are checked once for the whole batch (InvalidRequestError)."""
    if not isinstance(settings, BatchSettings):
        raise InvalidRequestError("settings must be BatchSettings")
    get_template(settings.template)
    check_dpi(settings.dpi)
    i18n.strings(settings.lang)
    check_base_url(settings.base_url)
    if type(settings.show_na) is not bool:
        raise InvalidRequestError("show_na must be true or false")
    if settings.fields is not None:
        fieldmod.check_selection(settings.fields)


def _details(exc: LabelGenError):
    if isinstance(exc, LayoutOverflowError):
        return [{"element": d.get("element"), "reason": d.get("reason")} for d in exc.details]
    if isinstance(exc, MissingGlyphError):
        return {k: [f"U+{ord(c):04X}" for c in v] for k, v in exc.missing.items()}
    return None


def plan_batch(snapshot: DataSnapshot, items: object, *, font: LabelFont, settings: BatchSettings,
               deadline: Deadline | None = None) -> BatchPlan:
    """Lay out every product from one snapshot; raise BatchValidationError if any product fails."""
    checked = check_items(items)
    check_settings(settings)
    deadline = deadline or Deadline()
    tpl = get_template(settings.template)
    results, layouts = [], []
    for i, it in enumerate(checked):
        deadline.check(f"layout of product {i + 1}/{len(checked)}")
        try:
            lay = build_layout(snapshot, it.product_type, it.product_sn, font=font, template=tpl, dpi=settings.dpi,
                               lang=settings.lang, base_url=settings.base_url, fields=settings.fields,
                               show_na=settings.show_na)
        except LabelGenError as exc:
            results.append(ItemResult(i, it.product_type, it.product_sn, False, error_code=exc.code,
                                      error_message=str(exc), error_details=_details(exc)))
            layouts.append(None)
            continue
        results.append(ItemResult(i, it.product_type, it.product_sn, True, warnings=lay.warnings))
        layouts.append(lay)
    if not all(r.ok for r in results):
        raise BatchValidationError(results)
    deadline.check("end of layout")
    return BatchPlan(data_sha256=snapshot.sha256, font_family=font.family, font_sha256=font.sha256,
                     settings=settings, items=checked, layouts=tuple(layouts), results=tuple(results))


def plan_batch_from_file(data_file: Path | str, items: object, *, font: LabelFont, settings: BatchSettings,
                         deadline: Deadline | None = None) -> BatchPlan:
    """Read the data file ONCE (DataSnapshotError if it is invalid) and plan the whole batch from it."""
    checked = check_items(items)      # cheap list checks before reading the file
    check_settings(settings)
    return plan_batch(load_snapshot(data_file), checked, font=font, settings=settings, deadline=deadline)
