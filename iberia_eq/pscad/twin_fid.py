r"""Fidelity of the swing model (fullnet_swing dump) against the PSCAD record it replays (RUNLOG S36 sec 16; paper Fig. 2 / IV-B).

usage: python iberia_eq\pscad\twin_fid.py <dump.npz> [<dump.npz> ...]   (dumps from FULLNET_DUMP=<prefix>, one file per variant)
Per dump: model minus PSCAD, rms (mean) over r 76.1-79.5 and r 79.5-83.0 for the 400 kV voltages MAD, SE (Carmona area), GRA, CAT,
the Iberian frequency (machine mean) and the AC France exchange; then 'valid to r': the first time after which the error stays above
its limit for 0.2 s (V 10 kV, f 0.10 Hz, tie 500 MW; none of them on any channel = valid over the window).
"""
import sys
import numpy as np
LIM = {"V": 10.0, "f": 0.10, "tie": 500.0}
import os
W = tuple(tuple(map(float, w.split("-"))) for w in os.environ.get("FID_WIN", "76.1-79.5,79.5-83.0").split(","))   # S36 sec 18: env FID_WIN (e.g. 55.5-57.2,57.2-66 for B2)
def chans(d):
    t = d["t"]; out = []
    for b in ("MAD", "SE", "GRA", "CAT"): out.append((b, "V", t, d["mod_" + b], np.interp(t, t, d["rec_" + b])))
    out.append(("f_Ib", "f", t, d["mod_fIb"], d["mod_recFIb"])); out.append(("tie_FR", "tie", t, d["mod_tieAC"], d["mod_recPfr"]))
    return out
def valid_to(t, e, lim):
    bad = np.abs(e) > lim; dt = np.median(np.diff(t)); n = max(1, int(round(0.2 / dt)))
    run = np.convolve(bad.astype(float), np.ones(n), "valid") >= n
    j = np.flatnonzero(run); return float(t[j[0]]) if len(j) else None
for p in sys.argv[1:]:
    d = np.load(p); print(f"== {p}")
    vt = []
    for nm, kind, t, m, r in chans(d):
        e = m - r; s = []
        for a, b in W:
            k = (t >= a) & (t <= b); s.append(f"r {a:g}-{b:g} {np.sqrt(np.mean(e[k] ** 2)):7.3f} ({np.mean(e[k]):+7.3f})")
        v = valid_to(t, e, LIM[kind]); vt.append(v if v is not None else np.inf)
        print(f"  {nm:7s} " + "  ".join(s) + f"  valid to r {v if v is not None else 'end'}")
    print(f"  twin valid (all channels within limits) to r {min(vt):.2f}" if np.isfinite(min(vt)) else "  twin valid over the whole window")
