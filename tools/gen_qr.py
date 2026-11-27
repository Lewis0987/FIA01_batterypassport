"""FIA01 V1 Demo - single QR Code generator (standalone).

Builds  {BASE_URL}/{ProductType}/{ProductSN}  and writes PNG + SVG.

Independent by design: it does not import the web app, does not read
products.json, does not need a running server and calls no online service.
Whether the product exists is decided by the web backend.

Usage:
    .venv\\Scripts\\python.exe tools\\gen_qr.py --type FIA01 --sn 9875513-04158
    .venv\\Scripts\\python.exe tools\\gen_qr.py --type FIA01 --sn 9875513-04158 \\
        --base-url http://192.168.x.x:8000 --out output\\qr

BASE_URL priority: --base-url  >  FIA01_BASE_URL env var  >  http://localhost:8000

DEMO ONLY: never print Demo QR codes on real products.
"""

import argparse
import ipaddress
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit

import segno

DEFAULT_BASE_URL = "http://localhost:8000"
BASE_URL_ENV = "FIA01_BASE_URL"
DEFAULT_OUT_DIR = Path(__file__).resolve().parent.parent / "output" / "qr"

# V1 Demo QR parameters (not the formal print specification).
QR_ERROR = "m"
QR_BORDER = 4  # quiet zone in modules
PNG_SCALE = 10
SVG_SCALE = 10

# Same rule as app/models.py IDENTIFIER_RE (kept separate on purpose;
# tests/test_qr.py checks both copies agree).
IDENTIFIER_RE = re.compile(r"[A-Za-z0-9-]{1,64}")
_HOST_LABEL_RE = re.compile(r"[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_PATH_SEGMENT_RE = re.compile(r"[A-Za-z0-9._~-]+")


class QrInputError(ValueError):
    """Invalid input for QR generation."""


def is_valid_identifier(value: object) -> bool:
    return isinstance(value, str) and IDENTIFIER_RE.fullmatch(value) is not None


def _is_valid_hostname(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    if len(host) > 253:
        return False
    return all(_HOST_LABEL_RE.fullmatch(label) for label in host.split("."))


def validate_base_url(value: str) -> str:
    """Validate BASE_URL and return it normalized (no trailing slash).

    Accepts http/https with a host or IP, optional valid port and optional
    path prefix. Rejects credentials, query string, fragment, control or
    whitespace characters and odd path segments.
    """
    if not isinstance(value, str) or not value:
        raise QrInputError("BASE_URL is empty")
    if any(ord(ch) <= 0x20 or ord(ch) >= 0x7F for ch in value):
        raise QrInputError("BASE_URL contains whitespace, control or non-ASCII characters")
    if "?" in value or "#" in value:
        raise QrInputError("BASE_URL must not contain a query string or fragment")
    if "\\" in value:
        raise QrInputError("BASE_URL must not contain backslashes")

    parts = urlsplit(value)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise QrInputError("BASE_URL must start with http:// or https://")
    if not parts.netloc:
        raise QrInputError("BASE_URL must contain a host name or IP address")
    if "@" in parts.netloc:
        raise QrInputError("BASE_URL must not contain a user name or password")
    if parts.netloc.endswith(":"):
        raise QrInputError("BASE_URL has an empty port")

    host = parts.hostname
    if not host or not _is_valid_hostname(host):
        raise QrInputError("BASE_URL has an invalid host name or IP address")
    try:
        port = parts.port
    except ValueError:
        raise QrInputError("BASE_URL has an invalid port") from None
    if port is not None and not 1 <= port <= 65535:
        raise QrInputError("BASE_URL port must be between 1 and 65535")

    path = parts.path.rstrip("/")
    if path:
        for segment in path.split("/")[1:]:
            if not _PATH_SEGMENT_RE.fullmatch(segment) or segment in (".", ".."):
                raise QrInputError(f"BASE_URL has an invalid path segment {segment!r}")

    return f"{scheme}://{parts.netloc}{path}"


def resolve_base_url(cli_value: str | None, environ: dict | None = None) -> str:
    """Priority: CLI argument > FIA01_BASE_URL > default."""
    environ = os.environ if environ is None else environ
    if cli_value:
        return cli_value
    env_value = environ.get(BASE_URL_ENV, "").strip()
    return env_value or DEFAULT_BASE_URL


def build_product_url(base_url: str, product_type: str, product_sn: str) -> str:
    if not is_valid_identifier(product_type):
        raise QrInputError("ProductType must be 1-64 characters of A-Z, a-z, 0-9 or '-'")
    if not is_valid_identifier(product_sn):
        raise QrInputError("ProductSN must be 1-64 characters of A-Z, a-z, 0-9 or '-'")
    base = validate_base_url(base_url)
    return f"{base}/{quote(product_type, safe='')}/{quote(product_sn, safe='')}"


def make_qr(url: str) -> segno.QRCode:
    # boost_error=False keeps the ECC level exactly at M.
    return segno.make(url, error=QR_ERROR, micro=False, boost_error=False)


def generate(product_type: str, product_sn: str, base_url: str, out_dir: Path) -> dict:
    url = build_product_url(base_url, product_type, product_sn)
    qr = make_qr(url)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{product_type}_{product_sn}"
    png_path = out_dir / f"{stem}.png"
    svg_path = out_dir / f"{stem}.svg"
    qr.save(str(png_path), kind="png", scale=PNG_SCALE, border=QR_BORDER)
    qr.save(str(svg_path), kind="svg", scale=SVG_SCALE, border=QR_BORDER)
    return {
        "url": url,
        "png": png_path,
        "svg": svg_path,
        "version": qr.version,
        "error": qr.error,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="FIA01 V1 Demo QR Code generator (DEMO ONLY - do not print on real products)."
    )
    parser.add_argument("--type", required=True, dest="product_type", help="Product Type, e.g. FIA01")
    parser.add_argument("--sn", required=True, dest="product_sn", help="Product S/N, e.g. 9875513-04158")
    parser.add_argument("--base-url", default=None, help=f"overrides {BASE_URL_ENV} (default {DEFAULT_BASE_URL})")
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="output directory")
    args = parser.parse_args(argv)

    try:
        result = generate(
            args.product_type,
            args.product_sn,
            resolve_base_url(args.base_url),
            Path(args.out),
        )
    except QrInputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"URL : {result['url']}")
    print(f"PNG : {result['png']}")
    print(f"SVG : {result['svg']}")
    print(f"QR  : version {result['version']}, ECC {result['error']}, quiet zone {QR_BORDER} modules")
    print("NOTE: V1 Demo QR code - do not print on real products.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
