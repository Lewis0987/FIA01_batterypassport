"""V2-B Browser/RWD verification: read-only consistency check (pre / post).

usage: v2b_bv_check.py pre|post <evidence dir>
pre : records SHA256 of V2-B code, V1, protected files, QR output, every existing evidence file, Git state.
post: re-computes the same and compares with the pre record (and with the development-phase records).
Writes only into <evidence dir>. Uses git --no-optional-locks read-only commands only.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\lewis_ProJ\FIA01")
mode, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()
DEV = ROOT / "reports/v2/data/development"

V2B_MOD = ["v2/app/i18n.py", "v2/app/models.py", "v2/app/presentation.py", "v2/app/static/css/label.css",
           "v2/app/templates/label.html", "v2/data/products.json", "v2/tests/test_ui_v2.py",
           "v2/tests/test_version_isolation.py"]
V2B_NEW = ["v2/docs/DATA_FORMAT.md", "v2/tests/test_mock_data.py"]
PROTECTED = ["tools/gen_qr.py", "v2/app/repository.py", "v2/app/config.py", "v2/app/main.py",
             "v2/app/templates/base.html", "v2/app/templates/error.html", "v2/app/templates/_icons.html",
             "requirements.txt", "requirements-dev.txt", "requirements-lock.txt", "pytest.ini", "README.md",
             ".gitattributes", ".gitignore", "v1/data/products.json"]


def g(*a):
    r = subprocess.run(["git", "--no-optional-locks", *a], cwd=ROOT, capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")


def files_under(rel, skip=()):
    base = ROOT / rel
    out = []
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            r = p.relative_to(ROOT).as_posix()
            if not any(r.startswith(s) for s in skip):
                out.append(r)
    return out


def collect():
    rec = {}
    groups = {
        "v2b_code": V2B_MOD + V2B_NEW,
        "v1_all": files_under("v1"),
        "v2_all": files_under("v2"),
        "protected": PROTECTED,
        "qr_output": files_under("output"),
    }
    for k, lst in groups.items():
        rec[k] = {p: sha((ROOT / p).read_bytes()) for p in lst}
    ev = files_under("reports", skip=("reports/v2/data/browser_verification",))
    rec["evidence"] = {p: sha((ROOT / p).read_bytes()) for p in ev}
    git = {}
    for name, args in (("branch", ("rev-parse", "--abbrev-ref", "HEAD")), ("head", ("rev-parse", "HEAD")),
                       ("status", ("status", "--porcelain=v1", "--untracked-files=all", "--", "v1", "v2", "tools",
                                   "output", "README.md", "pytest.ini", "requirements.txt", "requirements-dev.txt",
                                   "requirements-lock.txt", ".gitattributes", ".gitignore")),
                       ("cached", ("diff", "--cached", "--name-only")),
                       ("tags", ("tag", "--points-at", "HEAD")), ("branches", ("branch", "--list"))):
        rc, out = g(*args)
        git[name] = out.strip()
    git["index_sha256"] = sha((ROOT / ".git/index").read_bytes())
    git["index_lock_exists"] = (ROOT / ".git/index.lock").exists()
    rec["git"] = git
    rc, diff = g("diff", "--", *V2B_MOD)
    rec["diff_sha256"] = sha(diff.encode())
    rec["diff_equals_dev_patch"] = diff.encode() == (DEV / "git_diff.patch").read_bytes()
    return rec


rec = collect()
if mode == "pre":
    (OUT / "pre_state.json").write_bytes(json.dumps(rec, indent=1, ensure_ascii=False).encode() + b"\n")
    L = ["# V2-B Browser/RWD verification - pre check (read-only)", ""]
    L.append("## Git")
    for k, v in rec["git"].items():
        L.append(f"{k}: {v}")
    L += ["", "## V2-B code (8 modified + 2 new) SHA256"]
    L += [f"{h} *{p}" for p, h in rec["v2b_code"].items()]
    L.append(f"git diff (8 modified) == development/git_diff.patch: {rec['diff_equals_dev_patch']}")
    nf = (DEV / "new_files_content.txt").read_bytes().decode("utf-8")
    for p in V2B_NEW:
        body = (ROOT / p).read_bytes().decode("utf-8")
        L.append(f"{p} content contained verbatim in development/new_files_content.txt: {body in nf}")
    L += ["", "## Protected files SHA256"] + [f"{h} *{p}" for p, h in rec["protected"].items()]
    L += ["", f"## V1 files: {len(rec['v1_all'])}"] + [f"{h} *{p}" for p, h in rec["v1_all"].items()]
    L += ["", f"## QR output (must not be overwritten): {len(rec['qr_output'])}"] + [f"{h} *{p}" for p, h in rec["qr_output"].items()]
    L += ["", f"## Existing evidence files under reports/ (excluding this folder): {len(rec['evidence'])}",
          f"manifest sha256: {sha(json.dumps(rec['evidence'], sort_keys=True).encode())}"]
    (OUT / "pre_check.txt").write_bytes(("\n".join(L) + "\n").encode())
    print("\n".join(L[:40]))
else:
    pre = json.loads((OUT / "pre_state.json").read_bytes())
    res = []

    def chk(name, ok, detail=""):
        res.append(f"{'OK' if ok else 'FAIL'}\t{name}\t{detail}")

    for k in ("v2b_code", "v1_all", "v2_all", "protected", "qr_output", "evidence"):
        a, b = pre[k], rec[k]
        changed = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
        chk(f"{k}: identical before/after ({len(b)} files)", not changed, f"changed={changed[:10]}")
    for k in ("branch", "head", "status", "cached", "tags", "branches", "index_sha256", "index_lock_exists"):
        chk(f"git {k} unchanged", pre["git"][k] == rec["git"][k], repr(rec["git"][k])[:120])
    chk("git diff --cached empty", rec["git"]["cached"] == "")
    chk("git diff (8 modified) == development/git_diff.patch", rec["diff_equals_dev_patch"])
    chk("v1/data/products.json == a18b5f53...", rec["protected"]["v1/data/products.json"].startswith("a18b5f53fdd0ab40"))
    chk("v2/data/products.json == c3dcf2a4... (fixed V2-B baseline)",
        rec["v2b_code"]["v2/data/products.json"] == "c3dcf2a49bc7d0c23faeebf6be22a32486a1b2679d97476561ab56335fc568b3")
    chk("tools/gen_qr.py == 590953e4... (R3)",
        rec["protected"]["tools/gen_qr.py"] == "590953e48ed8ed5cf12e5f44b96719d6baa5d350f41caf0c2e7223a207b54255")
    (OUT / "post_check.txt").write_bytes(("\n".join(res) + "\n").encode())
    print("\n".join(res))
