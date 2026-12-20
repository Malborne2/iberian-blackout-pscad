r"""Rise r 0-55 of B1 records: Carmona minus the report (Fig 1-8) and the change of other quantities from the first run (RUNLOG S34 sec 218).
usage: python iberia_eq\pscad\rise_cmp.py <ref B1 run> <B1 run> [..]   (env PSCAD_RUNS)"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "rms")); from legacy_out import load; from pmu import pmu; import carmona_ref as CR
tr, vr = CR.fig18()[:2]; T = (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 54); D = {}; print("r                " + " ".join(f"{q:6g}" for q in T) + "   mean |err| r 1-54.5")
for k in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], k), "v2"); r = t - 12; D[k] = {}
    for b in ("CAR", "GRA_TS", "BAD_TS", "SCE", "MAD"):
        p = pmu(t, *(c[f"V_{b}[{q}]"] for q in (1, 2, 3)), cycles=3); x, v = np.asarray(p["t"]) - 12, np.asarray(p["V"]); D[k][b] = np.array([v[(x > a - .5) & (x < a + .5)].mean() for a in T])
        if b == "CAR": g = np.arange(1, 54.5, .05); e = np.interp(g, x, v) - np.interp(g, tr, vr)
    D[k]["PFR"] = np.array([c["PFR"][(r > a - .5) & (r < a + .5)].mean() for a in T]); print(f"{k:8s} CAR-rep " + " ".join(f"{v - np.interp(a, tr, vr):+6.1f}" for a, v in zip(T, D[k]["CAR"])) + f"   {np.abs(e).mean():.2f} (mean {e.mean():+.2f})")
z = sys.argv[1]
for b in ("GRA_TS", "BAD_TS", "SCE", "MAD", "PFR"):
    print(f"{z:8s} {b:7s} " + " ".join(f"{v:6.0f}" for v in D[z][b]))
    for k in sys.argv[2:]: print(f"  {k:8s} chg    " + " ".join(f"{v:+6.1f}" for v in D[k][b] - D[z][b]))
