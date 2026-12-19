r"""Carmona 400 kV against the report over r 0-78 (Fig 1-8, carmona_ref), per time, for joined B1 + B2 + C records; with the French exchange, the unit Q and the RES P / Q
that move it (RUNLOG S34 sec 212).  usage: python iberia_eq\pscad\pre_event_fit.py <C run>:<B2>:<B1> [..]   (env PSCAD_RUNS)"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "rms"))
import carmona_ref as CR; from legacy_out import load; from pmu import pmu
T = [1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 54, 58, 60, 62, 65, 70, 75, 76.3, 76.7, 77.2, 77.5, 77.9, 78.4]
tr, vr = CR.fig18()[:2]; w = lambda x, y, a: float(np.mean(y[(x > a - .25) & (x < a + .25)]))
print("r          " + " ".join(f"{q:6g}" for q in T)); print("report CAR " + " ".join(f"{np.interp(q, tr, vr):6.1f}" for q in T))
for a in sys.argv[1:]:
    seg = []
    for k, n in enumerate(a.split(":")):
        t, c = load(os.path.join(os.environ["PSCAD_RUNS"], n), "v2"); seg.append((t - 12, c))
    hi = {0: 99, 1: 76, 2: 55}; D = {}
    for k, (r, c) in enumerate(seg):
        lo = 76 if k == 0 else 55 if k == 1 else 0; m = [q for q in T if lo <= q < hi[k] - .3 or (k == 0 and q >= 76)]
        for b in ("CAR", "MAD", "CAT"):
            p = pmu(r, *(c[f"V_{b}[{j}]"] for j in (1, 2, 3)), cycles=3); x, v = np.asarray(p["t"]), np.asarray(p["V"])
            for q in m: D[b, q] = w(x, v, q)
            if b == "CAR": g = np.arange(max(lo, .5), min(hi[k], 78.7), .05); D.setdefault("e", []).append(np.interp(g, x, v) - np.interp(g, tr, vr))
        for q in m: D["PFR", q], D["QFR", q] = w(r, c["PFR"], q), w(r, c["QFR"], q)
    e = np.concatenate(D["e"]); print(f"{a.split(':')[0]}: mean |error| {np.abs(e).mean():.2f}, mean {e.mean():+.2f}, rms {np.sqrt((e**2).mean()):.2f} kV")
    g = lambda q: D.get(("CAR", q), np.nan) - np.interp(q, tr, vr); print(" CAR-report " + " ".join(f"{g(q):+6.1f}" for q in T))
    for b in ("MAD", "CAT", "PFR", "QFR"): print(f" {b:10s}" + " ".join(f"{D.get((b, q), np.nan):6.0f}" for q in T))
