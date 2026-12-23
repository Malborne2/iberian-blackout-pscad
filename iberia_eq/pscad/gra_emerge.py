"""S36 sec 5: offline Granada emergence check (AGENTS.md sec 7 rule 4). Takes the Granada plant VDF from B1 + B2 records
(the plant whose VDF tracks GRA_TS), adds a constant lift dV = gain x dQ (kV per 100 Mvar of GRA shunt trim), applies the
relay (MeasSide 0: VMF = realpole(Trel) of VDF, trip when VMF > Vt1 for Tt1) and prints the first trip time per trim.
usage: python iberia_eq\\pscad\\gra_emerge.py <B1 run> <B2 run> --vt1 1.0448[,..] --tt1 0.02[,..] --trel 0.15[,..] --gain 3.8 --dq 100,150,... [--ramp 69]
"""
import os, sys, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("b1"); ap.add_argument("b2"); ap.add_argument("--vt1", default="1.0448")
ap.add_argument("--tt1", default="0.02"); ap.add_argument("--trel", default="0.15"); ap.add_argument("--gain", type=float, default=3.8)
ap.add_argument("--dq", default="100,150,175,200,250"); ap.add_argument("--from-r", type=float, default=2.0); ap.add_argument("--ramp", type=float, default=0.0, help="extra Mvar ramped linearly r 0 -> 57.22 (report TS Q -165 -> -96 = 69)"); a = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); T, V = [], []
for run in (a.b1, a.b2):
    t, c = load(os.path.join(R, run), "v2"); t = np.asarray(t)
    ph = [np.asarray(c[f"V_GRA_TS[{j}]"]) for j in (1, 2, 3)]; m = min(len(t), *map(len, ph)); q = pmu(t[:m], *(x[:m] for x in ph), cycles=3)
    ref = np.interp(t[:m], q["t"], q["V"] / 400); best, g = 9, None
    for k in c:
        if k.endswith(":VDF"):
            v = np.asarray(c[k])[:m]; e = np.nanmean(np.abs(v - ref)[m // 4:])
            if e < best: best, g = e, k
    print(f"{run}: Granada = {g} (mean |VDF - GRA_TS| {best:.4f} pu)"); v = np.asarray(c[g])[:m]
    keep = (t[:m] - 12 > (T[-1][-1] if T else -99)); T.append(t[:m][keep] - 12); V.append(v[keep])
t = np.concatenate(T); v = np.concatenate(V); dt = np.diff(t, prepend=t[0]); dt[dt <= 0] = 0
import itertools
for dq, vt1, tt1, trel in itertools.product(*[[float(x) for x in z.split(",")] for z in (a.dq, a.vt1, a.tt1, a.trel)]):
    x = v + a.gain * (dq + a.ramp * np.clip(t / 57.22, 0, 1)) / 100 / 400; y = np.empty_like(x); y[0] = x[0]
    for i in range(1, len(x)): y[i] = y[i - 1] + dt[i] / trel * (x[i] - y[i - 1])
    over = (y > vt1) & (t > a.from_r); run_ = 0.0; tr = None
    for i in range(len(t)):
        run_ = run_ + dt[i] if over[i] else 0.0
        if run_ >= tt1: tr = t[i]; break
    ok = t > a.from_r
    print(f"dQ {dq:+5.0f} Vt1 {vt1:.4f} Tt1 {tt1:.2f} Trel {trel:.2f}: VMF max before r 57.2 {y[ok & (t < 57.2)].max():.4f} (at r {t[ok & (t < 57.2)][np.argmax(y[ok & (t < 57.2)])]:.2f}), first trip r {tr if tr is None else round(tr, 3)}")
