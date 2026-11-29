r"""Scheduled PSCAD batch of S31 sec 13: start after v5b_20s has finished, only if v5b is stable.

usage: python iberia_eq\pscad\batch_s31.py [--gate v5b_20s | --no-gate]   (background; writes batch_s31.log next to this script)
Gate: v5b_20s finished ("outputs copied") and its machine frequency spread (max - min of the SyncUnit speeds) stays
below 100 mHz over its last 2 s (pscad_ref series). If not: log and stop (no runs).
Then launches, 90 s apart (AGENTS.md: own work folders; at most 8 PSCAD at once):
  rd_v5b_20s : v5b with the HVDC block at 12 s (set_live 43.160 -> 12.0), cold 20 s: v5 ring-down vs the RMS twin
  v5c_20s    : v5 with the pre-event tie calibrated to ~500 MW (ce.P_t 795), cold 20 s, snapshot at 18 s (event base)
"""
import argparse, os, subprocess, sys, time
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--gate", default="v5b_20s", help="run whose stability gates the batch")
ap.add_argument("--no-gate", action="store_true", help="launch at once (S31 sec 17: the v5b_20s gate run carries the faulty PSS)")
A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31.log")
sys.path.insert(0, os.path.join(HERE, "..", "rms"))


def log(m):
    open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")


def done(tag):
    f = os.path.join(HERE, f"run_v2_{tag}.out")
    return os.path.exists(f) and any(k in open(f, errors="replace").read() for k in ("outputs copied", "RUN FAILED", "Traceback"))


log("no gate: launching now" if A.no_gate else f"waiting for {A.gate}")
while not A.no_gate and not done(A.gate): time.sleep(30)
from pscad_ref import ref
if A.no_gate: pass
else:
  try:
    R = ref(A.gate); s = R["t"] >= R["t"][-1] - 2.0; sp = (R["w"][s].max(1) - R["w"][s].min(1)) * 50e3
    log(f"{A.gate} finished at {R['t'][-1]:.2f} s; spread last 2 s max {sp.max():.1f} mHz")
  except Exception as e:
    log(f"{A.gate} output unreadable: {e}; batch not started"); sys.exit()
  if R["t"][-1] < 19.5 or sp.max() > 100:
    log(f"{A.gate} not stable / not complete: batch NOT started"); sys.exit()
runs = [("rd_v5b_20s", r"C:\PSCAD_work\rd_v5b", ["--dur", "20"], "4"),
        ("v5c_20s", r"C:\PSCAD_work\v5c", ["--dur", "20", "--snap", "18"], "6")]
for tag, work, extra, cpu in runs:
    out = open(os.path.join(HERE, f"run_v2_{tag}.out"), "w")
    subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), tag, "--work", work, *extra, "--affinity", cpu, "--priority", "High",
                      "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
    log(f"launched {tag} ({work}, {' '.join(extra)}, CPU {cpu})"); time.sleep(90)
log("batch launched")
