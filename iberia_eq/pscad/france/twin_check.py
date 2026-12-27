r"""Step 1 (paper 2026-12-27): does the twin with the France tie left free (no tieadj) give back the PSCAD record?
usage (from iberia_eq/pscad): bash france/run_step1.sh   (writes dumps/fs1_*), then python france/twin_check.py
Pass: AC import peak within 0.2 GW and 0.1 s, zero crossing within 0.1 s, lowest Carmona and Madrid voltage (first slip) within 8 kV.
The twin has no Carmona bus (its load sits on WAN): WAN stands for Carmona. Record tie = PFR (positive = export from Spain).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
def marks(t, p):                      # p > 0 = export from Spain
    w = (t > 78.0) & (t < 81.9); g, y = t[w], p[w]; i = int(np.argmin(y)); z = np.flatnonzero((y[i:-1] < 0) & (y[i + 1:] >= 0))
    zc = g[i + z[0]] if len(z) else float("nan"); return -y[i], g[i], zc
for run, v in (("v71kgCc", "freev71"), ("v38gk3ec", "freev38")):
    d = np.load(os.path.join("dumps", f"fs1_{run}_{v}.npz")); t = d["t"]
    out = {}
    for nm, p, mad, wan in (("record", d["mod_recPfr"], d["rec_MAD"], d["rec_WAN"]), ("twin, tie free", d["mod_tieAC"], d["mod_MAD"], d["mod_WAN"])):
        pk, tp, zc = marks(t, p); z0 = zc if np.isfinite(zc) else 80.3
        rz = marks(t, d["mod_recPfr"])[2]; w = (t > rz - .1) & (t < rz + .5)
        out[nm] = (pk, tp, zc, mad[w].min(), wan[w].min())
    print(f"{run}\n  {'':18s} {'peak MW':>8s} {'@ r':>6s} {'zero r':>6s} {'MAD kV':>6s} {'WAN kV':>6s}")
    for nm, x in out.items(): print(f"  {nm:18s} {x[0]:8.0f} {x[1]:6.2f} {x[2]:6.2f} {x[3]:6.0f} {x[4]:6.0f}")
    a, b = out["twin, tie free"], out["record"]
    miss = [s for s, ok in (("peak", abs(a[0] - b[0]) <= 200), ("peak time", abs(a[1] - b[1]) <= .1), ("zero", abs(a[2] - b[2]) <= .1),
                            ("MAD", abs(a[3] - b[3]) <= 8), ("WAN", abs(a[4] - b[4]) <= 8)) if not ok]
    print("  STEP 1 " + ("PASS" if not miss else "FAIL: " + ", ".join(miss)))
