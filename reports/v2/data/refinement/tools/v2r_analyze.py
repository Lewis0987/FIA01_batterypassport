"""Judge CDP browser results with the improved rules.

usage: v2r_analyze.py <spec: refine|v2b> <results dir> <labels comma-separated> <out txt> [before dir/labels for layout diff]
  refine : Mock notice = 2nd line of the Demo banner (new texts)          -> refinement run
  v2b    : Mock notice = own paragraph in <main> before the cards (old texts) -> offline re-judgement of
           browser_verification/cdp_results_*.json (raw data unchanged)

Improved rules (nothing relaxed):
 R4 favicon: a console entry is accepted only if it is the browser's own network error for <same origin>/favicon.ico
    with status 404 (no page element references a favicon). Every other console entry -> FAIL.
 R5 Mock expectation per product comes from the data file (is_mock_data), also for the language-menu interaction.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import v2b_expect as X  # noqa: E402

ROOT = Path(r"D:\lewis_ProJ\FIA01")
spec, D, labels, OUTF = sys.argv[1], Path(sys.argv[2]), sys.argv[3].split(","), Path(sys.argv[4])
BEFORE = sys.argv[5] if len(sys.argv) > 5 else None
EXP = json.loads((Path(__file__).parent / "v2r_expect.json").read_text(encoding="utf-8"))
V2D = X.load(ROOT / "v2/data/products.json")
MOCK_TXT = EXP["mock_text"] if spec == "refine" else EXP["old_mock_text"]
DEMO = EXP["demo_text"]
v2a = json.loads((ROOT / "reports/v2/ui/refinement/cdp_results_chrome.json").read_bytes())
v2a_layout = {}
for p in v2a["pages"]:
    m = re.fullmatch(r"rwd_v2_(en|zhTW)_(\d+)", p["name"])
    if m:
        v2a_layout[(m.group(1), int(m.group(2)))] = (p["columns"], p["cardOrder"], p["cardWidth"], p["mq600"], p["mq960"])
V2A_ORDER = next(iter(v2a_layout.values()))[1]


def console_entries(p):
    if "consoleRaw" in p:
        return p["consoleRaw"]
    out = []  # older records: "log.error: <text> <url>"
    for s in p["console"]:
        m = re.fullmatch(r"log\.(\w+): (.*) (\S+)", s)
        out.append({"source": "network" if m and "Failed to load resource" in m.group(2) else "?", "level": m.group(1) if m else "?",
                    "text": m.group(2) if m else s, "url": m.group(3) if m else None})
    return out


def console_verdict(p, self_404=False):
    """self_404: an intended 404 test page; the browser's network error for the page's own URL is then expected."""
    origin = re.match(r"https?://[^/]+", p["url"]).group(0)
    bad, fav = [], []
    for e in console_entries(p):
        net404 = e["source"] == "network" and e["level"] == "error" and "status of 404" in e["text"]
        if net404 and e["url"] == origin + "/favicon.ico" and p.get("statuses", {}).get(origin + "/favicon.ico", 404) == 404:
            fav.append(e["url"])
        elif net404 and self_404 and e["url"] == p["url"] and p["httpStatus"] == 404:
            fav.append("self-404:" + e["url"])
        else:
            bad.append(e)
    return bad, fav


def mock_checks(p, rec, lang):
    errs = []
    is_mock = rec.get("is_mock_data") is True
    if spec == "refine":
        b = p["banner"]
        if not b or b["demoLine"] != DEMO[lang]: errs.append(f"demo line {b and b['demoLine']!r}")
        if b and (b["scrollW"] > b["clientW"] + 1 or not b["demoTextInside"] or b["r"] > p["clientWidth"] + 0.5 or b["x"] < -0.5):
            errs.append("banner overflow")
        if b and b["headerBottom"] is not None and b["y"] < b["headerBottom"] - 0.5: errs.append("banner overlaps header")
        if b and b["firstCardTop"] is not None and b["b"] > b["firstCardTop"] + 0.5: errs.append("banner overlaps cards")
        if b and b["style"]["bg"] != "rgb(255, 246, 219)": errs.append(f"banner bg {b['style']['bg']}")
        ms = p["mocks"]
        if is_mock:
            if len(ms) != 1 or p["dataMockCount"] != 1: errs.append(f"mock count {len(ms)}")
            else:
                m = ms[0]
                if m["text"] != MOCK_TXT[lang] or not m["inBanner"] or m["inMain"] or m["display"] != "block":
                    errs.append(f"mock {m['text']!r} inBanner={m['inBanner']} display={m['display']}")
                if b and b["demoTextBottom"] is not None and m["y"] < b["demoTextBottom"] - 0.5: errs.append("mock not below demo line")
                if b and (m["x"] < b["x"] - 0.5 or m["r"] > b["r"] + 0.5 or m["b"] > b["b"] + 0.5): errs.append("mock outside banner")
                if m["scrollW"] > m["clientW"] + 1: errs.append("mock clipped")
                if (m["color"], m["fontSize"], m["textAlign"]) != (b["style"]["color"], b["style"]["fontSize"], b["style"]["textAlign"]):
                    errs.append("mock style differs from banner")
            if p["bodyText"].count(MOCK_TXT[lang]) != 1: errs.append(f"mock text shown {p['bodyText'].count(MOCK_TXT[lang])}x")
        else:
            if ms or p["dataMockCount"]: errs.append("unexpected mock notice")
            if b and b["html"] != f'<p class="demo-notice">{DEMO[lang]}</p>': errs.append(f"legacy banner changed {b['html']!r}")
            if b and b["totalLines"] != b["demoLines"]: errs.append("legacy banner has extra line")
        for old in EXP["old_mock_text"].values():
            if old in p["bodyText"]: errs.append("old mock text present")
    else:
        dn, mn = p["demoNotice"], p["mockNotice"]
        if not dn or dn["text"] != DEMO[lang] or not dn["visible"]: errs.append("demo notice")
        if is_mock:
            if not mn or mn["text"] != MOCK_TXT[lang] or not mn["visible"] or p["mockOverlap"] or not p["mockBeforeCards"]:
                errs.append(f"mock notice {mn and mn['text']}")
        elif mn is not None:
            errs.append("unexpected mock notice")
    return errs


def parse(name):
    for rx, f in ((r"p_(\d{5})_(en|zhTW)_(\d+)", lambda m: (m[1], m[2], int(m[3]))),
                  (r"v2_product_9875513-(\d{5})_(\d+)", lambda m: (m[1], "en", int(m[2]))),
                  (r"rwd_v2_(en|zhTW)_(\d+)", lambda m: ("04158", m[1], int(m[2])))):
        m = re.fullmatch(rx, name)
        if m:
            return f(m)
    return None


lines, summary = [], {}
before = {}
if BEFORE:
    bdir, blabels = BEFORE.split("|")
    for bl in blabels.split(","):
        for p in json.loads((Path(bdir) / f"cdp_results_{bl}.json").read_bytes())["pages"]:
            before[(bl.replace("before_", ""), p["name"])] = p
for label in labels:
    res = json.loads((D / f"cdp_results_{label}.json").read_bytes())
    lines.append(f"## {label}: {res['version']}")
    n_ok = n_fail = 0
    counts = {"pages_total": len(res["pages"]), "v2_product_checks": 0, "v1_checks": 0, "v2_404_checks": 0,
              "helper_pages_not_judged": [], "interactions": len(res["interactions"])}
    for p in res["pages"]:
        ps = parse(p["name"])
        if p["name"].startswith("v1_"):
            counts["v1_checks"] += 1
            bad, fav = console_verdict(p)
            ok = p["httpStatus"] == 200 and p["cards"] == 0 and p["mockNotice"] is None and not p["hScroll"] and not bad \
                and (spec != "refine" or (not p["mocks"] and "Mock" not in p["bodyText"] and "模擬資料" not in p["bodyText"]))
            n_ok += ok; n_fail += not ok
            lines.append(f"{'PASS' if ok else 'FAIL'}\t{p['name']}\tV1 page\tstatus={p['httpStatus']} v2_cards={p['cards']} favicon404={fav} other_console={bad}")
            continue
        if p["name"].startswith("v2_error404"):
            counts["v2_404_checks"] += 1
            bad, fav = console_verdict(p, self_404=True)
            lang = "zh-TW" if "zhTW" in p["name"] else "en"
            ok = p["httpStatus"] == 404 and p["mockNotice"] is None and not p["hScroll"] and p["fieldCount"] == 0 and not bad
            if spec == "refine":
                ok = ok and p["banner"]["html"] == f'<p class="demo-notice">{DEMO[lang]}</p>' and not p["mocks"]
            n_ok += ok; n_fail += not ok
            lines.append(f"{'PASS' if ok else 'FAIL'}\t{p['name']}\tV2 404\tstatus={p['httpStatus']} expected_404={fav} other_console={bad}")
            continue
        if not ps:
            counts["helper_pages_not_judged"].append(p["name"])
            continue
        counts["v2_product_checks"] += 1
        sn5, lg, w = ps
        sn, lang = "9875513-" + sn5, ("zh-TW" if lg == "zhTW" else "en")
        rec = V2D[sn]
        got = {f["key"]: (f["state"], f["text"] if not f["items"] else None, f["items"]) for f in p["cardFields"]}
        errs = []
        bad = X.compare(X.expected(rec), got, dom=True)
        if p["httpStatus"] != 200: errs.append(f"status {p['httpStatus']}")
        if p["innerWidth"] != w: errs.append(f"innerWidth {p['innerWidth']}")
        if p["hScroll"] or p["scrollWidth"] > p["clientWidth"]: errs.append("horizontal scroll")
        if p["cards"] != 8 or p["cardOrder"] != V2A_ORDER: errs.append(f"cards {p['cards']}")
        if p["fieldCount"] != 22: errs.append(f"fields {p['fieldCount']}")
        if bad: errs.append(f"data mismatch {bad[:3]}")
        for k in ("overlap", "outside", "clipped", "fieldOverlap", "trunc"):
            if p[k]: errs.append(f"{k} {p[k][:3]}")
        if p["headerOverlap"]: errs.append("header overlap")
        if p["lang"] != lang: errs.append(f"lang {p['lang']}")
        errs += mock_checks(p, rec, lang)
        cbad, fav = console_verdict(p)
        if p["external"] or cbad or p["cookies"] or p["cookie"] or p["scripts"] or p["imgs"]:
            errs.append(f"external/console/cookie/script/img {p['external']} {cbad}")
        if (lg, w) in v2a_layout:
            cols, order, cw, mq6, mq9 = v2a_layout[(lg, w)]
            if (p["columns"], p["mq600"], p["mq960"]) != (cols, mq6, mq9): errs.append(f"columns {p['columns']} != V2-A {cols}")
            if p["cardWidth"] != cw: errs.append(f"cardWidth {p['cardWidth']} != V2-A {cw}")
        info = f"cols={p['columns']} cardW={p['cardWidth']} docH={p['docHeight']}"
        if spec == "refine" and p.get("banner"):
            b = p["banner"]
            info += f" banner[h={round(b['h'])} lines={b['totalLines']} demoLines={b['demoLines']}" + \
                    (f" mockLines={p['mocks'][0]['lines']}" if p["mocks"] else "") + "]"
        bp = before.get((label, p["name"]))
        if bp:
            same = (bp["columns"], bp["cardWidth"], bp["cardOrder"], bp["mq600"], bp["mq960"]) == \
                   (p["columns"], p["cardWidth"], p["cardOrder"], p["mq600"], p["mq960"])
            fh = {f["key"]: f["h"] for f in p["cardFields"]}
            bfh = {f["key"]: f["h"] for f in bp["cardFields"]}
            if not same: errs.append("layout differs from before")
            if fh != bfh: errs.append(f"field heights differ from before {[k for k in fh if fh[k] != bfh.get(k)][:5]}")
            info += f" vs_before[layout_same={same} fieldH_same={fh == bfh} card1_dy={round(p['banner']['firstCardTop'] - bp['banner']['firstCardTop'])} docH {bp['docHeight']}->{p['docHeight']}]"
        if fav: info += f" favicon404(expected)={len(fav)}"
        ok = not errs
        n_ok += ok; n_fail += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'}\t{p['name']}\t{sn} {lang} {w}px\t{info}\t{'; '.join(errs)}")
    for i in res["interactions"]:
        if i["test"].startswith("mouse select zh-TW"):
            sn = i["test"].split()[3]
            want = MOCK_TXT["zh-TW"] if V2D[sn].get("is_mock_data") else None
            got = i.get("mockText")
            ok = (i["location"].endswith(f"/FIA01/{sn}?lang=zh-TW") and i["lang"] == "zh-TW" and i["sn"] == sn and got == want
                  and i.get("mockCount", int(want is not None)) == int(want is not None))
            rule = f"R5 want={want!r}"
        else:
            ok, rule = i["pass"], "as recorded"
        n_ok += ok; n_fail += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'}\tinteraction\t{i['test']}\t{rule}\t"
                     f"{json.dumps({k: v for k, v in i.items() if k not in ('test', 'pass')}, ensure_ascii=False)[:260]}")
    counts["judged_items"] = counts["v2_product_checks"] + counts["v1_checks"] + counts["v2_404_checks"] + counts["interactions"]
    summary[label] = (n_ok, n_fail, counts)
    lines.append(f"-- {label}: {n_ok} PASS, {n_fail} FAIL | pages={counts['pages_total']} = V2 product {counts['v2_product_checks']}"
                 f" + V1 {counts['v1_checks']} + V2 404 {counts['v2_404_checks']} + helper (interaction start pages, not judged)"
                 f" {len(counts['helper_pages_not_judged'])} {counts['helper_pages_not_judged']}; judged items = page checks"
                 f" {counts['judged_items'] - counts['interactions']} + interactions {counts['interactions']} = {counts['judged_items']}\n")
lines.append("SUMMARY: " + ", ".join(f"{b} {a} PASS / {f} FAIL" for b, (a, f, _) in summary.items()))
OUTF.write_bytes(("\n".join(lines) + "\n").encode())
print("\n".join(l for l in lines if not l.startswith("PASS")))
