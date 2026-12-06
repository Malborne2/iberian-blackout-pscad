r"""Catalonia / CE slip check of PSCAD stage-C runs from their records (S31 sec 122), the criterion of fullnet_swing.py.

usage: python iberia_eq\pscad\slip_check.py <run> [<run> ...] [--from 79.6] [--to 81.4]
Units identified by their r 76.1-76.6 POUT: G2 0.855, G3 0.789, G1 (Almaraz) ~0.64, CEW (CE, P0 -795 on 50 GVA) ~ -0.016.
Rotor angles from integrated Wspd: G2 / G3 vs G1 (> 180 deg = Catalonia slips) and CEW vs G1 (first +180 deg = the Iberia - CE
slip), Iberian median speed through 49.5 / 49 / 48 Hz.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--from", dest="a", type=float, default=79.6)
ap.add_argument("--to", type=float, default=81.4); A = ap.parse_args()
for run in A.runs:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - 12; W = {}; U = []
    for u in sorted({k.split(':')[0] for k in c if k.endswith(':Wspd') and k.startswith('SyncUnit')}):
        p = np.mean(c[u + ':POUT'][(r > 76.1) & (r < 76.6)]); U.append((u, p))
        for nm, pv, tol in (("G2", 0.855, 0.01), ("G3", 0.789, 0.01), ("G1", 0.64, 0.03)):
            if abs(p - pv) < tol: W[nm] = c[u + ':Wspd']
    cew = min(U, key=lambda x: abs(x[1] + 0.0159))[0]; W["CEW"] = c[cew + ':Wspd']
    m = (r >= A.a) & (r <= A.to); dt = r[1] - r[0]; rr = r[m]
    ang = lambda g: np.cumsum(W[g][m] - W["G1"][m]) * dt * 180 / np.pi
    ce = ang("CEW"); tce = next((rr[j] for j in range(len(rr)) if ce[j] > 180), None)
    a2, a3 = np.max(np.abs(ang("G2"))), np.max(np.abs(ang("G3")))
    ib = [c[u + ':Wspd'] for u, p in U if 0.2 < p < 1.2 and u not in ()]
    fm = np.median(np.array(ib), axis=0) / (2 * np.pi)
    cr = [next((r[j] for j in range(len(r)) if r[j] > 76 and fm[j] < lv), None) for lv in (49.5, 49.0, 48.0)]
    s = lambda v: f"{v:6.2f}" if v else "   -  "
    print(f"{run:18s} f<49.5/49/48 {s(cr[0])} {s(cr[1])} {s(cr[2])} | CE slip {s(tce)} | G2/G3 vs G1 max {a2:5.0f}/{a3:5.0f} deg -> "
          f"{'CATALONIA IN STEP' if max(a2, a3) < 180 else 'Catalonia slips'}")
