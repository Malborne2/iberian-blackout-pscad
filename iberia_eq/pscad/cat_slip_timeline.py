r"""Catalonia during the first Iberia - CE slip (S31 sec 113): Catalan nuclear units and the border angles, r 79-81.3.

usage: python iberia_eq\pscad\cat_slip_timeline.py <run> [--from 79.0] [--to 81.3] [--dt 0.1] [--t0 12]
Part 1: G2 (P0 1045) / G3 (P0 1692) P, Q (20-sample mean, pu on Sbase) and speed [Hz], identified by pre-event POUT
(0.855 / 0.789 pu at r 76-76.5); PMU 400 kV V of CAT_S, CAT, FR, MAD.
Part 2: AMC (phasediff V_MAD - V_CEW, deg, the OOS input), PMU phase of FR, CAT, CAT_S, ARA, N relative to MAD [deg],
France tie PFR / QFR (P > 0 = export) [MW / Mvar].
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--from", dest="a", type=float, default=79.0)
ap.add_argument("--to", type=float, default=81.3); ap.add_argument("--dt", type=float, default=0.1); ap.add_argument("--t0", type=float, default=12.0)
A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - A.t0
def m20(x, n=20): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
pre = (r > 76) & (r < 76.5); G = {}
for u in sorted({k.split(":")[0] for k in c if k.endswith(":Wspd") and k.startswith("SyncUnit")}):
    p = c[u + ":POUT"][pre].mean()
    if abs(p - 0.855) < 0.01: G["G2"] = u
    if abs(p - 0.789) < 0.01: G["G3"] = u
q = {b: pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3) for b in ("CAT_S", "CAT", "FR", "MAD", "ARA", "N")}
def V(b, x): return np.interp(x, q[b]["t"] - A.t0, q[b]["V"])
def ang(b, x): return np.interp(x, q[b]["t"] - A.t0, np.unwrap(q[b]["ang"]))
xs = np.arange(A.a, A.to + 1e-9, A.dt)
print(f"{A.run} ({G})\n  r    | G2 P    Q     f    | G3 P    Q     f    | V kV CAT_S  CAT   FR  MAD")
for x in xs:
    i = np.searchsorted(r, x); row = f"{x:6.2f} |"
    for g in ("G2", "G3"):
        u = G[g]; row += f" {m20(c[u + ':POUT'])[i]:5.2f} {m20(c[u + ':QOUT'])[i]:5.2f} {c[u + ':Wspd'][i] / 2 / np.pi:5.2f} |"
    print(row + " " + " ".join(f"{V(b, x):5.0f}" for b in ("CAT_S", "CAT", "FR", "MAD")))
pf, qf = m20(c["PFR"]), m20(c["QFR"])
print("  r    | AMC    | phase rel. MAD deg: FR  CAT CAT_S ARA  N | PFR MW  QFR Mvar")
for x in xs:
    i = np.searchsorted(r, x)
    print(f"{x:6.2f} | {c['AMC'][i]:6.1f} | " + " ".join(f"{np.degrees(ang(b, x) - ang('MAD', x)):5.0f}" for b in ("FR", "CAT", "CAT_S", "ARA", "N"))
          + f" | {pf[i]:6.0f} {qf[i]:6.0f}")
