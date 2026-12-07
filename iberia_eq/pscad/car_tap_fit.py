r"""Carmona tap reactance from PSCAD's own record (RUNLOG S32 sec 22, agent claude-mac; owner: CAR is the main comparison).

usage: python iberia_eq/pscad/car_tap_fit.py <run> [--prefix b2run,b1run] [--x0 16.84] [--runs-root ...] [--t0 12]
The v23 CAR bus (patch_carmona.py: WAN -(pi line R = 0.1 X, X, C)- CAR, 30 % of the WAN loads moved) sits 3-5 kV under
Fig 1-8 over r 40-76 and 10-25 kV under Fig 3-7b after r 76, while the twin fit (lsq_car.py) has X ~ 10 ohm (PSCAD 16.84,
set from CAR(r 0) only). First order: the WAN - CAR drop D = (R P + X Q) / V scales with the line impedance, so
CAR(X) = WAN - D x X / x0 (the load's own voltage dependence and the line charging are second order). Fits X to Fig 1-8
(r 0-78.8) and prints the errors vs Fig 1-8 and Fig 3-7b (r 76-83.7) for a grid of X.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from legacy_out import load
from pmu import pmu
import carmona_ref as CRF
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--prefix", default=""); ap.add_argument("--x0", type=float, default=16.84)
ap.add_argument("--runs-root", default=r"C:\PSCAD_work\claude-mac\v2_runs"); ap.add_argument("--t0", type=float, default=12.0); a = ap.parse_args()
T, W, C = [], [], []
for rn in [a.run] + [p for p in a.prefix.split(",") if p]:              # latest first; earlier records fill before
    t, c = load(os.path.join(a.runs_root, rn), "v2")
    w = pmu(t, *[c[f"V_WAN[{i}]"] for i in (1, 2, 3)], cycles=3); k = pmu(t, *[c[f"V_CAR[{i}]"] for i in (1, 2, 3)], cycles=3)
    r = w["t"] - a.t0; m = r < (T[-1][0] if T else 1e9)
    T.append(r[m]); W.append(w["V"][m]); C.append(np.interp(w["t"][m], k["t"], k["V"]))
r = np.concatenate(T[::-1]); wan = np.concatenate(W[::-1]); car = np.concatenate(C[::-1]); o = np.argsort(r); r, wan, car = r[o], wan[o], car[o]
t18, v18 = CRF.fig18(); t37, v37 = CRF.fig37b()
def err(x):
    cx = wan - (wan - car) * x / a.x0
    e18 = np.interp(t18, r, cx) - v18; m37 = (t37 >= 76) & (t37 <= min(83.7, r[-1])); e37 = np.interp(t37[m37], r, cx) - v37[m37]
    w = lambda lo, hi: e18[(t18 >= lo) & (t18 < hi)]
    return e18, e37, [(lo, hi, w(lo, hi).mean(), np.sqrt((w(lo, hi) ** 2).mean())) for lo, hi in ((0, 30), (30, 57), (57, 76), (76, 78.8))]
print(f"{a.run}: r {r[0]:.1f}-{r[-1]:.1f}; WAN - CAR drop at r 0 / 40 / 70 / 78: " + " / ".join(f"{np.interp(x, r, wan - car):.2f}" for x in (0.5, 40, 70, 78)) + " kV")
print("   X     Fig 1-8 mean / RMS: r 0-30   30-57   57-76   76-78.8 | all r 0-78.8 | Fig 3-7b r 76-83.7 mean / RMS")
best = None
for x in np.arange(4.0, 18.01, 1.0).tolist() + [a.x0]:
    e18, e37, ws = err(x); rms = np.sqrt((e18 ** 2).mean())
    print(f"{x:6.2f}  " + "  ".join(f"{m_:+5.2f}/{s_:4.2f}" for _, _, m_, s_ in ws) + f" | {e18.mean():+5.2f}/{rms:4.2f} | {e37.mean():+6.2f}/{np.sqrt((e37 ** 2).mean()):5.2f}")
    if best is None or rms < best[1]: best = (x, rms)
xs = np.arange(max(1.0, best[0] - 1), best[0] + 1.001, 0.1); rr = [np.sqrt((err(x)[0] ** 2).mean()) for x in xs]
print(f"best X for Fig 1-8: {xs[int(np.argmin(rr))]:.1f} ohm (RMS {min(rr):.2f} kV; x0 {a.x0})")
