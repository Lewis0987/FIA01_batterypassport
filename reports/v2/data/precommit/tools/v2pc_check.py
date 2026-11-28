"""V2-B pre-commit read-only check. usage: v2pc_check.py <out dir>  (run from repo root)
Writes only into <out dir>. Git is used read-only (--no-optional-locks; hash-object without -w)."""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(sys.argv[1])
REF = ROOT / "reports/v2/data/refinement/post_state.json"
post = json.loads(REF.read_text(encoding="utf-8"))
L = []
OWN = {"precommit_check.txt", "evidence_inventory.json", "SHA256SUMS_evidence_snapshot.txt", "commit_files.json", "SHA256SUMS_commit_files.txt", "crlf_normalization_list.txt"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a, inp=None):
    r = subprocess.run(["git", "--no-optional-locks", *a], capture_output=True, input=inp)
    return r.stdout.decode("utf-8", "replace")


def ok(name, cond, extra=""):
    L.append(f"{'OK  ' if cond else 'NG  '} {name}{('  ' + extra) if extra else ''}")
    return cond


# ---------------------------------------------------------------- 1. files to commit
EXP_M = ["v2/app/i18n.py", "v2/app/models.py", "v2/app/presentation.py", "v2/app/static/css/label.css",
         "v2/app/templates/base.html", "v2/app/templates/label.html", "v2/data/products.json",
         "v2/tests/test_ui_v2.py", "v2/tests/test_version_isolation.py"]
EXP_A = ["v2/docs/DATA_FORMAT.md", "v2/tests/test_mock_data.py"]
st = git("status", "--porcelain=v1", "-uall").splitlines()
code = [s for s in st if not s[3:].startswith("reports/")]
mod = sorted(s[3:] for s in code if s[:2] == " M")
new = sorted(s[3:] for s in code if s[:2] == "??")
other = [s for s in code if s[:2] not in (" M", "??")]
L.append("== 1. 待提交檔案（reports/ 以外）")
ok("修改 9 個 = 預期清單", mod == sorted(EXP_M), str(mod))
ok("新增 2 個 = 預期清單", new == sorted(EXP_A), str(new))
ok("沒有其他狀態（刪除/改名/staged）", not other, str(other))
rows = []
for p in sorted(EXP_M + EXP_A):
    b = (ROOT / p).read_bytes()
    filt = git("hash-object", f"--path={p}", p).strip()
    raw = git("hash-object", "--no-filters", p).strip()
    attr = git("check-attr", "text", "eol", "--", p).replace("\n", " ; ").strip()
    rows.append(dict(path=p, status="M" if p in EXP_M else "A", size=len(b), sha256=sha(p), cr=b.count(b"\r"),
                     norm_same=filt == raw, attr=attr))
L.append("status\tsize\tCR\tgit正規化後bytes相同\tsha256\tpath")
for r in rows:
    L.append(f"{r['status']}\t{r['size']}\t{r['cr']}\t{r['norm_same']}\t{r['sha256']}\t{r['path']}")
ok("11 個檔案都沒有 CR，Git 正規化不會改變 bytes", all(r["cr"] == 0 and r["norm_same"] for r in rows))
(OUT / "SHA256SUMS_commit_files.txt").write_bytes(
    "".join(f"{r['sha256']} *{r['path']}\n" for r in rows).encode())
(OUT / "commit_files.json").write_bytes(json.dumps(rows, ensure_ascii=False, indent=1).encode() + b"\n")

# ---------------------------------------------------------------- 2. same code as the 571 PASS baseline
L.append("== 2. 與 571 PASS 驗收基準（refinement/post_state.json）比對")
v2_all = post["v2_all"]
diffs = []
for p in EXP_M + ["v2/tests/test_mock_data.py"]:
    k = next((k for k in v2_all if k.replace("\\", "/").endswith(p.split("v2/", 1)[1]) or k.replace("\\", "/") == p), None)
    base = v2_all.get(k) if k else post["must_keep"].get(p)
    if base is None:
        diffs.append(f"{p}: 基準中找不到")
    elif base != sha(p):
        diffs.append(f"{p}: {base[:12]} -> {sha(p)[:12]}")
ok("10 個程式／測試／JSON 檔與 571 PASS 時的 SHA256 完全相同", not diffs, "; ".join(diffs))
# whole v2 tree except the doc
cur_v2 = {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in (ROOT / "v2").rglob("*")
          if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}
base_v2 = {k.replace("\\", "/"): v for k, v in v2_all.items()}
chg = sorted(k for k in set(cur_v2) | set(base_v2) if cur_v2.get(k) != base_v2.get(k))
ok("v2/ 全部檔案相較基準只有 DATA_FORMAT.md 改變", chg == ["v2/docs/DATA_FORMAT.md"], str(chg))

# ---------------------------------------------------------------- 3. V1 / protected / Mock JSON
L.append("== 3. V1 與受保護檔案")
cur_v1 = {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in (ROOT / "v1").rglob("*")
          if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}
base_v1 = {k.replace("\\", "/"): v for k, v in post["v1_all"].items()}
ok(f"V1 {len(cur_v1)} 個檔案 SHA256 與基準相同", cur_v1 == base_v1)
ok("V1 在 Git 中沒有任何變更", not [s for s in st if s[3:].startswith("v1/")])
mk = {k.replace("\\", "/"): v for k, v in post["must_keep"].items()}
bad = [k for k, v in mk.items() if sha(ROOT / k) != v]
ok(f"受保護檔案 {len(mk)} 個中，只有本次授權的 DATA_FORMAT.md 改變", bad == ["v2/docs/DATA_FORMAT.md"], str(bad))
ok("V2 Mock JSON 固定基準 c3dcf2a4… 不變", sha("v2/data/products.json").startswith("c3dcf2a4"), sha("v2/data/products.json"))
ok("V1 JSON a18b5f53… 不變", sha("v1/data/products.json").startswith("a18b5f53"))
qr = {k.replace("\\", "/"): v for k, v in post["qr_output"].items()}
ok(f"QR 輸出 {len(qr)} 個檔案不變", all(sha(ROOT / k) == v for k, v in qr.items()))

# ---------------------------------------------------------------- 4. Git state
L.append("== 4. Git 狀態")
g = post["git"]
ok("HEAD = 5f88987", git("rev-parse", "HEAD").strip() == g["head"] == "5f88987acb77380af792a8d5eef90944d6c19762")
ok("Branch = feature/v2-demo", git("branch", "--show-current").strip() == "feature/v2-demo")
ok("Index 沒有 staged 內容", git("diff", "--cached", "--name-only").strip() == "")
idx = sha(ROOT / ".git/index")
ok("Index 檔 SHA256 與基準相同", idx == g["index_sha256"], idx[:16])
ok("沒有 index.lock", not (ROOT / ".git/index.lock").exists())
ok("HEAD 上沒有 Tag", git("tag", "--points-at", "HEAD").strip() == "")
L.append("    tags: " + (git("tag", "--list").strip().replace("\n", ", ") or "(none)"))
ok("分支清單不變", git("branch").strip() == g["branches"].strip())
cfg = git("config", "--local", "--list").strip()
ok("Git config 不變（與 v2r_check 相同算法：sha256(config --local --list)）", hashlib.sha256(cfg.encode()).hexdigest() == g["config_sha"])

# ---------------------------------------------------------------- 5. evidence
L.append("== 5. 驗收證據")
DIRS = ["reports/v2/data/development", "reports/v2/data/browser_verification", "reports/v2/data/refinement",
        "reports/v2/ui/final_post_commit", "reports/v2/data/precommit"]
EMAIL = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SENS = {
    "user_home_path": re.compile(rb"(?i)c:[\\/]+users[\\/]+|/c/users/"),
    "username_water": re.compile(rb"(?i)\bwater\b"),
    "secret_word": re.compile(rb"(?i)(password|passwd|secret|api[_-]?key|token|authorization:|cookie:|set-cookie:)"),
    "private_ip": re.compile(rb"\b(10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)\b"),
    "private_key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
TEXT_EXT = {".tsv", ".txt", ".md", ".json", ".py", ".mjs", ".js", ".patch", ".log", ".html", ".css", ".csv", ".svg"}
summary, detail = [], []
evid = {}
for d in DIRS:
    files = [p for p in sorted((ROOT / d).rglob("*")) if p.is_file()]
    if d.endswith("precommit"):  # exclude files this script is writing now
        files = [p for p in files if p.name not in OWN]
    size = sum(p.stat().st_size for p in files)
    ext = Counter(p.suffix.lower() for p in files)
    crlf_files, cr_any, norm_change, hits = [], [], [], Counter()
    hit_files = {}
    for p in files:
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        b = p.read_bytes()
        evid[rel] = hashlib.sha256(b).hexdigest()
        if b"\r" in b:
            cr_any.append(rel)
            if b"\r\n" in b:
                crlf_files.append(rel)
        filt = git("hash-object", f"--path={rel}", "--stdin", inp=b).strip()
        raw = hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
        if filt != raw:
            norm_change.append(rel)
        for m in EMAIL.findall(b):
            hits["email:" + m.decode("latin1")] += 1
            hit_files.setdefault("email:" + m.decode("latin1"), rel)
        for k, rx in SENS.items():
            if rx.search(b):
                hits[k] += 1
                hit_files.setdefault(k, rel)
    bins = [r for r in evid if r.startswith(d) and r.endswith(".bin")]
    bins_crlf = [r for r in bins if r in crlf_files]
    text_cr = [r for r in cr_any if Path(r).suffix.lower() in TEXT_EXT]
    summary.append(dict(dir=d, files=len(files), bytes=size, ext=dict(ext), bin=len(bins), bin_with_crlf=len(bins_crlf),
                        text_with_cr=text_cr, files_with_cr=len(cr_any), git_norm_would_change=norm_change,
                        sensitive=dict(hits), sensitive_example=hit_files))
(OUT / "crlf_normalization_list.txt").write_bytes("".join(r + "\n" for s in summary for r in s["git_norm_would_change"]).encode())
(OUT / "evidence_inventory.json").write_bytes(json.dumps(summary, ensure_ascii=False, indent=1).encode() + b"\n")
for s in summary:
    L.append(f"-- {s['dir']}: {s['files']} files, {s['bytes']} bytes, ext={s['ext']}")
    L.append(f"   .bin {s['bin']} 個（含 CRLF 的 {s['bin_with_crlf']} 個）；含 CR 的檔案 {s['files_with_cr']} 個；"
             f"含 CR 的文字檔 {len(s['text_with_cr'])} 個 {s['text_with_cr'][:5]}")
    ok(f"   {s['dir']}: Git 正規化不會改變任何檔案 bytes", not s["git_norm_would_change"], str(s["git_norm_would_change"][:10]))
    L.append(f"   敏感資訊掃描: {s['sensitive'] or '無命中'}  {s['sensitive_example'] or ''}")
(OUT / "SHA256SUMS_evidence_snapshot.txt").write_bytes("".join(f"{v} *{k}\n" for k, v in sorted(evid.items())).encode())
# existing evidence unchanged vs refinement post_state
pe = {k.replace("\\", "/"): v for k, v in post["evidence"].items()}
changed = [k for k, v in pe.items() if evid.get(k, (ROOT / k).exists() and sha(ROOT / k)) != v]
ok(f"refinement 收尾時記錄的既有證據 {len(pe)} 個檔案全部未變", not changed, str(changed[:5]))
ref_sums = ROOT / "reports/v2/data/refinement/SHA256SUMS.txt"
bad = []
for line in ref_sums.read_text(encoding="utf-8").splitlines():
    h, p = line.split(" *", 1)
    if sha(ROOT / "reports/v2/data/refinement" / p) != h:
        bad.append(p)
ok("refinement/SHA256SUMS.txt 逐檔驗證", not bad, f"{len(bad)} mismatch")

# ---------------------------------------------------------------- 6. tools kept for reproduction
L.append("== 6. 驗收腳本保存")
SP = Path(sys.argv[2])
tools = ROOT / "reports/v2/data/refinement/tools"
for t in sorted(tools.iterdir()):
    s = SP / t.name
    ok(f"refinement/tools/{t.name} = 實際執行版本", s.exists() and sha(s) == sha(t))
for name in ["v2b_cdp.mjs", "v2b_http.py", "v2b_http_supp.py", "v2b_qr_update.py", "v2b_rwd_analyze.py",
             "v2b_tr_recheck.py", "v2b_tr_final.py", "v2b_compare.py", "v2b_bv_check.py", "v2b_cleanup_check.py",
             "make_mock.py"]:
    hit = [str(p.relative_to(ROOT)) for p in (ROOT / "reports").rglob(name)]
    L.append(f"    {'已保存' if hit else '未保存於 reports/'}\t{name}\t{hit}")

# ---------------------------------------------------------------- 7. processes / ports
L.append("== 7. 程序與 Port")
ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                     "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|remote-debugging-port|v2r_|v2b_|FIA01\\\\v[12]' -and $_.ProcessId -ne $PID } | ForEach-Object { \"$($_.ProcessId) $($_.Name)\" }"],
                    capture_output=True, text=True).stdout.strip()
ok("沒有 uvicorn／CDP 瀏覽器／驗收腳本殘留程序", ps == "", ps)
net = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True).stdout
used = [l.strip() for l in net.splitlines() if re.search(r":(8000|8001|934[1-4])\s", l)]
ok("Port 8000/8001/9341–9344 沒有使用中的連線", not used, str(used))

ng = sum(l.lstrip().startswith("NG") for l in L)
L.append(f"\nSUMMARY: {sum(l.lstrip().startswith('OK') for l in L)} OK / {ng} NG")
(OUT / "precommit_check.txt").write_bytes(("\n".join(L) + "\n").encode())
print("\n".join(L))
