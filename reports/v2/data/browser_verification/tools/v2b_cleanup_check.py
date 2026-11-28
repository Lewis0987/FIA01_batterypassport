import datetime, hashlib, shutil, subprocess, sys
from pathlib import Path
S, E = Path(sys.argv[1]), Path(sys.argv[2])
L = E / "server_logs"; L.mkdir(exist_ok=True)
sums = []
for f in ("server_v1", "server_v2", "server_v2_fixture"):
    src = S / "v2b_bv" / f"{f}.log"
    shutil.copyfile(src, L / f"{f}.log.bin")
    b = (L / f"{f}.log.bin").read_bytes()
    assert b == src.read_bytes()
    sums.append(f"{hashlib.sha256(b).hexdigest()} *{f}.log.bin\tbytes={len(b)} crlf_lines={b.count(bytes([13,10]))} (raw uvicorn console bytes, identical to scratchpad original)")
    c = (S / "v2b_bv" / f"{f}_control.txt").read_bytes().replace(b"\r\n", b"\n")
    (L / f"{f}_control.txt").write_bytes(c)
(L / "SHA256SUMS.txt").write_bytes(("\n".join(sums) + "\n").encode())
ns = subprocess.run(["netstat", "-ano"], capture_output=True).stdout.decode("mbcs", "replace").replace("\r\n", "\n").splitlines()
hits = [l for l in ns if any(f":{p} " in l for p in (8000, 8001, 9231, 9232, 9233))]
listen = [l for l in hits if "LISTENING" in l or "ESTABLISHED" in l]
ps = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
    "Get-CimInstance Win32_Process | Where-Object { $_.Name -in 'chrome.exe','msedge.exe','node.exe','python.exe' } | "
    "ForEach-Object { '{0}`t{1}`t{2}' -f $_.ProcessId, $_.Name, $_.CommandLine }"], capture_output=True).stdout.decode("utf-8", "replace").replace("\r\n", "\n")
mine = [l for l in ps.splitlines() if any(k in l for k in ("v2b_chrome_profile", "v2b_edge_profile", "v2b_bv", "uvicorn", "srvctl2", "v2b_cdp", "9231", "9232", "9233"))]
out = [datetime.datetime.now().isoformat(timespec="seconds"),
       "## netstat lines for 8000/8001 (servers) and 9231-9233 (CDP)"] + (hits or ["none"]) + \
      [f"LISTENING/ESTABLISHED: {len(listen)} -> {'ports released (only TIME_WAIT)' if not listen else 'NOT released'}",
       "## chrome/msedge/node/python processes whose command line refers to this verification (profiles, uvicorn, srvctl2, CDP ports)"] + \
      (mine or ["none"]) + [f"RESULT: {'PASS' if not listen and not mine else 'FAIL'}"]
(E / "port_pid_check.txt").write_bytes(("\n".join(out) + "\n").encode())
print("\n".join(out[-6:])); print("\n".join(sums))
