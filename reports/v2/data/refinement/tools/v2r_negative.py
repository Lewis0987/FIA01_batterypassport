"""Negative controls for the improved judgement rules: each rule must still FAIL on a real problem.
Functions are taken verbatim (ast) from v2r_http.py / v2r_analyze.py; nothing is re-implemented.
usage: v2r_negative.py <out txt>"""
import ast
import html as H
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).parent
ns = {"re": re, "H": H, "json": json, "quote": quote, "unquote": unquote}


def load_defs(file, names):
    tree = ast.parse((HERE / file).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.Assign)) and (
                getattr(node, "name", None) in names or
                (isinstance(node, ast.Assign) and any(getattr(t, "id", None) in names for t in node.targets))):
            exec(compile(ast.Module([node], []), file, "exec"), ns)


load_defs("v2r_http.py", {"echo_split", "markers", "FILE_MARKERS", "LEAK", "up"})
load_defs("v2r_analyze.py", {"console_entries", "console_verdict"})
rows = []


def expect(name, cond):
    rows.append(f"{'PASS' if cond else 'FAIL'}\t{name}")


# R2: echo vs leak
ok_body = '<dd class="value">data</dd><dd class="value">products.json</dd>'
e_ok, rest, _ = ns["echo_split"](ok_body, "data", "products.json")
expect("R2 accepts exact echo of visitor input", e_ok and not [m for m in ns["LEAK"] if m in rest])
e_ok, rest, _ = ns["echo_split"](ok_body + "<p>see products.json</p>", "data", "products.json")
expect("R2 still flags 'products.json' outside the echo", [m for m in ns["LEAK"] if m in rest] == ["products.json"])
e_ok, _, _ = ns["echo_split"]('<dd class="value">data</dd><dd class="value">other.json</dd>', "data", "products.json")
expect("R2 flags an echo that is not the visitor input", e_ok is False)
e_ok, _, _ = ns["echo_split"]('<dd>data</dd><dd><script>x</script></dd>', "data", "<script>x</script>")
expect("R2 flags unescaped echo (V1 markup)", e_ok is False)
expect("R2 file markers scan the whole body incl. echo", ns["markers"]('<dd class="value">{"product_sn": "x"}</dd>') != {})
expect("R2 internal path detected", "internal" in ns["markers"]("D:\\lewis_ProJ\\v2\\app\\main.py"))
# R1: percent-encoding
expect("R1 case-only difference accepted", ns["up"]("/static/%2E%2E/x") == ns["up"]("/static/%2e%2e/x"))
expect("R1 normalized path rejected", ns["up"]("/data/products.json") != ns["up"]("/static/../data/products.json"))
expect("R1 decoded vs encoded rejected", ns["up"]("/static/../x") != ns["up"]("/static/%2e%2e/x"))
expect("R1 only %XX triplets are case-folded", ns["up"]("/Static/x") != ns["up"]("/static/x"))
# R4: console
base = {"url": "http://127.0.0.1:8001/FIA01/9875513-04158", "httpStatus": 200, "console": []}


def con(entries, statuses=None, url=None, status=200, self_404=False):
    p = dict(base, consoleRaw=entries, statuses=statuses or {}, httpStatus=status)
    if url:
        p["url"] = url
    return ns["console_verdict"](p, self_404=self_404)


fav = {"source": "network", "level": "error", "text": "Failed to load resource: the server responded with a status of 404 (Not Found)",
       "url": "http://127.0.0.1:8001/favicon.ico"}
expect("R4 favicon 404 accepted", con([fav]) == ([], ["http://127.0.0.1:8001/favicon.ico"]))
expect("R4 favicon from another origin rejected", con([dict(fav, url="http://127.0.0.1:9999/favicon.ico")])[0] != [])
expect("R4 favicon with status 500 rejected",
       con([dict(fav, text=fav["text"].replace("404 (Not Found)", "500 (Internal Server Error)"))])[0] != [])
expect("R4 favicon recorded status != 404 rejected", con([fav], {"http://127.0.0.1:8001/favicon.ico": 200})[0] != [])
expect("R4 404 of a page resource (CSS) rejected", con([dict(fav, url="http://127.0.0.1:8001/static/css/label.css")])[0] != [])
expect("R4 JS exception rejected", con([{"source": "exception", "level": "error", "text": "Uncaught", "url": None}])[0] != [])
expect("R4 console.warning rejected", con([{"source": "console-api", "level": "warning", "text": "x", "url": None}])[0] != [])
expect("R4 self-404 rejected on a normal page", con([dict(fav, url=base["url"])])[0] != [])
expect("R4 self-404 accepted only on a 404 test page",
       con([dict(fav, url="http://127.0.0.1:8001/FIA01/0000000-00000")], url="http://127.0.0.1:8001/FIA01/0000000-00000",
           status=404, self_404=True)[0] == [])
expect("R4 self-404 rejected when page status is 200",
       con([dict(fav, url="http://127.0.0.1:8001/FIA01/x")], url="http://127.0.0.1:8001/FIA01/x", status=200, self_404=True)[0] != [])

Path(sys.argv[1]).write_bytes(("\n".join(rows) + f"\n\nSUMMARY: {sum(r.startswith('PASS') for r in rows)} / {len(rows)} negative "
                               "controls behave as required (rule still rejects the real problem)\n").encode())
print("\n".join(rows[-3:]), f"\n{sum(r.startswith('PASS') for r in rows)}/{len(rows)}")
