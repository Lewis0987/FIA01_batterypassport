"""Supplementary checks for the 3 FAIL rows of http_checks.txt (original rows kept unchanged)."""
import json, re, sys
from pathlib import Path
import httpx
ROOT = Path(r"D:\lewis_ProJ\FIA01"); OUT = Path(sys.argv[1])
v1 = json.loads((ROOT / "v1/data/products.json").read_text(encoding="utf-8"))
v2 = json.loads((ROOT / "v2/data/products.json").read_text(encoding="utf-8"))
L = []
# A. traversal page: only the escaped echo of the visitor's own path; no data-file content of V1 or V2
markers = ['"product_sn"', '"label_date"', '"voltage_unit"', '"ul_status"', '"is_mock_data"', "is_mock_data", "MOCK-MODEL",
           "Mock", "Demo document", "mAh", 'data-field="voltage"', "Traceback", "D:\\", "lewis_ProJ"]
for ver, port in (("V1", 8000), ("V2", 8001)):
    r = httpx.get(f"http://127.0.0.1:{port}/FIA01/9875513-04158/../../data/products.json", timeout=10)
    dd = re.findall(r"<dd[^>]*>([^<]*)</dd>", r.text)
    hits = [m for m in markers if m in r.text]
    ok = r.status_code == 404 and r.url.path == "/data/products.json" and not hits and r.text.count("products.json") == 1 and "products.json" in dd
    L.append(f"{'PASS' if ok else 'FAIL'}\t{ver}\ttraversal (client-normalized) re-judged\tsent_path={r.url.path} status={r.status_code} "
             f"echoed_dd={dd} 'products.json' occurrences={r.text.count('products.json')} (only the echo) data_markers={hits}")
# B. V2 Mock values on V1 pages, excluding strings that are V1's own data
v1_own = {str(v) for rec in v1 for v in rec.values() if isinstance(v, str)}
vals = {str(v) for rec in v2 for k, v in rec.items() if isinstance(v, str)} | {i for rec in v2 for v in rec.values() if isinstance(v, list) for i in v}
vals = sorted(v for v in vals if len(v) >= 6 and not re.fullmatch(r"[0-9.]+", v) and v not in v1_own)
leaks = []
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10) as c:
    for rec in v1:
        for q in ("", "?lang=en", "?lang=zh-TW"):
            t = c.get(f"/FIA01/{rec['product_sn']}{q}").text
            leaks += [(rec["product_sn"], q, v) for v in vals if v in t]
excluded = sorted({str(v) for rec in v2 for v in rec.values() if isinstance(v, str)} & v1_own)
L.append(f"{'PASS' if not leaks else 'FAIL'}\tV1\tno V2-only Mock value on any V1 page (re-judged)\tchecked={len(vals)} strings x 5 SN x 3 lang; "
         f"excluded as V1's own data={[e for e in excluded if len(e) >= 6]} leaks={leaks[:3]}")
L.append("NOTE\tV1\t'2026-12-01' is V1 04159 label_date (v1/data/products.json line 15); the same string is V2 04159 label_date and V2 04162 manufacturing_date (Mock).")
(OUT / "http_checks_fail_analysis.txt").write_bytes(("\n".join(L) + "\n").encode())
print("\n".join(L))
