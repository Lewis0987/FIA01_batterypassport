"""Compare state_before.json / state_after.json (v2pf_state.py) and run the final pre-commit checks.
usage (repo root): v2pf_verify.py <precommit_fix dir>   Read-only except writing into <precommit_fix dir>."""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

E = Path(sys.argv[1])
B = json.loads((E / "state_before.json").read_bytes())
A = json.loads((E / "state_after.json").read_bytes())
DIRS3 = ("reports/v2/data/browser_verification/", "reports/v2/data/refinement/", "reports/v2/data/precommit/")
L = []


def ok(name, cond, extra=""):
    L.append(f"{'OK' if cond else 'NG'}  {name}{('  ' + str(extra)) if extra else ''}")


def git(*a):
    return subprocess.run(["git", "--no-optional-locks", *a], capture_output=True).stdout.decode("utf-8")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


in3 = lambda p: p.startswith(DIRS3)
tracked = set(git("ls-files", "-z").split("\0"))

# ---- 1. the 13 CRLF evidence files
L.append("== 1. 13 個原始 CRLF 證據檔")
crlf13 = (Path("reports/v2/data/precommit/crlf_normalization_list.txt").read_text(encoding="utf-8").split())
ok("清單 13 個", len(crlf13) == 13)
for p in crlf13:
    b, a = B[p], A[p]
    L.append(f"   {p}\n      before: text={b['text']} eol={b['eol']} clean==raw={b['same']} | after: text={a['text']} "
             f"eol={a['eol']} clean==raw={a['same']} | sha256 {'不變' if a['sha256'] == b['sha256'] else '改變!'} "
             f"CRLF={a['crlf']} raw_blob={a['raw_blob'][:10]} clean_blob={a['clean_blob'][:10]}")
ok("13/13 套用新規則（text=unset, eol=unspecified）", all(A[p]["text"] == "unset" and A[p]["eol"] == "unspecified" for p in crlf13))
ok("13/13 原始 SHA256 不變", all(A[p]["sha256"] == B[p]["sha256"] for p in crlf13))
ok("13/13 Git clean filter 後的 blob = 原始 bytes 的 blob（預計提交內容與原始內容一致）", all(A[p]["same"] for p in crlf13))
ok("變更前 13/13 會被轉換（證明問題確實存在）", all(not B[p]["same"] for p in crlf13))
precommit_sums = {l.split(" *", 1)[1]: l.split(" *", 1)[0] for l in
                  Path("reports/v2/data/precommit/SHA256SUMS_evidence_snapshot.txt").read_text(encoding="utf-8").splitlines()}
ok("13/13 與 precommit/SHA256SUMS_evidence_snapshot.txt 記錄的 SHA256 相同",
   all(precommit_sums.get(p) == A[p]["sha256"] for p in crlf13))

# ---- 2. all files: bytes and commit content
L.append("== 2. 全部檔案（git ls-files -c -o --exclude-standard）")
common = sorted(set(A) & set(B))
new = sorted(set(A) - set(B))
gone = sorted(set(B) - set(A))
ok("沒有檔案消失", not gone, gone)
chg_bytes = [p for p in common if A[p]["sha256"] != B[p]["sha256"]]
ok("既有檔案 bytes 只有 .gitattributes 改變", chg_bytes == [".gitattributes"], chg_bytes)
attr_chg = [p for p in common if (A[p]["text"], A[p]["eol"]) != (B[p]["text"], B[p]["eol"])]
ok("屬性改變的檔案全部位於 3 個指定證據目錄", all(in3(p) for p in attr_chg), [p for p in attr_chg if not in3(p)][:5])
L.append(f"   屬性改變的檔案數：{len(attr_chg)}（3 個目錄內 {sum(in3(p) for p in common)} 個檔案）")
out3 = [p for p in common if not in3(p) and p != ".gitattributes"]
ok(f"3 個目錄以外的 {len(out3)} 個檔案：屬性和 clean filter 後的 blob 完全不變",
   all((A[p]["text"], A[p]["eol"], A[p]["clean_blob"]) == (B[p]["text"], B[p]["eol"], B[p]["clean_blob"]) for p in out3))
code = [p for p in common if p.startswith(("v1/", "v2/", "tools/"))]
ok(f"V1／V2／tools 程式 {len(code)} 個仍是 text=auto eol=lf", all((A[p]["text"], A[p]["eol"]) == ("auto", "lf") for p in code),
   [p for p in code if (A[p]["text"], A[p]["eol"]) != ("auto", "lf")][:5])
hist = [p for p in common if p.startswith("reports/") and not in3(p) and p in tracked]
ok(f"已提交的歷史證據 {len(hist)} 個（含 V2-A reports/v2/ui）屬性與 blob 不變", all(p in out3 for p in hist))
hist_norm = [p for p in hist if not A[p]["same"]]
L.append(f"   註：其中 {len(hist_norm)} 個已提交檔案的工作目錄是 CRLF、儲存庫中是 LF（V2-A 以前的既有狀態，本次未處理也未改變）")
untr = [p for p in A if p not in tracked]
bad = [p for p in untr if not A[p]["same"]]
ok(f"所有待提交（untracked）檔案 {len(untr)} 個：Git clean filter 不會改變 bytes", not bad, bad[:10])
bins = [p for p in A if in3(p) and p.endswith(".bin") and A[p]["crlf"] > 0]
ok(f"含 CRLF 的 .bin {len(bins)} 個（預期 200）原樣保存（SHA256 不變、clean==raw）",
   len(bins) == 200 and all(p in B and A[p]["sha256"] == B[p]["sha256"] and A[p]["same"] for p in bins))
ext = Counter(Path(p).suffix.lower() for p in untr)
L.append(f"   待提交檔案副檔名：{dict(sorted(ext.items()))}")
for sfx in (".png", ".svg", ".json", ".txt", ".md", ".py", ".mjs", ".tsv", ".patch", ".html", ".css"):
    s = [p for p in untr if p.lower().endswith(sfx)]
    if s:
        ok(f"   {sfx} {len(s)} 個：clean==raw", all(A[p]["same"] for p in s))

# ---- 3. new files
L.append("== 3. 新增檔案")
newtools = [p for p in new if "/tools/" in p and (p.startswith("reports/v2/data/browser_verification/tools/") or
                                                   p.startswith("reports/v2/data/development/tools/"))]
ok("補存工具 11 個", len(newtools) == 11, newtools)
ok("補存工具 11/11：無 CR、clean==raw", all(A[p]["cr"] == 0 and A[p]["same"] for p in newtools))
sums = dict((l.split(" *")[1], l.split(" *")[0]) for l in (E / "SHA256SUMS_tools.txt").read_text(encoding="utf-8").splitlines())
ok("補存工具 SHA256 與 SHA256SUMS_tools.txt 一致",
   all(sums.get(p.replace("reports/v2/data/", "")) == A[p]["sha256"] for p in newtools))
pf = [p for p in new if p.startswith("reports/v2/data/precommit_fix/")]
ok(f"precommit_fix/ 已存在的 {len(pf)} 個檔案：無 CR、clean==raw", all(A[p]["cr"] == 0 and A[p]["same"] for p in pf))
other_new = [p for p in new if p not in newtools and p not in pf]
ok("沒有其他非預期的新檔案", not other_new, other_new)

# ---- 4. 11 commit files + protected
L.append("== 4. 11 個待提交程式／JSON／測試／文件")
cf = dict((l.split(" *")[1], l.split(" *")[0]) for l in
          Path("reports/v2/data/precommit/SHA256SUMS_commit_files.txt").read_text(encoding="utf-8").splitlines())
ok("11/11 SHA256 與 precommit 時相同", len(cf) == 11 and all(sha(p) == h for p, h in cf.items()))
ok("11/11 clean==raw（提交內容=工作目錄 bytes）", all(A[p]["same"] for p in cf))
post = json.loads(Path("reports/v2/data/refinement/post_state.json").read_bytes())
ok("V1 18 個檔案 SHA256 與 refinement 基準相同", all(sha(k) == v for k, v in post["v1_all"].items()))
mk = [k for k, v in post["must_keep"].items() if sha(k) != v]
ok("受保護檔案只有已授權的 DATA_FORMAT.md 與基準不同", mk == ["v2/docs/DATA_FORMAT.md"], mk)
ok("V2 Mock JSON = c3dcf2a4…", sha("v2/data/products.json").startswith("c3dcf2a4"))
ev = post["evidence"]
ok(f"refinement 收尾時記錄的既有證據 {len(ev)} 個 SHA256 全部不變", all(sha(k) == v for k, v in ev.items()))
top = Counter("/".join(k.split("/")[:3]) if k.startswith("reports/v2/") else "/".join(k.split("/")[:2]) for k in ev)
L.append(f"   1336 的範圍＝refinement 開始前 reports/ 下的全部檔案（不含 refinement/ 本身）：{dict(sorted(top.items()))}")

# ---- 5. git
L.append("== 5. Git")
g = post["git"]
ok("HEAD = 5f88987…", git("rev-parse", "HEAD").strip() == g["head"])
ok("Branch = feature/v2-demo", git("branch", "--show-current").strip() == "feature/v2-demo")
ok("Index 沒有 staged 內容", git("diff", "--cached", "--name-only").strip() == "")
ok("Index 檔 SHA256 不變（8696431a…）", sha(".git/index") == g["index_sha256"])
ok("HEAD 上沒有 Tag", git("tag", "--points-at", "HEAD").strip() == "")
ok("分支清單不變", git("branch", "--list").strip() == g["branches"])
ok("Git config 不變", hashlib.sha256(git("config", "--local", "--list").strip().encode()).hexdigest() == g["config_sha"])
st = git("status", "--porcelain=v1", "-uall").splitlines()
m = sorted(s[3:] for s in st if s[:2] == " M")
ok("Working tree 修改 = 9 個程式檔 + .gitattributes", m == sorted([p for p in cf if p not in (
    "v2/docs/DATA_FORMAT.md", "v2/tests/test_mock_data.py")] + [".gitattributes"]), m)
ok("沒有刪除／改名／staged", all(s[:2] in (" M", "??") for s in st))
L.append("   git diff .gitattributes:\n" + "\n".join("      " + x for x in git("diff", "--no-color", "--", ".gitattributes").splitlines()))

# ---- 6. sensitive scan of new files
L.append("== 6. 敏感資訊掃描（本次新增檔案）")
RX = {"email": rb"[\w.+-]+@[\w-]+\.[\w.]+", "user_home": rb"(?i)c:[\\/]+users[\\/]", "secret": rb"(?i)password|passwd|api[_-]?key|token|set-cookie",
      "private_ip": rb"\b(10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+)\b", "scratchpad": rb"(?i)appdata[\\/]+local[\\/]+temp"}
for p in newtools + pf:
    b = Path(p).read_bytes()
    h = {k: len(re.findall(v, b)) for k, v in RX.items() if re.search(v, b)}
    if h:
        L.append(f"   {p}: {h}")
L.append("   （未列出的檔案：無命中）")

# ---- 7. processes / ports
L.append("== 7. 程序與 Port")
ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                     "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|remote-debugging-port' } | ForEach-Object { $_.ProcessId }"],
                    capture_output=True, text=True).stdout.strip()
ok("沒有 uvicorn／CDP 瀏覽器程序", ps == "", ps)
net = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True).stdout
ok("Port 8000/8001/9341–9344 沒有連線", not [l for l in net.splitlines() if re.search(r":(8000|8001|934[1-4])\s", l)])

n_ng = sum(l.lstrip().startswith("NG") for l in L)
L.append(f"\nSUMMARY: {sum(l.lstrip().startswith('OK') for l in L)} OK / {n_ng} NG")
(E / "FINAL_CHECK.txt").write_bytes(("\n".join(L) + "\n").encode())
print("\n".join(L))
