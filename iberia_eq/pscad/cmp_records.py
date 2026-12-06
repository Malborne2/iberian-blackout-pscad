r"""Are two PSCAD runs the same? First time each channel group departs from a reference run (RUNLOG S32 sec 6, claude-mac).

usage: python iberia_eq/pscad/cmp_records.py <ref run> <run> [--tol 1e-3] [--t0 12] [--from R] [--to R]
Compares every common channel on the common time grid (relative to each channel's range in the reference). Prints the
earliest report time r at which any channel departs by more than --tol, the 10 channels that depart first, and the max
deviation per channel group (bus V, SyncUnit, RES_Plant, other). Use: a patched case that must equal its unpatched twin
until a known time (e.g. patch_dsoshed.py: until the first LFDD step); a restart that must reproduce its base.
By default only build-independent channels (bus voltages, PFR, breakers, M_ES ...): PSCAD numbers unit / plant instances per
build, so 'SyncUnit(3)' in two builds can be different units (--instances to include them within one build).
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("run"); ap.add_argument("--tol", type=float, default=1e-3)
ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--from", dest="a", type=float); ap.add_argument("--to", type=float)
ap.add_argument("--instances", action="store_true", help="also compare per-instance channels (SyncUnit(3):POUT ...): only valid within ONE build, PSCAD renumbers instances per build")
A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
t1, c1 = load(os.path.join(RUNS, A.ref), "v2"); t2, c2 = load(os.path.join(RUNS, A.run), "v2")
r1, r2 = t1 - A.t0, t2 - A.t0
lo = max(r1[0], r2[0], A.a if A.a is not None else -1e9); hi = min(r1[-1], r2[-1], A.to if A.to is not None else 1e9)
grid = r1[(r1 >= lo) & (r1 <= hi)]
common = sorted(k for k in set(c1) & set(c2) if A.instances or "(" not in k.split(":")[0])
print(f"{A.ref} vs {A.run}: {len(common)} common channels (only in ref {len(set(c1) - set(c2))}, only in run {len(set(c2) - set(c1))}); r {lo:.3f}-{hi:.3f}")
first = []; grp = {}
for k in common:
    a = np.interp(grid, r1, c1[k]); b = np.interp(grid, r2, c2[k]); rng = max(np.ptp(a), 1e-6)
    d = np.abs(a - b) / rng; i = np.flatnonzero(d > A.tol)
    g = "bus V" if k.startswith("V_") else "SyncUnit" if k.startswith(("SyncUnit", "PumpUnit")) else "RES_Plant" if k.startswith("RES_Plant") else "other"
    grp[g] = max(grp.get(g, 0.0), float(d.max()))
    if len(i): first.append((grid[i[0]], k, float(d.max())))
first.sort()
if not first: print(f"IDENTICAL within {A.tol:g} (relative to range) on r {lo:.3f}-{hi:.3f}")
else:
    print(f"first departure at r {first[0][0]:.3f} ({len(first)} channels depart > {A.tol:g}); earliest:")
    for x, k, m in first[:10]: print(f"   r {x:8.3f}  {k:28s} max rel dev {m:.3g}")
print("max relative deviation per group: " + ", ".join(f"{g} {v:.3g}" for g, v in sorted(grp.items())))
