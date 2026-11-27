"""QR generator tests (D-01, D-13, T-07, T-09, T-10, T-11, rule consistency)."""

import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import zxingcpp
from PIL import Image

from v1.app.models import is_valid_identifier as model_is_valid
from v1.tests.svg_qr import (
    UnsupportedSvgError,
    matrix_to_image,
    parse_segno_svg,
    segno_matrix_with_border,
)
from tools import gen_qr

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GEN_QR = PROJECT_ROOT.parent / "tools" / "gen_qr.py"
EXPECTED = "http://localhost:8000/FIA01/9875513-04158"


def decode(image: Image.Image) -> list[str]:
    return [r.text for r in zxingcpp.read_barcodes(image) if r.format == zxingcpp.BarcodeFormat.QRCode]


@pytest.fixture
def generated(tmp_path):
    return gen_qr.generate("FIA01", "9875513-04158", "http://localhost:8000", tmp_path)


# D-01 PNG Decode Verification
def test_D01_png_decode(generated):
    assert generated["url"] == EXPECTED
    png = generated["png"]
    assert png.name == "FIA01_9875513-04158.png"
    with Image.open(png) as img:
        assert img.format == "PNG"
        img.verify()
    with Image.open(png) as img:
        assert decode(img) == [EXPECTED]


def test_D01_qr_parameters(generated):
    assert generated["error"] == "M"
    qr = gen_qr.make_qr(EXPECTED)
    with Image.open(generated["png"]) as img:
        size = (qr.symbol_size(border=0)[0] + 2 * 4) * 10  # quiet zone 4, scale 10
        assert img.size == (size, size)


# D-01 / T-07 SVG Matrix + SVG Decode Verification
def test_D01_svg_well_formed(generated):
    root = ET.parse(generated["svg"]).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"


def test_D01_svg_matrix_matches_segno(generated):
    matrix = parse_segno_svg(generated["svg"].read_bytes())
    expected = segno_matrix_with_border(gen_qr.make_qr(EXPECTED), border=4)
    assert matrix == expected


def test_T07_svg_decode(generated):
    matrix = parse_segno_svg(generated["svg"].read_bytes())
    assert decode(matrix_to_image(matrix)) == [EXPECTED]


@pytest.mark.parametrize(
    "svg",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg" width="21" height="21"><path d="M4 4.5h7v1"/></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg" width="21" height="21"><path d="M4 4.5h7L3 3"/></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg" width="21" height="21"><path transform="rotate(90)" d="M4 4.5h7"/></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg" width="21" height="21"><rect/><path d="M4 4.5h7"/></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg" width="21" height="21"><path d="M4 4h7"/></svg>',
    ],
    ids=["cmd_v", "cmd_L", "rotate", "extra_element", "misaligned"],
)
def test_T07_svg_parser_fails_loudly_on_unsupported_input(svg):
    with pytest.raises(UnsupportedSvgError):
        parse_segno_svg(svg)


def test_svg_parser_rejects_malformed_xml():
    with pytest.raises(ET.ParseError):
        parse_segno_svg(b"<svg><path d='M0 0'></svg>")


# D-13 configurable BASE_URL incl. path prefix
@pytest.mark.parametrize(
    "base, expected",
    [
        ("http://localhost:8000", "http://localhost:8000/FIA01/9875513-04158"),
        ("http://localhost:8000/", "http://localhost:8000/FIA01/9875513-04158"),
        ("https://pp.etica.tw", "https://pp.etica.tw/FIA01/9875513-04158"),
        ("https://pp.etica.tw/label", "https://pp.etica.tw/label/FIA01/9875513-04158"),
        ("https://pp.etica.tw/label/", "https://pp.etica.tw/label/FIA01/9875513-04158"),
        ("http://192.168.0.10:8000", "http://192.168.0.10:8000/FIA01/9875513-04158"),
        ("http://[::1]:8000", "http://[::1]:8000/FIA01/9875513-04158"),
        ("HTTPS://pp.etica.tw", "https://pp.etica.tw/FIA01/9875513-04158"),
    ],
)
def test_D13_url_building(base, expected):
    assert gen_qr.build_product_url(base, "FIA01", "9875513-04158") == expected


@pytest.mark.parametrize("base", ["https://pp.etica.tw/label", "http://192.168.0.10:8000"])
def test_D13_generated_qr_decodes_to_configured_url(tmp_path, base):
    result = gen_qr.generate("FIA01", "9875513-04158", base, tmp_path)
    with Image.open(result["png"]) as img:
        assert decode(img) == [f"{base}/FIA01/9875513-04158"]
    assert decode(matrix_to_image(parse_segno_svg(result["svg"].read_bytes()))) == [result["url"]]


# T-09 priority CLI > env > default
def test_T09_priority():
    env = {"FIA01_BASE_URL": "https://env.example"}
    assert gen_qr.resolve_base_url("https://cli.example", env) == "https://cli.example"
    assert gen_qr.resolve_base_url(None, env) == "https://env.example"
    assert gen_qr.resolve_base_url(None, {}) == "http://localhost:8000"
    assert gen_qr.resolve_base_url(None, {"FIA01_BASE_URL": "  "}) == "http://localhost:8000"


def run_cli(args, cwd, env_extra=None):
    env = {k: v for k, v in os.environ.items() if k not in ("FIA01_BASE_URL", "FIA01_DATA_FILE")}
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(GEN_QR), *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=60
    )


def test_T09_priority_via_cli(tmp_path):
    out = str(tmp_path / "qr")
    r = run_cli(["--type", "FIA01", "--sn", "A-1", "--out", out], tmp_path, {"FIA01_BASE_URL": "https://env.example"})
    assert r.returncode == 0 and "URL : https://env.example/FIA01/A-1" in r.stdout
    r = run_cli(["--type", "FIA01", "--sn", "A-1", "--out", out, "--base-url", "https://cli.example"],
                tmp_path, {"FIA01_BASE_URL": "https://env.example"})
    assert "URL : https://cli.example/FIA01/A-1" in r.stdout
    r = run_cli(["--type", "FIA01", "--sn", "A-1", "--out", out], tmp_path)
    assert "URL : http://localhost:8000/FIA01/A-1" in r.stdout


# T-10 invalid BASE_URL / identifiers
@pytest.mark.parametrize(
    "base",
    [
        "", "localhost:8000", "ftp://pp.etica.tw", "javascript:alert(1)", "http://", "http:///path",
        "http://user:pass@pp.etica.tw", "http://user@pp.etica.tw", "https://pp.etica.tw/?a=1",
        "https://pp.etica.tw?x", "https://pp.etica.tw#frag", "https://pp.etica.tw/label#",
        "http://pp.etica.tw:0", "http://pp.etica.tw:70000", "http://pp.etica.tw:abc", "http://pp.etica.tw:",
        "http://pp etica.tw", "http://pp.etica.tw/la bel", "http://pp.etica.tw/\x00", "http://pp.etica.tw\n",
        "http://pp.etica.tw/../x", "http://pp.etica.tw/a//b", "http://pp.etica.tw/%2e%2e", "http://-bad-.tw",
        "http://pp..etica.tw", "http://pp.etica.tw\\label", "http://ｐｐ.etica.tw", "http://pp.etica.tw/標籤",
    ],
)
def test_T10_invalid_base_url_rejected(base):
    with pytest.raises(gen_qr.QrInputError):
        gen_qr.validate_base_url(base)


def test_T10_cli_rejects_invalid_base_url_and_writes_nothing(tmp_path):
    out = tmp_path / "qr"
    r = run_cli(["--type", "FIA01", "--sn", "A-1", "--out", str(out), "--base-url", "https://x.tw/?q=1"], tmp_path)
    assert r.returncode == 2 and "ERROR" in r.stderr
    assert not out.exists() or not any(out.iterdir())


@pytest.mark.parametrize("ptype, sn", [("FIA 01", "A-1"), ("FIA01", "A/1"), ("", "A-1"), ("FIA01", "A" * 65)])
def test_T10_invalid_identifier_rejected(ptype, sn):
    with pytest.raises(gen_qr.QrInputError):
        gen_qr.build_product_url("http://localhost:8000", ptype, sn)


# T-11 standalone: no app import, no JSON, no server
def test_T11_runs_without_app_json_or_server(tmp_path):
    # Copy only the script to an empty folder: no app package, no data dir.
    isolated = tmp_path / "isolated"
    isolated.mkdir()
    script = isolated / "gen_qr.py"
    script.write_text(GEN_QR.read_text(encoding="utf-8"), encoding="utf-8")
    out = isolated / "out"
    env = {k: v for k, v in os.environ.items() if k not in ("FIA01_BASE_URL", "PYTHONPATH")}
    env["FIA01_DATA_FILE"] = str(tmp_path / "does-not-exist.json")
    r = subprocess.run(
        [sys.executable, "-I", str(script), "--type", "FIA01", "--sn", "0000000-00000", "--out", str(out)],
        cwd=isolated, env=env, capture_output=True, text=True, timeout=60,
    )
    assert r.returncode == 0, r.stderr
    assert (out / "FIA01_0000000-00000.png").exists() and (out / "FIA01_0000000-00000.svg").exists()


def test_T11_module_imports_no_app_or_fastapi():
    code = (
        "import sys; sys.path.insert(0, r'%s'); import gen_qr; "
        "bad = [m for m in sys.modules if m == 'app' or m.startswith(('app.', 'fastapi', 'starlette', 'uvicorn'))]; "
        "print(bad); sys.exit(1 if bad else 0)" % str(GEN_QR.parent)
    )
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    source = GEN_QR.read_text(encoding="utf-8")
    for forbidden in ("import app", "from app", "import json", "open(", "read_text"):
        assert forbidden not in source


# Type / S/N rule consistency between app/models.py and tools/gen_qr.py
CONSISTENCY_INPUTS = [
    "FIA01", "9875513-04158", "a", "-", "A" * 64, "A" * 65, "", " ", "FIA 01", "FIA_01", "FIA.01",
    "FIA/01", "..", "%2e", "<x>", "９８７", "Ａ", "é", "A\n", "\nA", "A\t", "A-", "-A", "TEST02",
]


@pytest.mark.parametrize("value", CONSISTENCY_INPUTS)
def test_identifier_rules_consistent(value):
    assert model_is_valid(value) == gen_qr.is_valid_identifier(value)


def test_identifier_rules_cover_both_outcomes():
    results = {model_is_valid(v) for v in CONSISTENCY_INPUTS}
    assert results == {True, False}
