r"""Item 4 test (S31 sec 40): does PSCAD lose synchronism with France by itself? rp6k from its 23.0 s snapshot, BRKFR off.

usage: python iberia_eq\pscad\batch_s31g.py      (background; log batch_s31g.log next to this script)
Waits until rp6k (batch_s31f.py) has written its snapshot C:\PSCAD_work\rp6k\v2.gf81_x86\rp6k.snp (23.0 s = 12:32:55,
before event 3) and the file size has been stable for 2 min; copies it next to v2_runs\rp6k\run.log (SnapTime 23.0).
Case rp6k_nob = copy of rp6k with the forced France separation disabled: set_live.py --cmp 32.735=1000 (value only,
snapshot-safe). Runs from the snapshot to 36.5 s, --no-health, CPU 12. The twin (rms_replay.py --oos 120 --oos-bus MAD)
never slips: the system angle Madrid - CE-West stays below 40 deg at 4.5 GW import (S31 sec 40), so the separation is
forced there; this run shows whether PSCAD's large-disturbance behaviour separates Iberia without the forcing
(report: 49.5 Hz at 12:33:20.18 before the AC separation at 12:33:21.4-21.5).
"""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31g.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
SNP = r"C:\PSCAD_work\rp6k\v2.gf81_x86\rp6k.snp"; RUN = r"C:\PSCAD_work\v2_runs\rp6k"
log("waiting for the rp6k snapshot")
last = -1; stable = 0
while True:
    if os.path.exists(SNP):
        sz = os.path.getsize(SNP); stable = stable + 1 if sz == last and sz > 0 else 0; last = sz
        if stable >= 4: break
    rp = open(os.path.join(HERE, "run_v2_rp6k.out"), errors="replace").read() if os.path.exists(os.path.join(HERE, "run_v2_rp6k.out")) else ""
    if "RUN FAILED" in rp and not os.path.exists(SNP): log("rp6k failed before its snapshot: not started"); sys.exit()
    time.sleep(30)
shutil.copy(SNP, os.path.join(RUN, "rp6k.snp")); log(f"snapshot copied ({last} bytes)")
dst = r"C:\PSCAD_work\rp6k_nob"; os.makedirs(dst, exist_ok=True); shutil.copy(r"C:\PSCAD_work\rp6k\v2.pscx", os.path.join(dst, "v2.pscx"))
r = subprocess.run([sys.executable, os.path.join(HERE, "set_live.py"), "--pscx", os.path.join(dst, "v2.pscx"), "--cmp", "32.735=1000"],
                   cwd=HERE, capture_output=True, text=True); log("set_live: " + r.stdout.strip() + r.stderr.strip())
if r.returncode or "on 1" not in r.stdout: log("BRKFR compare not found: not started"); sys.exit()
shutil.copy(os.path.join(HERE, "build_rp6k.out"), os.path.join(HERE, "build_rp6k_nob.out"))
out = open(os.path.join(HERE, "run_v2_rp6k_nob.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), "rp6k_nob", "--work", dst, "--from", os.path.join(RUN, "rp6k.snp"), "--dur", "36.5",
                  "--no-health", "--affinity", "12", "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
log("launched rp6k_nob (rp6k from 23.0 s, BRKFR disabled, to 36.5 s)")
