"""Analyze cdp_results_{chrome,edge}.json of the V2-B browser run -> rwd_results.txt (+ json).

Every product page is compared with the V2 data file (v2b_expect, independent of app code) and with the
V2-A accepted layout (refinement/cdp_results_chrome.json: columns / card order / card width per viewport width).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import v2b_expect as X  # noqa: E402

ROOT = Path(r"D:\lewis_ProJ\FIA01")
E = Path(sys.argv[1])
V2D = X.load(ROOT / "v2/data/products.json")
MOCK = {"en": "Mock Data — every value on this page is fictitious test data, not a product claim.",
        "zh-TW": "Mock Data — 本頁所有內容皆為虛構的測試資料，不代表任何產品聲明。"}
DEMO = {"en": "V2 Demo — sample data only, not actual product information.", "zh-TW": "V2 Demo — 僅為示範資料，非正式產品資訊。"}

v2a = json.loads((ROOT / "reports/v2/ui/refinement/cdp_results_chrome.json").read_bytes())
v2a_layout = {}
for p in v2a["pages"]:
    m = re.fullmatch(r"rwd_v2_(en|zhTW)_(\d+)", p["name"])
    if m:
        v2a_layout[(m.group(1), int(m.group(2)))] = (p["columns"], p["cardOrder"], p["cardWidth"], p["mq600"], p["mq960"])
V2A_ORDER = next(iter(v2a_layout.values()))[1]

lines, summary, out_json = [], {}, {}
for browser in ("chrome", "edge"):
    res = json.loads((E / f"cdp_results_{browser}.json").read_bytes())
    lines.append(f"## {browser}: {res['version']}")
    n_ok = n_fail = 0
    for p in res["pages"]:
        m = re.fullmatch(r"p_(\d{5})_(en|zhTW)_(\d+)", p["name"]) or re.fullmatch(r"v2_product_9875513-(\d{5})_(\d+)()", p["name"]) \
            or re.fullmatch(r"rwd_v2_()(en|zhTW)_(\d+)", p["name"])
        if not m:
            continue
        if p["name"].startswith("v2_product_"):
            sn5, lg, w = m.group(1), "en", int(m.group(2))
        elif p["name"].startswith("rwd_v2_"):
            sn5, lg, w = "04158", m.group(2), int(m.group(3))
        else:
            sn5, lg, w = m.group(1), m.group(2), int(m.group(3))
        sn = "9875513-" + sn5
        lang = "zh-TW" if lg == "zhTW" else "en"
        rec = V2D[sn]
        got = {f["key"]: (f["state"], f["text"] if not f["items"] else None, f["items"]) for f in p["cardFields"]}
        bad = X.compare(X.expected(rec), got, dom=True)
        errs = []
        if p["httpStatus"] != 200: errs.append(f"status {p['httpStatus']}")
        if p["innerWidth"] != w: errs.append(f"innerWidth {p['innerWidth']}")
        if p["hScroll"] or p["scrollWidth"] > p["clientWidth"]: errs.append("horizontal scroll")
        if p["cards"] != 8 or p["cardOrder"] != V2A_ORDER: errs.append(f"cards {p['cards']} {p['cardOrder']}")
        if p["fieldCount"] != 22: errs.append(f"fields {p['fieldCount']}")
        if bad: errs.append(f"data mismatch {bad[:3]}")
        for k in ("overlap", "outside", "clipped", "fieldOverlap", "trunc"):
            if p[k]: errs.append(f"{k} {p[k][:3]}")
        if p["headerOverlap"]: errs.append("header overlap")
        if p["lang"] != lang: errs.append(f"lang {p['lang']}")
        if not p["demoNotice"] or p["demoNotice"]["text"] != DEMO[lang] or not p["demoNotice"]["visible"]: errs.append("demo notice")
        if rec.get("is_mock_data"):
            mn = p["mockNotice"]
            if not mn or mn["text"] != MOCK[lang] or not mn["visible"] or p["mockOverlap"] or not p["mockBeforeCards"]:
                errs.append(f"mock notice {mn and mn['text']}")
        elif p["mockNotice"] is not None:
            errs.append("unexpected mock notice")
        if p["external"] or p["console"] or p["cookies"] or p["cookie"] or p["scripts"] or p["imgs"]:
            errs.append(f"external/console/cookie/script/img {p['external']} {p['console']}")
        if (lg, w) in v2a_layout:
            cols, order, cw, mq6, mq9 = v2a_layout[(lg, w)]
            if (p["columns"], p["mq600"], p["mq960"]) != (cols, mq6, mq9): errs.append(f"columns {p['columns']} != V2-A {cols}")
            if p["cardWidth"] != cw: errs.append(f"cardWidth {p['cardWidth']} != V2-A {cw}")
        dr = next((f for f in p["cardFields"] if f["key"] == "disposal_recycling"), None)
        pn = next((f for f in p["cardFields"] if f["key"] == "part_number"), None)
        info = f"cols={p['columns']} cardW={p['cardWidth']} docH={p['docHeight']} disposal_lines~{dr['lines'] if dr and dr['state']=='value' else '-'}" \
               f" part_no_h={pn['h'] if pn and pn['state']=='value' else '-'}"
        if p["mockNotice"]:
            mn = p["mockNotice"]
            info += f" mock[h={round(mn['h'])} fs={mn['fontSize']} contrast={mn['contrast']}]"
        ok = not errs
        n_ok += ok; n_fail += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'}\t{p['name']}\t{sn} {lang} {w}px\t{info}\t{'; '.join(errs)}")
        out_json[f"{browser}/{p['name']}"] = {"ok": ok, "errs": errs}
    # V1 pages (Chrome only): V1 UI unchanged, no Mock
    for p in res["pages"]:
        if p["name"].startswith("v1_") and p["httpStatus"] is not None:
            ok = p["httpStatus"] == 200 and p["cards"] == 0 and p["mockNotice"] is None and not p["hScroll"]
            n_ok += ok; n_fail += not ok
            lines.append(f"{'PASS' if ok else 'FAIL'}\t{p['name']}\tV1 page\tstatus={p['httpStatus']} v2_cards={p['cards']} mock={p['mockNotice']}")
        if p["name"].startswith("v2_error404"):
            ok = p["httpStatus"] == 404 and p["mockNotice"] is None and not p["hScroll"] and p["fieldCount"] == 0
            n_ok += ok; n_fail += not ok
            lines.append(f"{'PASS' if ok else 'FAIL'}\t{p['name']}\tV2 404\tstatus={p['httpStatus']} mock={p['mockNotice']}")
    for i in res["interactions"]:
        lines.append(f"{'PASS' if i['pass'] else 'FAIL'}\tinteraction\t{i['test']}\t{json.dumps({k: v for k, v in i.items() if k not in ('test', 'pass')}, ensure_ascii=False)[:300]}")
        n_ok += i["pass"]; n_fail += not i["pass"]
    summary[browser] = (n_ok, n_fail)
    lines.append(f"-- {browser}: {n_ok} PASS, {n_fail} FAIL\n")

lines.append("SUMMARY: " + ", ".join(f"{b} {a} PASS / {f} FAIL" for b, (a, f) in summary.items()))
(E / "rwd_results.txt").write_bytes(("\n".join(lines) + "\n").encode())
print("\n".join(l for l in lines if not l.startswith("PASS")))
