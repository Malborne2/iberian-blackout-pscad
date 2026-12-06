r"""PSCAD minus twin bus voltages over time (S31 sec 86): offset at r 0 vs drift.

usage: python iberia_eq\pscad\twin_diff.py <run folder under v2_runs, or a work folder> --twin e1a_full [--times 0,5,10,15,20]
PSCAD: 3-cycle PMU voltage (pmu.py) of V_<bus>, 1 s means; twin: rms/sweep/cal_<twin>.npz. Report time r = t - 12.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--twin", required=True); ap.add_argument("--times", default="0,5,10,15,20")
ap.add_argument("--buses", default="WAN,BAD_TS,BAD,CAC,GRA,SCE,MAD,VAL"); a = ap.parse_args()
src = a.run if os.path.isabs(a.run) else os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.run)
t, c = load(src, "v2"); r = t - 12
d = np.load(os.path.join(HERE, "..", "rms", "sweep", f"cal_{a.twin}.npz"), allow_pickle=True)
tr = d["t"] - 12; tb = [str(b).replace("-", "_") for b in d["buses"]]; TV = d["V"] * (400 if d["V"].max() < 5 else 1)
T = [float(x) for x in a.times.split(",")]
print(f"{'bus':8s} " + " ".join(f"r{x:>5g}" for x in T) + "   (PSCAD - twin, kV, 1 s means)")
for b in a.buses.split(","):
    if f"V_{b}[1]" not in c or b not in tb: continue
    q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); qr = q["t"] - 12
    row = []
    for x in T:
        m = (qr >= x - 0.5) & (qr < x + 0.5); mt = (tr >= x - 0.5) & (tr < x + 0.5)
        row.append(f"{np.mean(q['V'][m]) - np.mean(TV[mt, tb.index(b)]):+6.1f}" if m.any() and mt.any() else "   n/a")
    print(f"{b:8s} " + " ".join(row))
