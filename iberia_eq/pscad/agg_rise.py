r"""Filtered-voltage rise of every RES_Plant over time, in kV on the 400 kV base (RUNLOG S32, agent claude-mac).

usage: python iberia_eq/pscad/agg_rise.py <run> [<run> ...] [--at 77 77.5 78 78.5 79 79.5 80] [--pre 76 76.5]
Per plant: rise of VDF over its r --pre mean, at each --at time (kV = 400 x pu), the first stage step (STGSH change) and the
plant's pre-event P (MW, from VD ID). Used to choose the aggregate stage thresholds (make_stagec agg keys are dV over the
plant's own pre-event value) so that a stage fires at a wanted time. Static reading only: a changed cascade changes the
voltages (sec 121), so this brackets a scan; it does not predict a run.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--at", type=float, nargs="+", default=[77, 77.5, 78, 78.5, 79, 79.5, 80])
ap.add_argument("--pre", type=float, nargs=2, default=[76.0, 76.5]); a = ap.parse_args()
for run in a.runs:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - a.t0
    inst = sorted({k.split(":")[0] for k in c if k.endswith(":STGSH")}, key=lambda s: int(s[s.index("(") + 1:-1]))
    pre = (r >= a.pre[0]) & (r <= a.pre[1])
    print(f"{run}: plant | P0 MW | rise kV at r " + " ".join(f"{x:6.1f}" for x in a.at) + " | first stage step")
    for i in inst:
        v, s = c[i + ":VDF"], c[i + ":STGSH"]; p = v[pre].mean()
        P0 = np.nan
        if i + ":VD" in c and i + ":ID" in c: P0 = float(np.mean((c[i + ":VD"] * c[i + ":ID"])[pre]))
        k = np.flatnonzero(np.abs(np.diff(s)) > 1e-3); first = f"{r[k[0] + 1]:.2f} -> {s[k[0] + 1]:.2f}" if len(k) else "-"
        rise = [400 * (v[np.searchsorted(r, x)] - p) for x in a.at]
        print(f"  {i:15s} {P0:8.3g} | " + " ".join(f"{x:+6.1f}" for x in rise) + f" | {first}")
