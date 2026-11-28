"""V2-B Mock-notice refinement: real HTTP checks with the improved judgement rules.

usage: v2r_http.py <evidence dir> <v1 server log> <v2 server log>   (servers on 127.0.0.1:8000 / 8001, default data)

Improvements over v2b_http.py / v2b_tr_recheck.py (no check removed, none relaxed):
 R1 percent-encoding: request target compared with the raw path case-insensitively in %XX triplets only
    (RFC 3986 6.2.2.1); in addition the server access log must contain the request (required, was informational).
 R2 404 echo vs leak: the echo of the visitor's own input is verified exactly (== html.escape(segment[:64])) and
    removed before the internal-leak scan; file-content markers (JSON / Python / template / CSS / internal) and
    "body equals a real file" are still scanned on the WHOLE body, echo included.
 R3 isolation: V2 Mock strings that also occur anywhere in V1 data or V1 app source are excluded (not unique to V2),
    the remaining unique strings + every Mock-notice marker must be absent from all V1 pages.
"""
import hashlib
import html as H
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, unquote

import httpx

sys.path.insert(0, str(Path(__file__).parent))
import v2b_expect as X  # noqa: E402

ROOT = Path(r"D:\lewis_ProJ\FIA01")
OUT = Path(sys.argv[1])
LOGS = {"V1": Path(sys.argv[2]), "V2": Path(sys.argv[3])}
RAW, TRB = OUT / "http_raw", OUT / "traversal_bodies"
RAW.mkdir(parents=True, exist_ok=False)
TRB.mkdir(parents=True, exist_ok=False)
CURL = r"C:\Windows\System32\curl.exe"
EXP = json.loads((Path(__file__).parent / "v2r_expect.json").read_text(encoding="utf-8"))
SNS = list(EXP["sn"])
V1D, V2D = X.load(ROOT / "v1/data/products.json"), X.load(ROOT / "v2/data/products.json")
SEC = {"cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer"}
LEAK = ("Traceback", "DataUnavailableError", "products.json", 'File "', "record #", ".py", "D:\\", "lewis_ProJ")
FILE_MARKERS = {
    "json_keys": ['"product_sn"', '"label_date"', '"voltage_unit"', '"ul_status"', '"is_mock_data"'],
    "python": ["import ", "def ", "from .", "logger", "SECURITY_HEADERS", "DATA_FILE_ENV"],
    "template": ["{%", "{{", "endblock", "extends"],
    "css": [":root {", "--bg:", "@media"],
    "internal": ["Traceback", "D:\\", "lewis_ProJ", "site-packages", ".venv", "DataUnavailableError"],
}
real_files = [p for v in ("v1", "v2") for p in (ROOT / v).rglob("*") if p.is_file() and p.suffix in (".py", ".json", ".html", ".css", ".md")]
REAL = {hashlib.sha256(p.read_bytes()).hexdigest(): p.relative_to(ROOT).as_posix() for p in real_files}
up = lambda s: re.sub(r"%[0-9a-fA-F]{2}", lambda m: m.group(0).upper(), s)
rows, fails = [], []


def check(ver, name, ok, detail=""):
    rows.append(f"{'PASS' if ok else 'FAIL'}\t{ver}\t{name}\t{detail}")
    if not ok:
        fails.append(f"{ver} {name}")


def markers(body):
    hits = {k: [m for m in v if m in body] for k, v in FILE_MARKERS.items()}
    return {k: v for k, v in hits.items() if v}


def echo_split(body, ptype, psn):
    """R2: the two echoed <dd> must be exactly the escaped visitor input; returns (echo_ok, body without echo)."""
    found = re.findall(r'(<dd(?: class="value")?>)([^<]*)</dd>', body)  # V2: <dd class="value">, V1: <dd>
    dds = [d for _, d in found]
    want = [H.escape(ptype[:64], quote=True), H.escape(psn[:64], quote=True)] if (ptype or psn) else []
    rest = body
    for tag, d in found:
        rest = rest.replace(f'{tag}{d}</dd>', f'{tag}</dd>', 1)
    return dds == want, rest, dds


def banner(h):
    return re.findall(r'<p class="demo-notice">.*?</p>', h, re.S)


def want_banner(sn, lg):
    tail = f'<span class="mock-notice" data-mock="true">{EXP["mock_text"][lg]}</span>' if sn and EXP["sn"][sn]["is_mock"] else ""
    return [f'<p class="demo-notice">{EXP["demo_text"][lg]}{tail}</p>']


# ------------------------------------------------------------------ A. pages, headers, 404/405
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
                    ok = (r.status_code == 200 and sec and X.html_fields(h) == {} and f'data-field="product_sn">{sn}<' in h
                          and f'data-field="voltage">{d["voltage"]} V<' in h and f'data-field="label_date">{d["label_date"]}<' in h
                          and "data-card=" not in h and "mock-notice" not in h and "data-mock" not in h)
                    check(ver, f"200 product {sn}{q}", ok, f"status={r.status_code}")
                    continue
                exp, got = X.expected(V2D[sn]), X.html_fields(h)
                bad = X.compare(exp, got)
                n_na = sum(1 for v in exp.values() if v[0] == "na")
                n_none = sum(1 for v in exp.values() if v[0] == "none")
                is_mock = EXP["sn"][sn]["is_mock"]
                ok = (r.status_code == 200 and sec and not bad and len(re.findall(r'data-card="', h)) == 8 and len(got) == 22
                      and h.count('data-state="na"') == n_na and h.count('data-state="none"') == n_none
                      and banner(h) == want_banner(sn, lg) and h.count("mock-notice") == int(is_mock)
                      and h.count(EXP["mock_text"][lg]) == int(is_mock)
                      and not any(o in h for o in EXP["old_mock_text"].values())
                      and f'<html lang="{lg}">' in h and "<a " not in h.split('class="cards"')[1] and "<script" not in h.lower())
                check(ver, f"200 product {sn}{q}", ok, f"status={r.status_code} fields={len(got)} na={n_na} none={n_none} "
                      f"mock={is_mock} banner={banner(h)} bad={bad[:3]}")
        r, sec = get("/FIA01/9875513-04158?lang=fr")
        check(ver, "invalid lang -> en", r.status_code == 200 and '<html lang="en">' in r.text and sec)
        r, sec = get("/static/css/label.css")
        css_disk = (ROOT / ver.lower() / "app/static/css/label.css").read_bytes()
        check(ver, "CSS 200 + headers + bytes == disk file", r.status_code == 200 and r.headers["content-type"].startswith("text/css")
              and sec and r.content == css_disk, f"len={len(r.content)}")
        for path, name in (("/FIA01/0000000-00000", "404 invalid S/N"), ("/FIA99/9875513-04158", "404 wrong type"),
                           ("/FIA01/9875513-04158/../../data/products.json", "404 traversal (httpx-normalized to /data/products.json)"),
                           ("/docs", "404 docs"), ("/openapi.json", "404 openapi"), ("/redoc", "404 redoc")):
            r, sec = get(path)
            segs = r.url.path.strip("/").split("/")
            ptype, psn = (segs + ["", ""])[:2] if len(segs) == 2 else ("", "")
            if len(segs) == 2:  # V1 and V2 echo the two path segments of a /{type}/{sn} request
                echo_ok, rest, dds = echo_split(r.text, unquote(ptype), unquote(psn))
            else:
                echo_ok, rest, dds = echo_split(r.text, "", "")
            leak = [m for m in LEAK if m in rest]
            mk = markers(r.text)
            card = ('data-status="404"' in r.text) if ver == "V2" else True
            ban_ok = banner(r.text) == want_banner(None, "en") if ver == "V2" else "mock-notice" not in r.text
            check(ver, name, r.status_code == 404 and sec and echo_ok and not leak and not mk and card and ban_ok
                  and REAL.get(hashlib.sha256(r.content).hexdigest()) is None and 'data-field="voltage"' not in r.text
                  and "mock-notice" not in r.text,
                  f"status={r.status_code} sent_path={r.url.path} echo={dds} echo_exact={echo_ok} leak_outside_echo={leak} file_markers={mk}")
        for method in ("POST", "PUT", "DELETE"):
            r, sec = get("/FIA01/9875513-04158", method)
            check(ver, f"405 {method}", r.status_code == 405 and sec and not [m for m in LEAK if m in r.text] and not markers(r.text),
                  f"status={r.status_code}")
        r, _ = get("/FIA01/0000000-00000?lang=zh-TW")
        check(ver, "404 zh-TW text", r.status_code == 404 and "查無產品資料" in r.text
              and (banner(r.text) == want_banner(None, "zh-TW") if ver == "V2" else True))

# ------------------------------------------------------------------ R3. isolation with unique Mock values
v1_text = (ROOT / "v1/data/products.json").read_text(encoding="utf-8") + "".join(
    p.read_text(encoding="utf-8") for p in (ROOT / "v1/app").rglob("*") if p.is_file() and p.suffix in (".py", ".html", ".css"))
cand = sorted({str(v) for rec in V2D.values() for k, v in rec.items() if isinstance(v, str)}
              | {i for rec in V2D.values() for v in rec.values() if isinstance(v, list) for i in v})
unique = [v for v in cand if v not in v1_text and len(v) >= 4]
excluded = [v for v in cand if v not in unique]
notice_markers = ["mock-notice", "data-mock", *EXP["mock_text"].values(), *EXP["old_mock_text"].values(), "模擬資料", "V2 Demo"]
leaks = []
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10) as c:
    for sn in SNS:
        for q in ("", "?lang=en", "?lang=zh-TW"):
            t = c.get(f"/FIA01/{sn}{q}").text
            leaks += [(sn, q, v) for v in unique + notice_markers if v in t]
check("V1", f"isolation: {len(unique)} V2-unique Mock strings + {len(notice_markers)} notice markers absent on 15 V1 pages",
      not leaks, f"leaks={leaks[:5]}")
(OUT / "isolation_values.json").write_bytes(json.dumps({"rule": "V2 string/list values not occurring in v1/data/products.json "
    "or v1/app/**/*.py|html|css, length >= 4", "unique": unique, "excluded_not_unique": excluded,
    "notice_markers": notice_markers}, ensure_ascii=False, indent=1).encode() + b"\n")
rows.append("NOT TESTED\tV2\t500 on real server\tcannot be triggered without code change (no code change authorized for this)")

# ------------------------------------------------------------------ R1/R2. traversal, curl --path-as-is
PATHS = json.loads((Path(__file__).parent / "v2r_tr_paths.json").read_text(encoding="utf-8"))
tr = []
for ver, port in (("V1", 8000), ("V2", 8001)):
    for i, path in enumerate(PATHS):
        bf, hf = TRB / f"{ver}_{i:02d}.bin", TRB / f"{ver}_{i:02d}.headers.bin"
        p = subprocess.run([CURL, "--path-as-is", "-sS", "-v", "--max-time", "10", "-o", str(bf), "-D", str(hf),
                            "-w", "%{http_code}", f"http://127.0.0.1:{port}{path}"], capture_output=True)
        m = re.search(r"^> GET (\S+) HTTP/1\.1", p.stderr.decode("utf-8", "replace"), re.M)
        tr.append((ver, i, path, m.group(1) if m else None, p.stdout.decode().strip(), bf.read_bytes(),
                   hf.read_bytes().decode("latin-1").lower(), p.returncode))
logs = {k: v.read_bytes().decode("utf-8", "replace") for k, v in LOGS.items()}
tr_rows, tr_fail = [], 0
for ver, i, path, sent, status, body_b, hdr, rc in tr:
    body = body_b.decode("utf-8", "replace")
    same = sent is not None and up(sent) == up(path)
    logged = f'"GET {quote(unquote(path), safe="/:@!$&\'()*+,;=-._~")} HTTP/1.1" {status}' in logs[ver]
    mk = markers(body)
    whole = REAL.get(hashlib.sha256(body_b).hexdigest())
    sec = all(s in hdr for s in ("cache-control: no-store", "x-content-type-options: nosniff",
                                 "referrer-policy: no-referrer", "x-robots-tag: noindex"))
    dds = re.findall(r'<dd(?: class="value")?>([^<]*)</dd>', body)  # echo of the visitor's own input, reported only
    leak = [x for x in ("Traceback", 'File "', "record #", "D:\\", "lewis_ProJ", "DataUnavailableError") if x in body]
    ok = (same and logged and status == "404" and not mk and whole is None and not leak and sec and "set-cookie" not in hdr
          and "text/html" in hdr and rc == 0 and "mock-notice" not in body)
    tr_fail += not ok
    tr_rows.append(f"{'PASS' if ok else 'FAIL'}\t{ver}\t{status}\traw={path}\tcurl_sent={sent}\tcase_only_diff={sent != path and same}"
                   f"\tserver_log_match={logged}\tfile_markers={mk or '-'}\twhole_file={whole or '-'}\tinternal_leak={leak or '-'}\techo={dds or '-'}")
tr_rows.append(f"\nSUMMARY: {len(tr) - tr_fail} PASS, {tr_fail} FAIL ({len(PATHS)} raw paths x V1/V2). Rule R1: curl target == raw path with "
               "%XX compared case-insensitively AND the server access log contains the request (required); status 404; no file-content "
               "markers on the whole body; body != any real v1/v2 file; no internal leak; security headers; no Set-Cookie.")
(OUT / "traversal_results.txt").write_bytes(("\n".join(tr_rows) + "\n").encode())
sums = [f"{hashlib.sha256(f.read_bytes()).hexdigest()} *{f.name}" for f in sorted(TRB.iterdir())]
(TRB / "SHA256SUMS.txt").write_bytes(("\n".join(sums) + "\n").encode())

# ------------------------------------------------------------------ raw response headers/bodies (binary, CRLF kept)
raw = []
for name, url in (("v2_200_04158_en", "http://127.0.0.1:8001/FIA01/9875513-04158?lang=en"),
                  ("v2_200_04158_zhTW", "http://127.0.0.1:8001/FIA01/9875513-04158?lang=zh-TW"),
                  ("v2_200_04160_en", "http://127.0.0.1:8001/FIA01/9875513-04160?lang=en"),
                  ("v2_404", "http://127.0.0.1:8001/FIA01/0000000-00000"),
                  ("v2_css", "http://127.0.0.1:8001/static/css/label.css"),
                  ("v1_200_04158", "http://127.0.0.1:8000/FIA01/9875513-04158")):
    hb, bb = RAW / f"{name}.headers.bin", RAW / f"{name}.body.bin"
    p = subprocess.run([CURL, "-sS", "--max-time", "10", "-D", str(hb), "-o", str(bb), "-w", "%{http_code}", url], capture_output=True)
    hbytes = hb.read_bytes()
    raw.append(f"{hashlib.sha256(hbytes).hexdigest()} *{hb.name}\tstatus={p.stdout.decode()} crlf={hbytes.count(bytes([13, 10]))} bytes={len(hbytes)}")
    raw.append(f"{hashlib.sha256(bb.read_bytes()).hexdigest()} *{bb.name}\tbytes={len(bb.read_bytes())}")
(RAW / "SHA256SUMS.txt").write_bytes(("\n".join(raw) + "\n").encode())

text = "\n".join(rows) + f"\n\nSUMMARY: {sum(r.startswith('PASS') for r in rows)} PASS, {len(fails)} FAIL, " \
       f"{sum(r.startswith('NOT TESTED') for r in rows)} NOT TESTED; traversal {len(tr) - tr_fail} PASS, {tr_fail} FAIL\n"
(OUT / "http_checks.txt").write_bytes(text.encode("utf-8"))
print(text[-1500:])
print("\n".join(r for r in tr_rows if not r.startswith("PASS"))[:3000])
