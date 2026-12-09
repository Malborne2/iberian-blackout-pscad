r"""Twin vs PSCAD over a time segment: fundamental bus voltages (pmu.py) and frequency on a grid of report times (RUNLOG S34 sec 22).

usage: python iberia_eq/pscad/twin_dyn_cmp.py <twin .npz> <PSCAD run> [<PSCAD run> ...] --r 0 5 10 ... [--buses CAR GRA WAN BAD-TS CAT MAD] [--win 1.0]
PSCAD records are joined in order (B1, B2, C); r = t - 12 for both (twin --t0 12 --tw 1). Mean over the --win s before each r.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); ALT = [r"C:\PSCAD_work\claude-mac\v2_runs"]
ap = argparse.ArgumentParser(); ap.add_argument("twin"); ap.add_argument("runs", nargs="+"); ap.add_argument("--r", type=float, nargs="+", required=True)
ap.add_argument("--buses", nargs="+", default=["CAR", "GRA", "WAN", "BAD-TS", "SCE", "CAT", "MAD", "NW"]); ap.add_argument("--win", type=float, default=1.0); A = ap.parse_args()
d = np.load(A.twin, allow_pickle=True); bl = list(d["buses"]); rt = d["t"] - 12.0
def rec(run):
    for root in [RUNS] + ALT:
        if os.path.exists(os.path.join(root, run, "v2.infx")): return load(os.path.join(root, run), "v2")
    raise FileNotFoundError(run)
P = {}
for run in A.runs:
    t, c = rec(run)
    for b in A.buses:
        k = "V_" + b.replace("-", "_")
        if f"{k}[1]" not in c: continue
        ph = [np.asarray(c[f"{k}[{j}]"]) for j in (1, 2, 3)]; m_ = min(len(t), *map(len, ph)); q = pmu(t[:m_], *(p[:m_] for p in ph), cycles=3)
        P.setdefault(b, []).append((q["t"] - 12.0, q["V"], q["f"]))
def pv(b, r):
    for tt, v, f in P.get(b, []):
        m = (tt > r - A.win) & (tt <= r)
        if m.any(): return v[m].mean(), f[m].mean()
    return np.nan, np.nan
print(f"twin {os.path.basename(A.twin)} vs PSCAD {'+'.join(A.runs)} (fundamental kV, twin - PSCAD; f in Hz from {A.buses[0]})")
print(f"{'r':>5s} " + " ".join(f"{b:>15s}" for b in A.buses) + f" {'f PSCAD':>8s} {'f twin':>7s}")
for r in A.r:
    mt = (rt > r - A.win) & (rt <= r); row = []
    for b in A.buses:
        v, _ = pv(b, r); vt = d["V"][mt, bl.index(b)].mean() if b in bl and mt.any() else np.nan
        row.append(f"{vt:6.1f}/{v:6.1f}{vt - v:+3.0f}" if np.isfinite(vt) else f"{'-':>15s}")
    _, fp = pv(A.buses[0], r); ft = 50 * d["w"][mt].mean() if mt.any() else np.nan
    print(f"{r:5.1f} " + " ".join(f"{x:>15s}" for x in row) + f" {fp:8.4f} {ft:7.4f}")
