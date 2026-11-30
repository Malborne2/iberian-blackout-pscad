r"""Reactive power absorbed by the South-Spain PO 7.4 units (G1 Almaraz II, G6 SW CCGT, G7 E CCGT) in twin replays,
against [FR] Fig 4-2/4-3 (p.216): 74 Mvar at 12:32:00, 185 Mvar at 12:33:00 (S31 sec 53).
usage: python iberia_eq\rms\south_q.py <twin tag> ...      (reads sweep\cal_<tag>.npz)"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for tg in sys.argv[1:]:
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tg}.npz"), allow_pickle=True); t = d["t"]; r = (t - 12 if t[-1] > 50 else np.where(t < 27.2, (t - 12) * 5, 76 + (t - 27.2)))
    ul = [str(u) for u in d["units"]]; ix = [ul.index(u) for u in ("G1 Almaraz II", "G6 SW CCGT", "G7 E CCGT")]
    q = lambda rr: -d["Q"][np.argmin(abs(r - rr)), ix].sum()
    print(f"{tg:18s} South PO 7.4 absorbed: 12:32:00 {q(0):5.0f}  12:32:30 {q(30):5.0f}  12:33:00 {q(60):5.0f} Mvar   (report 74 / - / 185)")
