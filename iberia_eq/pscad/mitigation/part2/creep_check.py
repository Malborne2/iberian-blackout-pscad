r"""What drives the slow Carmona rise after r 76 in a prevented Part II run (paper session 2026-12-25).
usage: python iberia_eq/pscad/mitigation/part2/creep_check.py <run, e.g. v68limP5Ar_1p12c> [--pre v68gw4b]
Prints Carmona 400 kV (pmu, 1 s means) r 70-100 and its slope before / after r 76.4 (the B2 record of the best chain before r 76),
and the change r 77 -> r 99 of every synchronous unit's Q, the Iberian frequency, the France exchange and the HVDC / load signals that exist."""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE))); from legacy_out import load; from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--pre", default="v68gw4b"); A = ap.parse_args(); R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def rec(run):
    p = os.path.join(R, run, "v2.npz")
    if os.path.exists(p): z = np.load(p); return z["t"], {n: z["data"][i] for i, n in enumerate(z["names"])}
    return load(os.path.join(R, run), "v2")
def car(t, c): p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3); return p["t"] - 12, p["V"]
tb, cb = rec(A.pre); ta, ca = rec(A.run); xb, vb = car(tb, cb); xa, va = car(ta, ca)
m1 = lambda x, v, a, b: float(v[(x >= a) & (x < b)].mean())
print("Carmona [kV], 1 s means:", " ".join(f"r{a}:{m1(xb, vb, a, a + 1) if a < 76 else m1(xa, va, a, a + 1):.1f}" for a in (70, 72, 74, 75, 77, 80, 85, 90, 95, 99)))
sl = lambda x, v, a, b: float(np.polyfit(x[(x >= a) & (x < b)], v[(x >= a) & (x < b)], 1)[0])
print(f"slope r 70-76.4 (pre, {A.pre}): {sl(xb, vb, 70, 76.4):+.3f} kV/s;  r 77-99 ({A.run}): {sl(xa, va, 77, 99):+.3f} kV/s;  r 90-99: {sl(xa, va, 90, 99):+.3f} kV/s")
r = ta - 12; w0, w1 = (r > 76.8) & (r < 77.2), (r > 98.8) & (r < 99.2)
d = {k: float(ca[k][w1].mean() - ca[k][w0].mean()) for k in ca if re.search(r"(SyncUnit\(\d+\):QOUT|PFR|PTIE|^Q_|HVDC|PLOAD|QLOAD)", k)}
F = np.median([ca[k] / (2 * np.pi) for k in ca if re.match(r"SyncUnit\(\d+\):Wspd$", k)], axis=0); print(f"frequency r 77 -> 99: {F[w0].mean():.3f} -> {F[w1].mean():.3f} Hz")
for k, v in sorted(d.items(), key=lambda x: -abs(x[1]))[:14]: print(f"  {k:28s} {ca[k][w0].mean():9.2f} -> {ca[k][w1].mean():9.2f}  ({v:+.2f})")
