r"""Capacitor-bank OV trip settings that leave the RES cascade start alone (RUNLOG S34 sec 180).

Why: v46 (ctrip 1.13 pu / 0.2 s) tripped SCE at r 78.2, before the zone aggregates' stage 3 (r 78.3), and the cascade never
started. Up to its first capacitor trip a captrip run follows the same-network run without captrip exactly (v46kk3fc = v42ukk3fc
until r 78.2), so the first trip time of any setting can be read from that record, as patch_captrip computes it: per DSO-shunt
bus, integral of the time with VF = V/400 kV (20 ms lag) > CT_V, never reset; trip when it reaches CT_T.
Criterion: first trip after the cascade start (the record's first aggregate RES trip + margin), and the buses tripped by r 81.5 /
82.5 (the overshoot window).
usage: python iberia_eq\pscad\captrip_design.py <record> <build> [--margin 1.5]
"""
import argparse, os
import numpy as np
from legacy_out import load
from pmu import pmu
from res_loss import agg_tripped_mw
ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("build"); ap.add_argument("--margin", type=float, default=1.5); A = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
BUSES = ["ARA", "BAD", "CAC", "CAT", "CYL", "GRA", "MAD", "N", "PT_N", "PT_S", "SCE", "VAL"]   # DSQa_<bus> in the v46 build
t, c = load(os.path.join(R, A.rec), "v2"); r = t - 12
r_, mw, _ = agg_tripped_mw(A.rec, A.build, t, c); r_c = float(r_[np.argmax(mw > 1)])
print(f"# {A.rec}: first aggregate RES trip r {r_c:.2f}; a setting is safe if no bank trips before r {r_c + A.margin:.2f}")
V = {}
for b in BUSES:
    p = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=1); tt = p["t"] - 12; v = p["V"] / 400
    vf = np.copy(v); a = np.diff(tt, prepend=tt[0]) / 0.02
    for i in range(1, len(v)): vf[i] = vf[i - 1] + (v[i] - vf[i - 1]) * min(1.0, a[i])
    V[b] = (tt, vf)
print(f"{'CT_V':>5s} {'CT_T':>5s} {'first':>7s} {'bus':>5s}  safe  tripped by 81.5 / 82.5")
for cv in (1.15, 1.16, 1.17, 1.18, 1.19, 1.20, 1.22):
    for ct in (0.2, 0.5, 1.0):
        tr = {}
        for b, (tt, vf) in V.items():
            m = tt >= 76.0; cs = np.cumsum((vf > cv) * np.diff(tt, prepend=tt[0]) * m)
            if cs[-1] >= ct: tr[b] = float(tt[np.argmax(cs >= ct)])
        f = min(tr.items(), key=lambda x: x[1]) if tr else ("-", np.nan)
        n1 = sorted(b for b, x in tr.items() if x <= 81.5); n2 = sorted(b for b, x in tr.items() if x <= 82.5)
        print(f"{cv:5.2f} {ct:5.1f} {f[1]:7.2f} {f[0]:>5s}  {'yes' if not tr or f[1] > r_c + A.margin else 'NO ':3s}  {len(n1)} {','.join(n1)} / {len(n2)} {','.join(n2)}")
