"""Runtime settings for the web app.

The web app only needs to know where the label data file is.
BASE_URL is used by tools/gen_qr.py only; pages use relative links.
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = APP_DIR / "templates"
STATIC_DIR = APP_DIR / "static"

DEFAULT_DATA_FILE = PROJECT_ROOT / "data" / "products.json"
DATA_FILE_ENV = "FIA01_V2_DATA_FILE"


def data_file() -> Path:
    """Data file path: FIA01_V2_DATA_FILE env var, else v2/data/products.json."""
    value = os.environ.get(DATA_FILE_ENV, "").strip()
    return Path(value) if value else DEFAULT_DATA_FILE
