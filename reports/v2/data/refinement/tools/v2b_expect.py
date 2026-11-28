"""Expected V2-B display values computed directly from a products JSON file.

Independent of the app code on purpose (does not import v2.app): the mapping below is written from
v2/docs/DATA_FORMAT.md section 3/5 so the browser and HTTP results are compared with the data file,
not with the program's own output.
"""
import datetime
import html
import json
import re
from pathlib import Path

UI_FIELDS = [  # (ui key, json key or special)
    ("product_type", "product_type"), ("product_sn", "product_sn"), ("model", "model"), ("part_number", "part_number"),
    ("label_date", "label_date"), ("label_version", "label_version"), ("last_updated", "last_updated"),
    ("manufacturing_place", "manufacturing_place"), ("manufacturing_date", "manufacturing_date"),
    ("manufacturer", "manufacturer"), ("voltage", ("voltage", "voltage_unit")),
    ("rated_capacity", ("rated_capacity", "rated_capacity_unit")), ("mass", ("mass", "mass_unit")),
    ("chemistry", "chemistry"), ("ul_information", None), ("other_certifications", "other_certifications"),
    ("safety_precautions", "safety_precautions"), ("extinguishing_agent", "extinguishing_agent"),
    ("hazardous_substances", "hazardous_substances"), ("disposal_recycling", "disposal_recycling"),
    ("collection_symbols", "collection_symbols"), ("documents", "documents"),
]
NA = {"en": "N/A", "zh-TW": "N/A"}


def load(path):
    return {r["product_sn"]: r for r in json.loads(Path(path).read_text(encoding="utf-8-sig"))}


def expected(rec):
    """ui key -> (state, text, items)"""
    out = {}
    for ui, src in UI_FIELDS:
        if src is None:
            out[ui] = ("na", None, [])
            continue
        if isinstance(src, tuple):
            v, u = rec.get(src[0]), rec.get(src[1])
            out[ui] = ("na", None, []) if v is None else ("value", f"{v} {u}", [])
            continue
        v = rec.get(src)
        if v is None:
            out[ui] = ("na", None, [])
        elif isinstance(v, list):
            out[ui] = ("none", None, []) if not v else ("value", None, list(v))
        elif ui == "last_updated":
            d = datetime.datetime.fromisoformat(v)
            off = d.strftime("%z")
            out[ui] = ("value", f"{d:%Y-%m-%d %H:%M} (UTC{off[:3]}:{off[3:5]})", [])
        else:
            out[ui] = ("value", str(v), [])
    return out


DD_RE = re.compile(r'<dd class="value[^"]*" data-state="(\w+)" data-field="(\w+)">(.*?)</dd>', re.S)


def html_fields(text):
    """ui key -> (state, text, items) parsed from the served HTML (raw source, not DOM)."""
    out = {}
    for state, key, inner in DD_RE.findall(text):
        items = [html.unescape(x) for x in re.findall(r"<li>(.*?)</li>", inner, re.S)]
        out[key] = (state, None if items or state != "value" else html.unescape(inner), items)
    return out


def norm_ws(s):
    """CSS white-space: pre-line collapses spaces/tabs and keeps line breaks; trims around breaks."""
    return "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in s.split("\n")).strip()


def compare(exp, got, dom=False):
    """list of mismatches; dom=True compares innerText with pre-line whitespace rules."""
    bad = []
    if list(got) != [k for k, _ in UI_FIELDS]:
        bad.append(f"field order/keys {list(got)}")
    for k, (st, tx, items) in exp.items():
        g = got.get(k)
        if g is None:
            bad.append(f"{k}: missing")
            continue
        gst, gtx, gitems = g
        if gst != st:
            bad.append(f"{k}: state {gst} != {st}")
        elif st == "value" and items:
            gi = [norm_ws(i) for i in gitems] if dom else gitems
            ei = [norm_ws(i) for i in items] if dom else items
            if gi != ei:
                bad.append(f"{k}: items {gitems!r} != {items!r}")
        elif st == "value":
            if (norm_ws(gtx) if dom else gtx) != (norm_ws(tx) if dom else tx):
                bad.append(f"{k}: text {gtx!r} != {tx!r}")
        elif st in ("na", "none"):
            want = "N/A" if st == "na" else None
            if dom and want and (gtx or "").strip() != want:
                bad.append(f"{k}: shows {gtx!r} not N/A")
    return bad
