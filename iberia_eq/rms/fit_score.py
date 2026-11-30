r"""One score for a twin replay against the report's voltage-related targets (S31 sec 56), lower is better.

usage: python iberia_eq\rms\fit_score.py <twin tag> ...    (reads sweep\cal_<tag>.npz)
Terms (kV-equivalent): rms of the local-voltage errors before / after 76 s (regional_fit.py anchors); South PO 7.4
absorption at 12:33:00 against [FR] Fig 4-2 185 Mvar (error / 20 Mvar per kV); 400 kV maximum peaks against [FR]
p.123 442.5 kV (76.5-77.5 s) and 451.4 kV (77.5-78.5 s); detrended Badajoz swing rms 0-76 s (x2)."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv_ = sys.argv; sys.argv = [sys.argv[0]]
import regional_fit as RF
A = RF.A
for tg in sys.argv_[1:]:
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tg}.npz"), allow_pickle=True); t = d["t"]; r = (t - 12 if t[-1] > 50 else np.where(t < 27.2, (t - 12) * 5, 76 + (t - 27.2))); bl = list(d["buses"])
    e = [(rr, d["V"][np.argmin(abs(r - rr)), bl.index(b)] - ref) for b, rr, ref, lab in A]
    pre = np.sqrt(np.mean([x ** 2 for rr, x in e if rr < 76])); post = np.sqrt(np.mean([x ** 2 for rr, x in e if rr >= 76]))
    ul = [str(u) for u in d["units"]]; ix = [ul.index(u) for u in ("G1 Almaraz II", "G6 SW CCGT", "G7 E CCGT")]; q60 = -d["Q"][np.argmin(abs(r - 60)), ix].sum()
    sp = [bl.index(b) for b in ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")]; vm = d["V"][:, sp].max(1)
    p1 = vm[(r >= 76.5) & (r < 77.5)].max(); p2 = vm[(r >= 77.5) & (r < 78.5)].max()
    v = d["V"][(r > 0) & (r < 76), bl.index("BAD-TS")]; sw = np.std((v - np.convolve(v, np.ones(171) / 171, "same"))[200:-200])
    sc = pre + post + abs(q60 - 185) / 20 + abs(p1 - 442.5) + abs(p2 - 451.4) + 2 * sw
    print(f"{tg:22s} score {sc:6.1f} | local rms {pre:4.1f}/{post:4.1f} kV | south Q {q60:4.0f} | max {p1:5.1f}/{p2:5.1f} | swing {sw:4.2f}")
