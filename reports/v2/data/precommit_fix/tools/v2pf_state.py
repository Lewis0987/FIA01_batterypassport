"""Snapshot of every commit-candidate file: raw SHA256, raw blob id, Git clean-filter blob id, text/eol attrs.
Read-only Git (hash-object without -w, check-attr). usage (repo root): v2pf_state.py <out.json>"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def git(*a, inp=None):
    r = subprocess.run(["git", "--no-optional-locks", *a], capture_output=True, input=inp, check=True)
    return r.stdout.decode("utf-8")


files = [p for p in git("-c", "core.quotepath=off", "ls-files", "-z", "-c", "-o", "--exclude-standard").split("\0") if p]
files = sorted(set(files))
stdin = ("\n".join(files) + "\n").encode()
filt = git("hash-object", "--stdin-paths", inp=stdin).split()          # clean filter by path attrs
raw = git("hash-object", "--no-filters", "--stdin-paths", inp=stdin).split()
attr = git("check-attr", "--stdin", "text", "eol", inp=stdin).splitlines()
A = {}
for line in attr:
    p, k, v = line.rsplit(": ", 2)
    A.setdefault(p, {})[k] = v
rec = {}
for p, f, r in zip(files, filt, raw):
    b = Path(p).read_bytes()
    rec[p] = dict(sha256=hashlib.sha256(b).hexdigest(), size=len(b), crlf=b.count(b"\r\n"), cr=b.count(b"\r"),
                  raw_blob=r, clean_blob=f, same=(f == r), text=A[p]["text"], eol=A[p]["eol"])
Path(sys.argv[1]).write_bytes(json.dumps(rec, ensure_ascii=False, indent=0, sort_keys=True).encode() + b"\n")
print(len(rec), "files;", sum(not v["same"] for v in rec.values()), "would be changed by clean filter")
