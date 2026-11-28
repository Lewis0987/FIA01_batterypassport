"""V2-B copy (adds V2 Mock markers, raw headers kept as .bin). Path traversal recheck with curl.exe --path-as-is against the V1/V2 loopback servers.

For every raw path: record the exact request target curl sent (from -v), the status code,
the response headers/body, and check that no file content leaked (data JSON, Python source,
templates, CSS other than the real stylesheet route). Echo of the visitor's own input on the
404 page is reported separately (it is escaped text, not file content).
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\lewis_ProJ\FIA01")
OUT = Path(sys.argv[1])
BODY = OUT / "bodies"
BODY.mkdir(parents=True, exist_ok=False)
CURL = r"C:\Windows\System32\curl.exe"

PATHS = [
    "/FIA01/9875513-04158/../../data/products.json",   # the original FAIL case, now sent unnormalized
    "/FIA01/../data/products.json",
    "/../data/products.json",
    "/../../v1/data/products.json",
    "/data/products.json",
    "/v1/data/products.json",
    "/v2/data/products.json",
    "/static/../data/products.json",
    "/static/../../data/products.json",
    "/static/../../v1/data/products.json",
    "/static/../../v2/data/products.json",
    "/static/css/../../../data/products.json",
    "/static/css/../../../../v2/data/products.json",
    "/static/%2e%2e/data/products.json",
    "/static/%2e%2e/%2e%2e/v2/data/products.json",
    "/static/..%2f..%2fdata%2fproducts.json",
    "/static/..%5c..%5cdata%5cproducts.json",
    "/static/%252e%252e/data/products.json",
    "/static/....//....//data/products.json",
    "/FIA01/..%2f..%2fdata%2fproducts.json",
    "/%2e%2e/%2e%2e/v2/data/products.json",
    "/static/../main.py",
    "/static/../../app/main.py",
    "/static/../templates/label.html",
    "/static/../../v2/app/config.py",
    "/app/main.py",
    "/v2/app/main.py",
    "/static/css/../../templates/base.html",
    "/static/css/label.css/../../../data/products.json",
]

demo = json.loads((ROOT / "v1/data/products.json").read_text(encoding="utf-8"))
FILE_MARKERS = {
    "json_keys": ['"product_sn"', '"label_date"', '"voltage_unit"', '"ul_status"'],
    "json_values": [r["label_date"] for r in demo] + ["99.125"],
    "v2_mock": ["is_mock_data", "MOCK-MODEL", "rated_capacity", "disposal_recycling", "Demo document", "mAh", "Mock Data"],
    "python": ["import ", "def ", "from .", "logger", "SECURITY_HEADERS", "DATA_FILE_ENV"],
    "template": ["{%", "{{", "endblock", "extends"],
    "css": [":root {", "--bg:", "@media"],
    "internal": ["Traceback", "D:\\", "lewis_ProJ", "site-packages", ".venv", "DataUnavailableError"],
}
real_files = [p for p in (ROOT / "v1").rglob("*") if p.is_file() and p.suffix in (".py", ".json", ".html", ".css")] + \
             [p for p in (ROOT / "v2").rglob("*") if p.is_file() and p.suffix in (".py", ".json", ".html", ".css")]
real_hashes = {hashlib.sha256(p.read_bytes()).hexdigest(): p.relative_to(ROOT).as_posix() for p in real_files}

rows, n_fail = [], 0
for ver, port in (("V1", 8000), ("V2", 8001)):
    for i, path in enumerate(PATHS):
        bfile = BODY / f"{ver}_{i:02d}.bin"
        hfile = BODY / f"{ver}_{i:02d}.headers.bin"
        r = subprocess.run([CURL, "--path-as-is", "-sS", "-v", "--max-time", "10", "-o", str(bfile), "-D", str(hfile),
                            "-w", "%{http_code}", f"http://127.0.0.1:{port}{path}"], capture_output=True)
        status = r.stdout.decode().strip()
        verbose = r.stderr.decode("utf-8", "replace")
        m = re.search(r"^> (GET \S+ HTTP/1\.1)", verbose, re.M)
        target = m.group(1).split(" ")[1] if m else None
        body_b = bfile.read_bytes()
        body = body_b.decode("utf-8", "replace")
        headers = hfile.read_text(encoding="utf-8", errors="replace").lower()
        hits = {k: [x for x in v if x in body] for k, v in FILE_MARKERS.items()}
        hits = {k: v for k, v in hits.items() if v}
        # Echo: the 404 page may echo the visitor's own (escaped) path segments inside <dd>
        echoed = re.findall(r"<dd[^>]*>([^<]*)</dd>", body)
        whole_file = real_hashes.get(hashlib.sha256(body_b).hexdigest())
        sec = all(s in headers for s in ("cache-control: no-store", "x-content-type-options: nosniff",
                                          "referrer-policy: no-referrer", "x-robots-tag: noindex"))
        ok = (target == path and status in ("404", "400") and not hits and whole_file is None and sec
              and "set-cookie" not in headers and "text/html" in headers)
        n_fail += not ok
        rows.append({"ver": ver, "i": i, "path": path, "request_target_sent": target, "target_unmodified": target == path,
                     "status": status, "bytes": len(body_b), "file_content_markers": hits, "body_equals_real_file": whole_file,
                     "echoed_dd": echoed, "security_headers": sec, "result": "PASS" if ok else "FAIL",
                     "curl_exit": r.returncode})

(OUT / "traversal_recheck_results.json").write_bytes(json.dumps(rows, ensure_ascii=False, indent=1).encode() + b"\n")
lines = [f"{r['result']}\t{r['ver']}\t{r['status']}\ttarget_sent={r['request_target_sent']}\t"
         f"markers={r['file_content_markers'] or '-'}\twhole_file={r['body_equals_real_file'] or '-'}\techo={r['echoed_dd'] or '-'}"
         for r in rows]
summary = f"\nSUMMARY: {len(rows) - n_fail} PASS, {n_fail} FAIL (V1 {len(PATHS)} + V2 {len(PATHS)} raw paths)\n"
(OUT / "traversal_recheck_results.txt").write_bytes(("\n".join(lines) + summary).encode())
print("\n".join(lines) + summary)
