r"""0.6 Hz swing in the pre-event minute: PSCAD run against the twin replay of the same settings (S31 sec 61).

usage: python iberia_eq\rms\swing_cmp.py <pscad tag>=<twin tag> ... [--band 0.4 0.8]
Per bus (BAD-TS, SCE, CAC, GRA, WAN) and for the AC tie flow: 4th-order Butterworth band-pass in model time (zero
phase), rms over report windows 2-55 s and 58-66 s (before any cascade); ratio twin / PSCAD. A ratio < 1 means the
twin's swing is smaller (more damped or less excited) than PSCAD's."""
import argparse, os, sys
import numpy as np
from scipy.signal import butter, sosfiltfilt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "pscad"))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("pairs", nargs="+"); ap.add_argument("--band", type=float, nargs=2, default=[0.4, 0.8]); a = ap.parse_args()
W = [(2, 55), (58, 66)]
def bp(t, x):
    dt = np.median(np.diff(t)); tu = np.arange(t[0], t[-1], 0.01); xu = np.interp(tu, t, x)
    sos = butter(4, a.band, btype="band", fs=1 / 0.01, output="sos"); return tu, sosfiltfilt(sos, xu)
for pr in a.pairs:
    ps, tw = pr.split("=")
    t, c = load(os.path.join(r"C:\PSCAD_work\v2_runs", ps), "v2"); s = t < 26.0
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tw}.npz"), allow_pickle=True); tt = d["t"]; st = tt < 26.0; bl = [str(b) for b in d["buses"]]
    print(f"{ps} vs twin {tw}: band {a.band[0]}-{a.band[1]} Hz, rms PSCAD / twin (ratio) in report windows {W}")
    for b in ("BAD_TS", "SCE", "CAC", "GRA", "WAN", "tie"):
        if b == "tie": xp = c["PFR"][s]; xt = d["Ptie"][st]
        else:
            q = pmu(t[s], c[f"V_{b}[1]"][s], c[f"V_{b}[2]"][s], c[f"V_{b}[3]"][s], cycles=3); xp = np.interp(t[s], q["t"], q["V"]); xt = d["V"][st, bl.index(b.replace("_", "-"))]
        up, fp = bp(t[s], xp); ut, ft = bp(tt[st], xt); out = []
        for r0, r1 in W:
            m0, m1 = 12 + r0 / 5, 12 + r1 / 5
            a_ = np.sqrt(np.mean(fp[(up >= m0) & (up < m1)] ** 2)); b_ = np.sqrt(np.mean(ft[(ut >= m0) & (ut < m1)] ** 2)); out.append(f"{a_:6.2f} / {b_:6.2f} ({b_ / a_:4.2f})")
        print(f"   {b:7s} " + "   ".join(out))
