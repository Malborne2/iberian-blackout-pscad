r"""Stage-B1 / B2 trace of a run chain (S33 sec 1, claude-main): frequency, France import, RES output, named-relay / aggregate
trips and the Carmona bus against Fig 1-8 as printed, to find where a chain leaves the report before stage C.

usage: python iberia_eq\pscad\b2_trace.py <b1 run> <b2 run> [--dt 2]
Run root: env PSCAD_RUNS (default C:\PSCAD_work\v2_runs). Carmona: V_CAR (3-cycle PMU) minus rms/carmona_ref.fig18() (r 0-78.8).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from legacy_out import load
from pmu import pmu
import carmona_ref
ap = argparse.ArgumentParser(); ap.add_argument("b1"); ap.add_argument("b2"); ap.add_argument("--dt", type=float, default=2.0); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
fr, fv = carmona_ref.fig18()
for run in (A.b1, A.b2):
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12
    res = sorted({k.split(':')[0] for k in c if k.startswith('RES_Plant')}); U = [k for k in c if k.endswith(':Wspd') and k.startswith('SyncUnit')]
    q = pmu(t, c["V_CAR[1]"], c["V_CAR[2]"], c["V_CAR[3]"], cycles=3); ok = np.isfinite(q["V"])
    print(f"{run}: r {r[0]:.2f}-{r[-1]:.2f}")
    for x in np.arange(r[0] + 0.5, r[-1], A.dt):
        j = np.searchsorted(r, x); f = np.median([c[u][j] for u in U]) / (2 * np.pi)
        car = np.interp(x, q["t"][ok] - 12, q["V"][ok]); ref = np.interp(x, fr, fv) if x <= fr.max() else np.nan
        print(f"  r {x:5.1f} f {f:.3f} PFR {c['PFR'][j]:7.0f} RES(sum VD ID pu) {sum(c[i+':VD'][j]*c[i+':ID'][j] for i in res):6.2f}"
              f" plants tripped {sum(c[i+':TRIP'][j] > 0.5 for i in res):2d} mean STGSH {np.mean([c[i+':STGSH'][j] for i in res]):.2f}"
              f" | CAR {car:5.1f} kV, Fig 1-8 {ref:5.1f}, diff {car - ref:+5.1f}")
    for i in res:
        st, tr = c[i + ':STGSH'], c[i + ':TRIP']
        steps = [round(float(r[k + 1]), 2) for k in np.where(np.abs(np.diff(st)) > 0.01)[0]]
        if steps: print(f"    {i}: STGSH steps {steps[:4]}, TRIP at {[round(float(r[k + 1]), 2) for k in np.where(np.diff((tr > 0.5).astype(int)) == 1)[0]][:2]}")
