"""V2-B QR Code + data-update + 503 verification against real loopback servers.

Precondition: V1 on 8000 (default data), V2 on 8001 started with FIA01_V2_DATA_FILE=<fixture> (a copy of the normal
V2 Mock Data file in the scratchpad). Only the fixture is rewritten; v2/data/products.json and output/qr are never touched.
usage: v2b_qr_update.py <evidence dir> <fixture path> <work dir>
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import httpx
import zxingcpp
from PIL import Image

ROOT = Path(r"D:\lewis_ProJ\FIA01")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from v2.tests.svg_qr import matrix_to_image, parse_segno_svg  # noqa: E402  (read-only helper of the existing tests)
import v2b_expect as X  # noqa: E402

E, FIX, WORK = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
QR_OUT, DU = E / "qr", E / "data_update"
QR_OUT.mkdir(exist_ok=False)
DU.mkdir(exist_ok=False)
(DU / "fixtures").mkdir()
(DU / "raw").mkdir()
SCRATCH = Path(__file__).parent
PY = str(ROOT / ".venv/Scripts/python.exe")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CURL = r"C:\Windows\System32\curl.exe"
SNS = ["9875513-04158", "9875513-04159", "9875513-04160", "9875513-04161", "9875513-04162"]
BASE = "http://127.0.0.1:8001"
sha = lambda b: hashlib.sha256(b).hexdigest()
SEC = {"cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer"}
LEAK = ("Traceback", "DataUnavailableError", "products.json", 'File "', "record #", ".py", "D:\\", "lewis_ProJ",
        "validation error", "pydantic", "manufaturer", "JSONDecodeError")
rows, fails = [], []
PROTECT = {p: sha((ROOT / p).read_bytes()) for p in ("v2/data/products.json", "v1/data/products.json", "tools/gen_qr.py",
                                                     "output/qr/FIA01_9875513-04158.png", "output/qr/FIA01_9875513-04158.svg")}


def check(area, name, ok, detail=""):
    rows.append(f"{'PASS' if ok else 'FAIL'}\t{area}\t{name}\t{detail}")
    if not ok:
        fails.append(name)


def decode(img):
    return [r.text for r in zxingcpp.read_barcodes(img) if r.format == zxingcpp.BarcodeFormat.QRCode]


def shots(label, items):
    f = WORK / f"shots_{label}.json"
    f.write_text(json.dumps(items), encoding="utf-8")
    r = subprocess.run(["node", str(SCRATCH / "v2b_cdp.mjs"), CHROME, "9233", label, str(E), str(WORK / f"profile_{label}"),
                        "shots", str(f)], capture_output=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return {p["name"]: p for p in json.loads((E / f"cdp_results_{label}.json").read_bytes())["pages"]}


def sec_ok(r):
    return all(r.headers.get(k) == v for k, v in SEC.items()) and "noindex" in r.headers.get("x-robots-tag", "") \
        and "set-cookie" not in r.headers


def page_ok(c, sn, data, lang="en"):
    r = c.get(f"/FIA01/{sn}?lang={lang}")
    bad = X.compare(X.expected(data[sn]), X.html_fields(r.text)) if r.status_code == 200 else ["status"]
    return r, bad


def write_fixture(step, text):
    FIX.write_bytes(text.encode("utf-8"))
    (DU / "fixtures" / f"{step}.json").write_bytes(text.encode("utf-8"))


# ---------------------------------------------------------------- QR generation with the unchanged generator
gen = []
for sn in SNS:
    r = subprocess.run([PY, str(ROOT / "tools/gen_qr.py"), "--type", "FIA01", "--sn", sn, "--base-url", BASE,
                        "--out", str(WORK / "qr_v2")], capture_output=True, cwd=ROOT)
    gen.append(f"$ gen_qr.py --type FIA01 --sn {sn} --base-url {BASE} --out <scratchpad>/qr_v2  (rc={r.returncode})\n"
               + r.stdout.decode().replace("\r\n", "\n").replace(str(WORK), "<scratchpad>"))
r = subprocess.run([PY, str(ROOT / "tools/gen_qr.py"), "--type", "FIA01", "--sn", "9875513-04158", "--out", str(WORK / "qr_default")],
                   capture_output=True, cwd=ROOT)
gen.append(f"$ gen_qr.py --type FIA01 --sn 9875513-04158 --out <scratchpad>/qr_default  (default BASE_URL, rc={r.returncode})\n"
           + r.stdout.decode().replace("\r\n", "\n").replace(str(WORK), "<scratchpad>"))
(QR_OUT / "gen_qr_console.txt").write_bytes("\n".join(gen).encode())
for f in sorted((WORK / "qr_v2").iterdir()):
    shutil.copy2(f, QR_OUT / f.name)
for ext in ("png", "svg"):
    a = (WORK / "qr_default" / f"FIA01_9875513-04158.{ext}").read_bytes()
    b = (ROOT / "output/qr" / f"FIA01_9875513-04158.{ext}").read_bytes()
    check("QR", f"default-BASE_URL {ext} for 04158 == existing output/qr file (generator and URL unchanged)", a == b,
          f"sha={sha(a)[:16]} existing={sha(b)[:16]}")

qr_sha = {f.name: sha(f.read_bytes()) for f in sorted((WORK / "qr_v2").iterdir())}
decoded = {}
svg_shots = [{"name": f"svg_render_{sn[-5:]}", "url": (WORK / "qr_v2" / f"FIA01_{sn}.svg").as_uri(), "width": 600, "full": False,
              "metrics": False} for sn in SNS]
render = shots("qr_svg_render", svg_shots)
for sn in SNS:
    want = f"{BASE}/FIA01/{sn}"
    png = decode(Image.open(WORK / "qr_v2" / f"FIA01_{sn}.png"))
    svgm = decode(matrix_to_image(parse_segno_svg((WORK / "qr_v2" / f"FIA01_{sn}.svg").read_bytes())))
    br = decode(Image.open(E / "screenshots/qr_svg_render" / f"svg_render_{sn[-5:]}.png"))
    check("QR", f"{sn} PNG decode", png == [want], f"{png}")
    check("QR", f"{sn} SVG decode (segno path parser -> image)", svgm == [want], f"{svgm}")
    check("QR", f"{sn} SVG decode (rendered by Chrome, screenshot)", br == [want], f"{br}")
    check("QR", f"{sn} URL == BASE + /<product_type>/<product_sn> (unchanged rule)", want.endswith(f"/FIA01/{sn}"))
    decoded[sn] = png[0] if png else None

# ---------------------------------------------------------------- decoded URL opens the right V2 page (normal fixture)
normal_text = (ROOT / "v2/data/products.json").read_text(encoding="utf-8")
write_fixture("step0_normal_copy", normal_text)
check("FIXTURE", "step0 fixture == v2/data/products.json bytes", sha(FIX.read_bytes()) == PROTECT["v2/data/products.json"])
d0 = X.load(FIX)
v1d = X.load(ROOT / "v1/data/products.json")
with httpx.Client(timeout=10) as c:
    for sn in SNS:
        r = c.get(decoded[sn] + "?lang=en")
        bad = X.compare(X.expected(d0[sn]), X.html_fields(r.text))
        check("QR-OPEN", f"{sn} decoded URL -> 200, same product, all 22 fields == data", r.status_code == 200 and not bad
              and f'data-field="product_sn">{sn}<' in r.text, f"status={r.status_code} bad={bad[:2]}")
open_pages = shots("qr_open", [{"name": f"qr_open_{sn[-5:]}_390", "url": decoded[sn], "width": 390} for sn in SNS])
for sn in SNS:
    p = open_pages[f"qr_open_{sn[-5:]}_390"]
    check("QR-OPEN", f"{sn} decoded URL opened in Chrome 390px", p["httpStatus"] == 200 and p["cards"] == 8 and p["fieldCount"] == 22
          and not p["hScroll"], f"status={p['httpStatus']} cards={p['cards']} fields={p['fieldCount']}")

# ---------------------------------------------------------------- same URL, data updated, no QR regeneration
upd = json.loads(normal_text)
upd[0]["model"] = "MOCK-MODEL-A1-UPDATED"          # 04158, still clearly Mock
upd[1]["label_version"] = "1.2"                     # 04159
upd[2]["voltage"] = "3.7"                           # 04160 legacy record, fixture only
upd_text = json.dumps(upd, indent=4, ensure_ascii=False) + "\n"
write_fixture("step1_updated", upd_text)
d1 = X.load(FIX)
with httpx.Client(base_url=BASE, timeout=10) as c:
    for sn in SNS:
        r, bad = page_ok(c, sn, d1)
        check("UPDATE", f"{sn} same URL shows updated fixture data (no restart)", r.status_code == 200 and not bad, f"bad={bad[:2]}")
    h = c.get("/FIA01/9875513-04158").text
    check("UPDATE", "04158 model now MOCK-MODEL-A1-UPDATED", 'data-field="model">MOCK-MODEL-A1-UPDATED<' in h)
    check("UPDATE", "04159 label_version now 1.2", 'data-field="label_version">1.2<' in c.get("/FIA01/9875513-04159").text)
    check("UPDATE", "04160 voltage now 3.7 V", 'data-field="voltage">3.7 V<' in c.get("/FIA01/9875513-04160").text)
check("UPDATE", "QR PNG/SVG files unchanged (not regenerated)", {f.name: sha(f.read_bytes()) for f in sorted((WORK / "qr_v2").iterdir())} == qr_sha)
check("UPDATE", "decoded URL still the same after update",
      all(decode(Image.open(WORK / "qr_v2" / f"FIA01_{sn}.png")) == [decoded[sn]] for sn in SNS))
upd_pages = shots("update", [{"name": "updated_04158_en_390", "url": decoded["9875513-04158"] + "?lang=en", "width": 390},
                             {"name": "updated_04160_en_390", "url": decoded["9875513-04160"] + "?lang=en", "width": 390}])
p = upd_pages["updated_04158_en_390"]
check("UPDATE", "browser shows updated 04158 model", any(f["key"] == "model" and f["text"] == "MOCK-MODEL-A1-UPDATED" for f in p["cardFields"]))

# ---------------------------------------------------------------- corrupt fixture -> 503 everywhere, recover on fix
fixture_strings = sorted({v for rec in upd for v in rec.values() if isinstance(v, str) and len(v) >= 6 and not re.fullmatch(r"[0-9.]+", v)}
                         | {i for rec in upd for v in rec.values() if isinstance(v, list) for i in v})
dup_identity = json.dumps(upd + [upd[0]], indent=4, ensure_ascii=False)
dup_key = upd_text.replace('"model": "MOCK-MODEL-A1-UPDATED",', '"model": "MOCK-MODEL-A1-UPDATED",\n        "model": "MOCK-X",', 1)
unknown = json.loads(upd_text); unknown[3]["manufaturer"] = "Mock typo"
blank = json.loads(upd_text); blank[4]["manufacturer"] = "   "
CASES = [("c1_invalid_json_syntax", upd_text[:-40]),
         ("c2_blank_text_validation", json.dumps(blank, indent=4, ensure_ascii=False)),
         ("c3_unknown_key", json.dumps(unknown, indent=4, ensure_ascii=False)),
         ("c4_duplicate_identity", dup_identity),
         ("c5_duplicate_json_key", dup_key)]
assert dup_key != upd_text
for i, (case, text) in enumerate(CASES, start=2):
    write_fixture(f"step{i}_{case}", text)
    with httpx.Client(base_url=BASE, timeout=10) as c, httpx.Client(base_url="http://127.0.0.1:8000", timeout=10) as c1:
        for sn in SNS:
            for lang in ("en", "zh-TW"):
                r = c.get(f"/FIA01/{sn}?lang={lang}")
                hits = [s for s in fixture_strings if s in r.text and s != sn]
                leak = [m for m in LEAK if m in r.text]
                ok = (r.status_code == 503 and sec_ok(r) and 'data-field="' not in r.text and not hits and not leak
                      and "mock-notice" not in r.text and 'data-status="503"' in r.text and "data-card=" not in r.text.replace('class="info-card error-card"', ""))
                check("503", f"{case}: {sn} {lang} -> 503, no old/partial data, no leak", ok,
                      f"status={r.status_code} data_strings={hits[:3]} leak={leak}")
        r0 = c.get("/FIA01/0000000-00000")
        check("503", f"{case}: unknown S/N also 503 (whole file rejected before lookup)", r0.status_code == 503, f"status={r0.status_code}")
        for sn in SNS:
            r1 = c1.get(f"/FIA01/{sn}")
            check("ISOLATION", f"{case}: V1 {sn} still 200 with V1 data", r1.status_code == 200
                  and f'data-field="voltage">{v1d[sn]["voltage"]} V<' in r1.text and "Mock" not in r1.text, f"status={r1.status_code}")
    if case == "c2_blank_text_validation":
        hb, bb = DU / "raw" / "v2_503_04158.headers.bin", DU / "raw" / "v2_503_04158.body.bin"
        subprocess.run([CURL, "-sS", "--max-time", "10", "-D", str(hb), "-o", str(bb), f"{BASE}/FIA01/9875513-04158"], check=True)
        hb1, bb1 = DU / "raw" / "v1_200_during_v2_503.headers.bin", DU / "raw" / "v1_200_during_v2_503.body.bin"
        subprocess.run([CURL, "-sS", "--max-time", "10", "-D", str(hb1), "-o", str(bb1), "http://127.0.0.1:8000/FIA01/9875513-04158"], check=True)
        s503 = shots("error503", [{"name": "v2_503_04158_en_390", "url": f"{BASE}/FIA01/9875513-04158?lang=en", "width": 390},
                                  {"name": "v2_503_04158_zhTW_390", "url": f"{BASE}/FIA01/9875513-04158?lang=zh-TW", "width": 390},
                                  {"name": "v2_503_04162_en_1280", "url": f"{BASE}/FIA01/9875513-04162?lang=en", "width": 1280},
                                  {"name": "v1_during_v2_503_04158_390", "url": "http://127.0.0.1:8000/FIA01/9875513-04158", "width": 390}])
        for n, p in s503.items():
            want = 200 if n.startswith("v1") else 503
            check("503", f"browser {n}: status {want}, no data fields" if want == 503 else f"browser {n}: V1 200",
                  p["httpStatus"] == want and (want == 200 or p["fieldCount"] == 0) and not p["hScroll"], f"status={p['httpStatus']}")
    # recover with the corrected (updated) data, same URL, no restart
    write_fixture(f"step{i}r_restore_updated", upd_text)
    with httpx.Client(base_url=BASE, timeout=10) as c:
        okall = all(not page_ok(c, sn, d1)[1] for sn in SNS)
        check("RECOVER", f"after {case}: fixture fixed -> same URLs 200 with correct data (no restart)", okall)

# ---------------------------------------------------------------- restore normal content
write_fixture("step9_restore_normal", normal_text)
with httpx.Client(base_url=BASE, timeout=10) as c:
    check("RECOVER", "fixture back to normal Mock Data -> all 5 x 2 lang 200 == data",
          all(not page_ok(c, sn, d0, lg)[1] for sn in SNS for lg in ("en", "zh-TW")))
rec_pages = shots("recovered", [{"name": "recovered_04158_en_390", "url": decoded["9875513-04158"] + "?lang=en", "width": 390}])
p = rec_pages["recovered_04158_en_390"]
check("RECOVER", "browser: recovered 04158 shows original model MOCK-MODEL-A1",
      p["httpStatus"] == 200 and any(f["key"] == "model" and f["text"] == "MOCK-MODEL-A1" for f in p["cardFields"]))
check("PROTECT", "v2/data/products.json, v1 JSON, gen_qr.py, output/qr unchanged during the run",
      {p: sha((ROOT / p).read_bytes()) for p in PROTECT} == PROTECT)

raw = [f"{sha(f.read_bytes())} *{f.name}\tbytes={f.stat().st_size} crlf={f.read_bytes().count(bytes([13, 10]))}" for f in sorted((DU / "raw").iterdir())]
(DU / "raw" / "SHA256SUMS.txt").write_bytes(("\n".join(raw) + "\n").encode())
qr_sums = [f"{h} *{n}" for n, h in qr_sha.items()]
(QR_OUT / "SHA256SUMS.txt").write_bytes(("\n".join(qr_sums) + "\n").encode())
fx = [f"{sha(f.read_bytes())} *{f.name}" for f in sorted((DU / "fixtures").iterdir())]
(DU / "fixtures" / "SHA256SUMS.txt").write_bytes(("\n".join(fx) + "\n").encode())
text = "\n".join(rows) + f"\n\nSUMMARY: {len(rows) - len(fails)} PASS, {len(fails)} FAIL\n"
(E / "qr_and_data_update_checks.txt").write_bytes(text.encode())
print("\n".join(r for r in rows if not r.startswith("PASS")) or "all PASS")
print(text[-200:])
