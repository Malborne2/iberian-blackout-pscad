r"""Tie power vs rotor angle Iberia - CE (S36 sec 26): is the import peak a transfer limit?

usage: python iberia_eq\pscad\tie_pdelta.py <run> [<run> ...] [--from 77] [--to 80.4] [--step 0.1]
delta = circular mean of the Iberian SyncUnit THETA minus CE-west THETA (unit with |POUT| < 0.05 pu and the lower index),
unwrapped, degrees. PFR 20 ms mean (import negative). A peak of |PFR| near delta 90 deg means the import is limited by
Pmax = |PFR| / sin(delta); a peak well below 90 deg means it is limited by the deficit, not the tie.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--from", dest="a", type=float, default=77.0)
ap.add_argument("--to", type=float, default=80.4); ap.add_argument("--step", type=float, default=0.1); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
for run in A.runs:
    p = os.path.join(RUNS, run); t, c = load(p if os.path.isdir(p) else run, "v2"); r = t - 12; dt = t[1] - t[0]
    n = max(1, int(0.02 / dt)); pf = np.convolve(np.pad(c["PFR"], (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
    th = sorted((k for k in c if k.startswith("SyncUnit(") and k.endswith(":THETA")), key=lambda k: int(k[9:k.index(")")]))
    ce = [k for k in th if abs(np.median(c[k.replace("THETA", "POUT")])) < 0.05]; ib = [k for k in th if k not in ce]
    zi = np.exp(1j * np.array([c[k] for k in ib])).mean(axis=0); d = np.unwrap(np.angle(zi) - c[ce[0]]); d = np.degrees(d)
    m = (r > 78) & (r < 80.3); ip = np.argmin(np.where(m, pf, np.inf))
    print(f"{run}: CE ref {ce[0]}; import peak {pf[ip]:.0f} MW at r {r[ip]:.2f}, delta {d[ip]:.1f} deg (vs r 76: {d[ip] - d[np.argmin(abs(r - 76))]:+.1f})")
    print("   r     PFR MW   delta deg   |P|/sin(delta) MW")
    for x in np.arange(A.a, A.to + 1e-9, A.step):
        i = np.argmin(abs(r - x)); s = np.sin(np.radians(d[i]))
        print(f"  {x:5.2f} {pf[i]:8.0f} {d[i]:9.1f} {abs(pf[i]) / s if abs(s) > 0.05 else float('nan'):10.0f}")
