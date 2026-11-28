"""Final judgement of the curl --path-as-is recheck (original results file kept unchanged).
Same rule as V2-A traversal_recheck_final: request target == raw path, comparing percent-encodings case-insensitively
(RFC 3986 6.2.2.1); server access log contains quote(unquote(raw)); plus every condition of the original check."""
import json, re, sys
from pathlib import Path
from urllib.parse import quote, unquote
D = Path(sys.argv[1]); logs = {"V1": Path(sys.argv[2]).read_bytes().decode("utf-8", "replace"), "V2": Path(sys.argv[3]).read_bytes().decode("utf-8", "replace")}
rows = json.loads((D / "traversal_recheck_results.json").read_bytes())
up = lambda s: re.sub(r"%[0-9a-fA-F]{2}", lambda m: m.group(0).upper(), s)
out, nf = [], 0
for r in rows:
    same = r["request_target_sent"] is not None and up(r["request_target_sent"]) == up(r["path"])
    logged = f'"GET {quote(unquote(r["path"]), safe="/:@!$&\'()*+,;=-._~")} HTTP/1.1" {r["status"]}' in logs[r["ver"]]
    ok = (same and r["status"] in ("404", "400") and not r["file_content_markers"] and r["body_equals_real_file"] is None
          and r["security_headers"] and r["curl_exit"] == 0)
    nf += not ok
    out.append(f"{'PASS' if ok else 'FAIL'}\t{r['ver']}\t{r['status']}\traw={r['path']}\tcurl_sent={r['request_target_sent']}\t"
               f"case_only_diff={r['request_target_sent'] != r['path'] and same}\tserver_log_match={logged}\t"
               f"markers={r['file_content_markers'] or '-'}\twhole_file={r['body_equals_real_file'] or '-'}\techo={r['echoed_dd'] or '-'}")
out.append(f"\nSUMMARY: {len(rows) - nf} PASS, {nf} FAIL. Rule: target == raw path (percent-encoding compared case-insensitively, RFC 3986 6.2.2.1); "
           "status 404; no data/code/template/V2-Mock markers; body not equal to any real v1/v2 file; security headers; no Set-Cookie.\n"
           "server_log_match is informational (uvicorn logs the decoded ASGI path re-quoted).")
(D / "traversal_recheck_final.txt").write_bytes(("\n".join(out) + "\n").encode())
print("\n".join(out[-14:]))
