"""V2-B real HTTP checks against the running V1 (8000) and V2 (8001) loopback servers (default demo data).

usage: v2b_http.py <evidence dir>
Writes http_checks.txt and raw response headers (curl.exe -D) as .bin files with SHA256.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))
import v2b_expect as X  # noqa: E402

ROOT = Path(r"D:\lewis_ProJ\FIA01")
OUT = Path(sys.argv[1])
RAW = OUT / "http_raw"
RAW.mkdir(parents=True, exist_ok=False)
CURL = r"C:\Windows\System32\curl.exe"
SNS = ["9875513-04158", "9875513-04159", "9875513-04160", "9875513-04161", "9875513-04162"]
V1D, V2D = X.load(ROOT / "v1/data/products.json"), X.load(ROOT / "v2/data/products.json")
LEAK = ("Traceback", "DataUnavailableError", "products.json", 'File "', "record #", ".py", "D:\\", "lewis_ProJ")
SEC = {"cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer"}
MOCK = {"en": "Mock Data — every value on this page is fictitious test data, not a product claim.",
        "zh-TW": "Mock Data — 本頁所有內容皆為虛構的測試資料，不代表任何產品聲明。"}
DEMO = {"en": "V2 Demo — sample data only, not actual product information.", "zh-TW": "V2 Demo — 僅為示範資料，非正式產品資訊。"}
rows, fails = [], []


def check(ver, name, ok, detail=""):
    rows.append(f"{'PASS' if ok else 'FAIL'}\t{ver}\t{name}\t{detail}")
    if not ok:
        fails.append(name)


def field(h, name):
    m = re.search(rf'data-field="{name}">([^<]*)<', h)
    return m.group(1) if m else None


for ver, port in (("V1", 8000), ("V2", 8001)):
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", follow_redirects=False, timeout=10) as c:
        def get(path, method="GET"):
            r = c.request(method, path)
            sec = all(r.headers.get(k) == v for k, v in SEC.items()) and "noindex" in r.headers.get("x-robots-tag", "")
            return r, sec and "set-cookie" not in r.headers
        for sn in SNS:
            for q, lg in (("", "en"), ("?lang=en", "en"), ("?lang=zh-TW", "zh-TW")):
                r, sec = get(f"/FIA01/{sn}{q}")
                h = r.text
                if ver == "V1":
                    d = V1D[sn]
                    ok = (r.status_code == 200 and sec and field(h, "product_sn") == sn and field(h, "voltage") == f"{d['voltage']} V"
                          and field(h, "label_date") == d["label_date"] and "data-card=" not in h and "Mock" not in h
                          and "mock-notice" not in h)
                    check(ver, f"200 product {sn}{q}", ok, f"status={r.status_code} voltage={field(h, 'voltage')!r}")
                    continue
                rec = V2D[sn]
                exp, got = X.expected(rec), X.html_fields(h)
                bad = X.compare(exp, got)
                n_na = sum(1 for v in exp.values() if v[0] == "na")
                n_none = sum(1 for v in exp.values() if v[0] == "none")
                mock_ok = (MOCK[lg] in h and h.count('data-mock="true"') == 1) if rec.get("is_mock_data") else \
                          ("mock-notice" not in h and "Mock Data" not in h)
                ok = (r.status_code == 200 and sec and not bad and len(re.findall(r'data-card="', h)) == 8 and len(got) == 22
                      and h.count('data-state="na"') == n_na and h.count('data-state="none"') == n_none
                      and DEMO[lg] in h and mock_ok and f'<html lang="{lg}">' in h
                      and "<a " not in h.split('class="cards"')[1] and "<script" not in h.lower())
                check(ver, f"200 product {sn}{q}", ok,
                      f"status={r.status_code} fields={len(got)} na={n_na} none={n_none} mock={rec.get('is_mock_data', False)} bad={bad[:3]}")
        r, sec = get("/FIA01/9875513-04158?lang=fr")
        check(ver, "invalid lang -> en", r.status_code == 200 and '<html lang="en">' in r.text and sec)
        r, sec = get("/static/css/label.css")
        css_disk = (ROOT / ver.lower() / "app/static/css/label.css").read_bytes()
        check(ver, "CSS 200 + headers + bytes == disk file", r.status_code == 200 and r.headers["content-type"].startswith("text/css")
              and sec and r.content == css_disk, f"len={len(r.content)}")
        for path, name in (("/FIA01/0000000-00000", "404 invalid S/N"), ("/FIA99/9875513-04158", "404 wrong type"),
                           ("/FIA01/9875513-04158/../../data/products.json", "404 traversal (client-normalized)"),
                           ("/docs", "404 docs"), ("/openapi.json", "404 openapi"), ("/redoc", "404 redoc")):
            r, sec = get(path)
            leak = [m for m in LEAK if m in r.text]
            card = ('data-status="404"' in r.text) if ver == "V2" else True
            check(ver, name, r.status_code == 404 and sec and not leak and card and 'data-field="voltage"' not in r.text
                  and "Mock" not in r.text, f"status={r.status_code} leak={leak}")
        for method in ("POST", "PUT", "DELETE"):
            r, sec = get("/FIA01/9875513-04158", method)
            leak = [m for m in LEAK if m in r.text]
            check(ver, f"405 {method}", r.status_code == 405 and sec and not leak, f"status={r.status_code}")
        r, _ = get("/FIA01/0000000-00000?lang=zh-TW")
        check(ver, "404 zh-TW text", r.status_code == 404 and "查無產品資料" in r.text)

# isolation: the V2 Mock values never appear on V1 pages
mock_values = sorted({str(v) for rec in V2D.values() for k, v in rec.items()
                      if k not in ("product_sn", "product_type", "label_date", "voltage", "voltage_unit", "ul_status")
                      and isinstance(v, str)} | {i for rec in V2D.values() for v in rec.values() if isinstance(v, list) for i in v})
mock_values = [v for v in mock_values if len(v) >= 6 and not re.fullmatch(r"[0-9.]+", v)]
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10) as c:
    leaks = [(sn, v) for sn in SNS for q in ("?lang=en", "?lang=zh-TW") for v in mock_values if v in c.get(f"/FIA01/{sn}{q}").text]
check("V1", f"no V2 Mock value ({len(mock_values)} strings) on any V1 page", not leaks, f"leaks={leaks[:3]}")

rows.append("NOT TESTED\tV2\t500 on real server\tcannot be triggered without code change (authorized scope: no code change)")
rows.append("SEE\tV2\t503 on real server\tdata_update/ (fixture via FIA01_V2_DATA_FILE)")

# raw header bytes, kept as binary
raw = []
for name, url in (("v2_200_04158_en", "http://127.0.0.1:8001/FIA01/9875513-04158?lang=en"),
                  ("v2_200_04160_en", "http://127.0.0.1:8001/FIA01/9875513-04160?lang=en"),
                  ("v2_404", "http://127.0.0.1:8001/FIA01/0000000-00000"),
                  ("v2_css", "http://127.0.0.1:8001/static/css/label.css"),
                  ("v1_200_04158", "http://127.0.0.1:8000/FIA01/9875513-04158")):
    hb, bb = RAW / f"{name}.headers.bin", RAW / f"{name}.body.bin"
    p = subprocess.run([CURL, "-sS", "--max-time", "10", "-D", str(hb), "-o", str(bb), "-w", "%{http_code}", url], capture_output=True)
    hbytes = hb.read_bytes()
    raw.append(f"{hashlib.sha256(hbytes).hexdigest()} *{hb.name}\tstatus={p.stdout.decode()} crlf_lines={hbytes.count(bytes([13, 10]))} bytes={len(hbytes)}")
    raw.append(f"{hashlib.sha256(bb.read_bytes()).hexdigest()} *{bb.name}\tbytes={len(bb.read_bytes())}")
(RAW / "SHA256SUMS.txt").write_bytes(("\n".join(raw) + "\n").encode())

text = "\n".join(rows) + f"\n\nSUMMARY: {sum(r.startswith('PASS') for r in rows)} PASS, {len(fails)} FAIL, " \
       f"{sum(r.startswith('NOT TESTED') for r in rows)} NOT TESTED\n"
(OUT / "http_checks.txt").write_bytes(text.encode("utf-8"))
print(text[-900:])
print("\n".join(raw))
