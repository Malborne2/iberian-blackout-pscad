r"""Gate after stage B of the cold chains v90 / v92 (paper 2026-12-28): r 0 to 1. France export 280-520 MW, Carmona within 2 kV of 410.3 kV, no Iberian unit
mechanical power above 1.0 pu or below -0.02. Exit 1 (B1 does not start) otherwise, with the unit list.   usage: python v90_check.py --run v90b"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
import trim_calc
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); A = ap.parse_args()
R = os.environ.setdefault("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); W = r"C:\PSCAD_work\claude-main"
run = A.run + "1" if os.path.isdir(os.path.join(R, A.run + "1")) else A.run
t, c = load(os.path.join(R, run), "v2"); r = t - 12; m = (r >= 0) & (r < 1)
if not m.any() or r[-1] < 0.99: sys.exit(f"{run}: record ends at r {r[-1]:.2f}, r 0-1 not covered")
g = np.arange(0.05, 0.95, 0.005); p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3)
pfr = float(c["PFR"][m].mean()); car = float(np.interp(g, p["t"] - 12, p["V"]).mean())
u, _ = trim_calc.units(run, os.path.join(W, A.run[:-1]))
out = []
for k, v in sorted(u.items()):
    if k[0] < 40000:
        x = v[0] / k[0]; bad_u = not -0.02 <= x <= 1.0
        print(f"  unit S {k[0]:.1f} P0 {k[1]:.1f} V0 {k[2]}: {x:+.3f} pu{'  OUTSIDE' if bad_u else ''}")
        if bad_u: out.append(k)
print(f"  France (PFR) {pfr:.1f} MW (band 280 to 520)\n  Carmona {car:.2f} kV (410.3 +/- 2)\n  units outside -0.02 to 1.0 pu: {len(out)}")
bad = bool(out) or not 280 <= pfr <= 520 or abs(car - 410.3) > 2
print("V90 CHECK " + ("FAIL" if bad else "PASS")); sys.exit(1 if bad else 0)
