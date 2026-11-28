"""V2-B Mock-notice refinement: read-only consistency check (pre / post).

usage: v2r_check.py pre|post <evidence dir>
pre : SHA256 of all V1/V2 files, protected files, QR output, every existing evidence file, Git state;
      copies of the files allowed to change (before_files/) and the V2-B development diff state.
post: re-computes and compares: only the authorized files may differ; writes code_diff.patch (pre copy -> now).
Writes only into <evidence dir>. git --no-optional-locks read-only commands only.
"""
import difflib
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\lewis_ProJ\FIA01")
mode, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()
DEV = ROOT / "reports/v2/data/development"
SELF = "reports/v2/data/refinement"

ALLOWED = ["v2/app/templates/base.html", "v2/app/templates/label.html", "v2/app/i18n.py",
           "v2/app/static/css/label.css"]
ALLOWED_TESTS = ["v2/tests/test_mock_data.py", "v2/tests/test_ui_v2.py"]  # "necessary V2 Mock notice UI tests"
MUST_KEEP = ["v2/data/products.json", "v2/app/models.py", "v2/app/repository.py", "v2/app/config.py",
             "v2/app/presentation.py", "v2/app/main.py", "v2/app/templates/error.html",
             "v2/app/templates/_icons.html", "tools/gen_qr.py", "v1/data/products.json",
             "requirements.txt", "requirements-dev.txt", "requirements-lock.txt", "pytest.ini", "README.md",
             ".gitattributes", ".gitignore", "v2/docs/DATA_FORMAT.md"]
V2B_MOD = ["v2/app/i18n.py", "v2/app/models.py", "v2/app/presentation.py", "v2/app/static/css/label.css",
           "v2/app/templates/label.html", "v2/data/products.json", "v2/tests/test_ui_v2.py",
           "v2/tests/test_version_isolation.py"]


def g(*a):
    r = subprocess.run(["git", "--no-optional-locks", *a], cwd=ROOT, capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")


def files_under(rel, skip=()):
    out = []
    for p in sorted((ROOT / rel).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc" and ".pytest_cache" not in p.parts:
            r = p.relative_to(ROOT).as_posix()
            if not any(r.startswith(s) for s in skip):
                out.append(r)
    return out


def collect():
    rec = {}
    for k, lst in {"v1_all": files_under("v1"), "v2_all": files_under("v2"), "must_keep": MUST_KEEP,
                   "qr_output": files_under("output")}.items():
        rec[k] = {p: sha((ROOT / p).read_bytes()) for p in lst}
    rec["evidence"] = {p: sha((ROOT / p).read_bytes()) for p in files_under("reports", skip=(SELF,))}
    git = {}
    for name, args in (("branch", ("rev-parse", "--abbrev-ref", "HEAD")), ("head", ("rev-parse", "HEAD")),
                       ("cached", ("diff", "--cached", "--name-only")), ("tags", ("tag", "--points-at", "HEAD")),
                       ("branches", ("branch", "--list")), ("config_sha", ("config", "--local", "--list"))):
        git[name] = g(*args)[1].strip()
    git["config_sha"] = sha(git["config_sha"].encode())
    git["status"] = g("status", "--porcelain=v1", "--untracked-files=all", "--", "v1", "v2", "tools", "output")[1].strip()
    git["index_sha256"] = sha((ROOT / ".git/index").read_bytes())
    git["index_lock_exists"] = (ROOT / ".git/index.lock").exists()
    rec["git"] = git
    rec["v2b_dev_diff_equal"] = g("diff", "--", *V2B_MOD)[1].encode() == (DEV / "git_diff.patch").read_bytes()
    return rec


rec = collect()
if mode == "pre":
    (OUT / "pre_state.json").write_bytes(json.dumps(rec, indent=1, ensure_ascii=False).encode() + b"\n")
    bf = OUT / "before_files"
    for p in ALLOWED + ALLOWED_TESTS:
        (bf / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / p, bf / p)
    L = ["# V2-B Mock notice refinement - pre check (read-only)", "", "## Git"]
    L += [f"{k}: {v}" for k, v in rec["git"].items()]
    L.append(f"git diff (V2-B 8 modified) == development/git_diff.patch: {rec['v2b_dev_diff_equal']}")
    L += ["", "## Files allowed to change (copied to before_files/)"]
    L += [f"{rec['v2_all'][p]} *{p}" for p in ALLOWED + ALLOWED_TESTS]
    L += ["", "## Must stay unchanged"] + [f"{h} *{p}" for p, h in rec["must_keep"].items()]
    L += ["", f"## V1 files: {len(rec['v1_all'])}"] + [f"{h} *{p}" for p, h in rec["v1_all"].items()]
    L += ["", f"## V2 files: {len(rec['v2_all'])}"] + [f"{h} *{p}" for p, h in rec["v2_all"].items()]
    L += ["", f"## QR output: {len(rec['qr_output'])}"] + [f"{h} *{p}" for p, h in rec["qr_output"].items()]
    L += ["", f"## Existing evidence files under reports/ (excluding {SELF}): {len(rec['evidence'])}",
          f"manifest sha256: {sha(json.dumps(rec['evidence'], sort_keys=True).encode())}"]
    (OUT / "pre_check.txt").write_bytes(("\n".join(L) + "\n").encode())
    print("\n".join(L[:30]))
else:
    pre = json.loads((OUT / "pre_state.json").read_bytes())
    res = []

    def chk(name, ok, detail=""):
        res.append(f"{'OK' if ok else 'FAIL'}\t{name}\t{detail}")

    for k in ("v1_all", "must_keep", "qr_output", "evidence"):
        a, b = pre[k], rec[k]
        changed = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
        chk(f"{k}: identical before/after ({len(b)} files)", not changed, f"changed={changed[:10]}")
    a, b = pre["v2_all"], rec["v2_all"]
    changed = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
    chk("v2: only authorized files changed", set(changed) <= set(ALLOWED + ALLOWED_TESTS), f"changed={changed}")
    for k in ("branch", "head", "cached", "tags", "branches", "config_sha", "index_sha256", "index_lock_exists"):
        chk(f"git {k} unchanged", pre["git"][k] == rec["git"][k], repr(rec["git"][k])[:100])
    chk("git diff --cached empty", rec["git"]["cached"] == "")
    chk("v1/data/products.json == a18b5f53...", rec["must_keep"]["v1/data/products.json"].startswith("a18b5f53fdd0ab40"))
    chk("v2/data/products.json == c3dcf2a4... (fixed V2-B baseline)",
        rec["must_keep"]["v2/data/products.json"] == "c3dcf2a49bc7d0c23faeebf6be22a32486a1b2679d97476561ab56335fc568b3")
    chk("tools/gen_qr.py == 590953e4... (R3)",
        rec["must_keep"]["tools/gen_qr.py"] == "590953e48ed8ed5cf12e5f44b96719d6baa5d350f41caf0c2e7223a207b54255")
    patch = []
    for p in changed:
        old = (OUT / "before_files" / p).read_bytes().decode("utf-8").splitlines(keepends=True)
        new = (ROOT / p).read_bytes().decode("utf-8").splitlines(keepends=True)
        patch += difflib.unified_diff(old, new, f"a/{p}", f"b/{p}")
    (OUT / "code_diff.patch").write_bytes("".join(patch).encode())
    (OUT / "post_state.json").write_bytes(json.dumps(rec, indent=1, ensure_ascii=False).encode() + b"\n")
    L = res + ["", "## changed files (before -> after SHA256)"]
    L += [f"{a.get(p)} -> {b.get(p)} *{p}" for p in changed]
    L.append(f"code_diff.patch sha256: {sha(''.join(patch).encode())}")
    (OUT / "post_check.txt").write_bytes(("\n".join(L) + "\n").encode())
    print("\n".join(L))
