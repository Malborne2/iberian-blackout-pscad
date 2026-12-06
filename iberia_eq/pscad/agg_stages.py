r"""Which RES_Plant OV stages fired in a stage-C run, and how far each plant's filtered voltage rose (S31 sec 109).

usage: python iberia_eq\pscad\agg_stages.py <run> [<run> ...] [--t0 12] [--pre 76 76.5]
Per RES_Plant instance: VDF pre-event mean (r --pre window), its maximum over the run, max rise, the STGSH (summed stage share
fired) at the end and the report times at which STGSH stepped. VD/VDF are the plant's own measured / filtered voltage (as built,
stage3/build_resplant.py); dV thresholds of make_stagec.py agg keys are over the pre-event value, so 'rise' is what they compare.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--pre", type=float, nargs=2, default=[76.0, 76.5]); a = ap.parse_args()
for run in a.runs:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - a.t0
    inst = sorted({k.split(":")[0] for k in c if k.endswith(":STGSH")}, key=lambda s: int(s[s.index("(") + 1:-1]))
    pre = (r >= a.pre[0]) & (r <= a.pre[1])
    print(f"{run}: inst | VDF pre / max / rise | STGSH end | steps (r: STGSH)")
    for i in inst:
        v, s = c[i + ":VDF"], c[i + ":STGSH"]; p = v[pre].mean(); k = np.flatnonzero(np.abs(np.diff(s)) > 1e-3)
        steps = ", ".join(f"{r[j + 1]:.2f}: {s[j + 1]:.3f}" for j in k[:6])
        print(f"  {i:15s} {p:7.2f} / {v[r >= a.pre[0]].max():7.2f} / {v[r >= a.pre[0]].max() - p:+6.2f} | {s[-1]:.3f} | {steps}")
