"""C0: the label generator only reads; it never writes product data, QR output or evidence,
does not import the web stack or V1, and leaves tools/gen_qr.py unchanged."""

import hashlib
import subprocess
import sys
from pathlib import Path

from labelgen.app import fields as F
from labelgen.app.layout import build_layout
from tools import gen_qr

from .conftest import BASE, KEYS, ROOT

PROTECTED = ("v1", "v2", "tools", "output", "reports")


def _tree_hashes(root=ROOT):
    out = {}
    for top in PROTECTED:
        for p in sorted((root / top).rglob("*")):
            rel = p.relative_to(root).as_posix()
            if p.is_file() and "__pycache__" not in p.parts and not rel.startswith("reports/v2c/"):
                out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def test_no_writes_to_data_qr_output_or_evidence(snapshot, font, tmp_path, monkeypatch):
    # 1) The snapshot really watches output/qr (this replaced the old precondition "the local output/qr already has
    #    files", which made a clean checkout fail): QR files written by the shared generator into a temporary tree are
    #    seen, a changed QR file is seen and an added QR file is seen.
    fake_qr = tmp_path / "root" / "output" / "qr"
    first = gen_qr.generate(KEYS[0][0], KEYS[0][1], BASE, fake_qr)
    seen = _tree_hashes(tmp_path / "root")
    assert {"output/qr/FIA01_9875513-04158.png", "output/qr/FIA01_9875513-04158.svg"} <= set(seen)
    first["png"].write_bytes(first["png"].read_bytes() + b"\0")
    changed = _tree_hashes(tmp_path / "root")
    assert changed["output/qr/FIA01_9875513-04158.png"] != seen["output/qr/FIA01_9875513-04158.png"]
    gen_qr.generate(KEYS[1][0], KEYS[1][1], BASE, fake_qr)
    assert set(_tree_hashes(tmp_path / "root")) - set(changed) == {"output/qr/FIA01_9875513-04159.png",
                                                                  "output/qr/FIA01_9875513-04159.svg"}
    # 2) The real tree. The watched output/qr is the REAL default QR output path of the shared generator, and the only
    #    function that writes QR files there (gen_qr.generate) must not be called by the label generator.
    assert gen_qr.DEFAULT_OUT_DIR == ROOT / "output" / "qr"

    def generate_forbidden(*args, **kwargs):
        raise AssertionError("tools.gen_qr.generate() was called: the label generator must not write QR files")

    monkeypatch.setattr(gen_qr, "generate", generate_forbidden)
    qr_dir_existed = gen_qr.DEFAULT_OUT_DIR.exists()
    before = _tree_hashes()
    assert "v2/data/products.json" in before
    for key in KEYS:
        for lang in ("en", "zh-TW"):
            for dpi in (203, 300, 600):
                build_layout(snapshot, *key, font=font, dpi=dpi, lang=lang, base_url=BASE, fields=F.DEFAULT_FIELDS)
    assert _tree_hashes() == before
    assert gen_qr.DEFAULT_OUT_DIR.exists() == qr_dir_existed


def test_core_imports_no_web_stack_or_v1():
    code = ("import sys, labelgen.app.layout, labelgen.app.config;"
            "print(sorted({m.split('.')[0] for m in sys.modules} & {'fastapi','starlette','uvicorn','jinja2','v1'}))")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "[]"


def test_gen_qr_unchanged():
    digest = hashlib.sha256((ROOT / "tools" / "gen_qr.py").read_bytes()).hexdigest()
    assert digest.startswith("590953e4")


def test_labelgen_lives_outside_v1_v2():
    import labelgen.app.layout as layout

    assert Path(layout.__file__).resolve().is_relative_to(ROOT / "labelgen" / "app")
