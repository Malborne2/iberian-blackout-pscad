r"""Border angle MAD - CEW (PSCAD AMC, the OOS / DRS input) offline vs the record (RUNLOG S32 sec 30, agent claude-mac).

usage: python iberia_eq/pscad/border_slip.py <dump dir> <run> [variant ...]
Reads <dump>/<run>_<variant>.npz from offline_car.py / fullnet_swing.py (FULLNET_DUMP), which now carry mod_amc (model MAD - CEW
bus angle), mod_recAmc (recorded AMC) and mod_recPfr. Prints, per variant: the angle at r 78.5 / 79 / 79.5 / 80 model vs record,
the first time |angle| > 120 deg (OOS) and the first wrap through 180 deg (pole slip 1), model vs record; report slip 1 ~ 80.3-80.5
(exchange zero 80.26, export peak 80.52, [CA] p.105).
"""
import os, sys, numpy as np
d, run, *vs = sys.argv[1:]; vs = vs or ["b0"]
def ev(t, a):
    o = np.flatnonzero(np.abs(a) > 120); w = np.flatnonzero((np.abs(a) > 170) & (t > 78))     # |angle| > 170: the recorded AMC is a 20-sample mean, so its
    return (t[o[0]] if len(o) else np.nan), (t[w[0]] if len(w) else np.nan)   # wrap is smeared (no clean 180 jump)
print(f"border_slip.py {run}: angle MAD - CEW [deg] model / record; OOS = |angle| > 120, slip = |angle| > 170")
for v in vs:
    p = os.path.join(d, f"{run}_{v}.npz")
    if not os.path.exists(p): print(f"{v:10s} no dump"); continue
    z = np.load(p); t = z["t"]
    if "mod_amc" not in z.files: print(f"{v:10s} dump has no mod_amc (older fullnet_swing)"); continue
    m, r = z["mod_amc"], z["mod_recAmc"]; om, sm = ev(t, m); orr, sr = ev(t, r)
    cells = " ".join(f"r{x:g} {np.interp(x, t, m):5.0f}/{np.interp(x, t, r):5.0f}" for x in (78.5, 79.0, 79.5, 80.0) if t[0] <= x <= t[-1])
    print(f"{v:10s} {cells} | OOS {om:6.2f}/{orr:6.2f}  slip {sm:6.2f}/{sr:6.2f}")
