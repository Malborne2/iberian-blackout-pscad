r"""Slip-swing shape score of twin variants by the delta method (S36 sec 27): predicted PSCAD = record + (variant - base).

usage: python iberia_eq\pscad\shape_score.py <run> <base dump.npz> <variant dump.npz> [...]
Per variant: Carmona (twin SE bus delta on V_CAR) p-p and rms vs Fig 3-7b over r 79.5-81.7; Madrid (twin MAD delta on V_MAD) first /
second minimum vs the La Cereal PMU (report 420 @ 80.43, ~430 @ ~81.3, RUNLOG dip_min); CAT minimum (report ~356); AC import peak
(PFR + tie delta) r 78-80.3 (report 4,609 @ 79.62); slip zero crossing (report 80.26).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from legacy_out import load
import carmona_ref as CRF
run, base, vs = sys.argv[1], sys.argv[2], sys.argv[3:]
TC, VC = (np.asarray(x) for x in CRF.fig37b()); k = np.isfinite(VC); TC, VC = TC[k], VC[k]
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), run), "v2"); r = t - 12; dt = t[1] - t[0]
def sm(x, w=0.05): n = max(1, int(w / dt)); return np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
V = {b: sm(np.sqrt(sum(c[f"V_{b}[{i}]"] ** 2 for i in (1, 2, 3)))) for b in ("CAR", "MAD", "CAT")}; pf = sm(c["PFR"], 0.02)
B = np.load(base); m0 = (r >= B["t"][0]) & (r <= B["t"][-1]); r = r[m0]; V = {b: v[m0] for b, v in V.items()}; pf = pf[m0]
def dl(d, key): return np.interp(r, d["t"], d[key]) - np.interp(r, B["t"], B[key])
print(f"{'variant':10s} CAR p-p / rms r79.5-81.7 (rep p-p {np.ptp(np.interp(r[(r>79.5)&(r<81.7)], TC, VC)):.0f}) | MAD min1 / min2 (420@80.43 / ~430) | CAT min (~356) | import peak (4609@79.62) | zero (80.26)")
for v in [None] + vs:
    d = np.load(v) if v else None; nm = os.path.basename(v).replace(".npz", "")[-10:] if v else "PSCAD"
    car = V["CAR"] + (dl(d, "mod_SE") if d is not None else 0); mad = V["MAD"] + (dl(d, "mod_MAD") if d is not None else 0)
    cat = V["CAT"] + (dl(d, "mod_CAT") if d is not None and "mod_CAT" in d else 0); p = pf + (dl(d, "mod_tieAC") if d is not None else 0)
    w = (r > 79.5) & (r < 81.7); e = car[w] - np.interp(r[w], TC, VC)
    w1 = (r > 80.0) & (r < 80.9); w2 = (r > 80.9) & (r < 81.6); wi = (r > 78) & (r < 80.3); i = np.argmin(np.where(wi, p, np.inf))
    zc = r[i:][np.argmax(p[i:] > 0)] if (p[i:] > 0).any() else np.nan; wc = (r > 79.5) & (r < 81.6)
    print(f"{nm:10s} {np.ptp(car[w]):5.1f} / {np.sqrt(np.mean(e ** 2)):4.1f} kV | {mad[w1].min():5.0f}@{r[w1][np.argmin(mad[w1])]:.2f} / {mad[w2].min():5.0f} | {cat[wc].min():5.0f} | {-p[i]:6.0f}@{r[i]:.2f} | {zc:.2f}")
