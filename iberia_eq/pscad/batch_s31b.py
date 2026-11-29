r"""Scheduled PSCAD run of S31 sec 15: the pre-event minute on v5, after the v5c settle (batch_s31.py) is done.

usage: python iberia_eq\pscad\batch_s31b.py      (background; log batch_s31b.log next to this script)
Gate: v5c_20s finished, reached 20 s, machine spread < 100 mHz over its last 2 s, and its snapshot (18 s) exists.
Then: pm_v5c = v5c from the 18 s snapshot to 35.5 s (replay t0 20 s, report 0-76 s compressed 5x: 12:33:15 = 35.0 s),
with a snapshot at 35.0 s (pm_v5c.snp) as the starting point of the 1:1 cascade runs.
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31b.log")
sys.path.insert(0, os.path.join(HERE, "..", "rms"))


def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")


def done(tag):
    f = os.path.join(HERE, f"run_v2_{tag}.out")
    return os.path.exists(f) and any(k in open(f, errors="replace").read() for k in ("outputs copied", "RUN FAILED", "Traceback"))


log("waiting for v5c_20s (launched by batch_s31.py)")
while not done("v5c_20s"): time.sleep(60)
from pscad_ref import ref
snp = r"C:\PSCAD_work\v2_runs\v5c_20s\v5c_20s.snp"
try:
    R = ref("v5c_20s"); s = R["t"] >= R["t"][-1] - 2.0; sp = (R["w"][s].max(1) - R["w"][s].min(1)) * 50e3
    log(f"v5c_20s end {R['t'][-1]:.2f} s, spread last 2 s {sp.max():.1f} mHz, snapshot {'found' if os.path.exists(snp) else 'MISSING'}")
except Exception as e:
    log(f"v5c_20s unreadable: {e}; not started"); sys.exit()
if R["t"][-1] < 19.5 or sp.max() > 100 or not os.path.exists(snp):
    log("v5c not stable / incomplete / no snapshot: pm_v5c NOT started"); sys.exit()
out = open(os.path.join(HERE, "run_v2_pm_v5c.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), "pm_v5c", "--work", r"C:\PSCAD_work\v5c", "--from", snp, "--dur", "35.5",
                  "--snap", "35.0", "--affinity", "4", "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
log("launched pm_v5c (v5c 18 -> 35.5 s, snapshot at 35.0 s)")
