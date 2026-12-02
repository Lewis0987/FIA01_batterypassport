"""Settings and limits for the label generator (V2-C, Demo).

Sources (highest first): explicit argument > environment variable > default.
- data file : FIA01_LABELGEN_DATA_FILE, default v2/data/products.json (read only)
- font file : FIA01_LABELGEN_FONT, default the Windows system font Noto Sans TC
              (the font is NOT stored in the repository)
- BASE_URL  : FIA01_LABELGEN_BASE_URL, default http://localhost:8001 (the V2 product page server)

tools/gen_qr.py keeps its own CLI default (http://localhost:8000) and its own env var
FIA01_BASE_URL; the label generator neither reads nor changes them.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from v2.app.config import DEFAULT_DATA_FILE as V2_DATA_FILE

from .errors import ConfigError, FontUnavailableError

DATA_FILE_ENV = "FIA01_LABELGEN_DATA_FILE"
FONT_ENV = "FIA01_LABELGEN_FONT"
BASE_URL_ENV = "FIA01_LABELGEN_BASE_URL"

DEFAULT_DATA_FILE = V2_DATA_FILE
DEFAULT_FONT_PATH = Path(r"C:\Windows\Fonts\NotoSansTC-VF.ttf")
DEFAULT_BASE_URL = "http://localhost:8001"

# --- limits (Demo values; the C1-C3 limits are defined now so later stages share them) ---
ALLOWED_DPI = (203, 300, 600)
DEFAULT_DPI = 300
LABEL_MM_MIN = 20.0           # template width / height range
LABEL_MM_MAX = 200.0
MAX_BASE_URL_LENGTH = 200     # characters, checked before the gen_qr validation
MAX_OUTPUT_PIXELS = 20_000_000  # width_px * height_px of one label (C1 renderers)
MAX_BATCH_LABELS = 50         # C3-A batch: products per batch (labelgen.app.batch)
MAX_BATCH_ZIP_MEMBERS = 160   # C3-A: files in one batch ZIP (50 x 3 formats + multi-page PDF + manifest)
MAX_BATCH_ZIP_BYTES = 64 * 1024 * 1024  # C3-A: 67,108,864 bytes; checked while the ZIP is written
MAX_BATCH_PDF_PAGES = 50      # C3-A: pages of one multi-page PDF (one page per product)
BATCH_TIME_LIMIT_S = 60.0     # C3-A: cooperative time limit of one batch (monotonic clock)

MIN_FONT_MM = 2.0             # smallest allowed font size (em size, mm)
QR_MODULE_MIN_MM = 0.40       # below this: refused (QrTooDenseError)
QR_MODULE_WARN_MM = 0.50      # below this: allowed with a warning


@dataclass(frozen=True)
class LabelGenConfig:
    data_file: Path
    font_path: Path
    font_index: int
    base_url: str

    @classmethod
    def from_env(cls, environ: dict | None = None) -> "LabelGenConfig":
        env = os.environ if environ is None else environ

        def pick(name: str, default):
            value = env.get(name, "").strip()
            return value if value else default

        index_text = pick("FIA01_LABELGEN_FONT_INDEX", "0")
        if not index_text.isdigit():
            raise ConfigError("FIA01_LABELGEN_FONT_INDEX must be a non-negative integer")
        return cls(
            data_file=Path(pick(DATA_FILE_ENV, DEFAULT_DATA_FILE)),
            font_path=Path(pick(FONT_ENV, DEFAULT_FONT_PATH)),
            font_index=int(index_text),
            base_url=pick(BASE_URL_ENV, DEFAULT_BASE_URL),
        )

    def validate(self) -> "LabelGenConfig":
        """Fail-closed check of the settings. Returns self so it can be chained."""
        from .qr import check_base_url  # local import: qr imports config

        if not self.data_file.is_file():
            raise ConfigError(f"data file not found: {self.data_file}")
        if not self.font_path.is_file():
            raise FontUnavailableError(f"font file not found: {self.font_path}")
        check_base_url(self.base_url)
        return self
