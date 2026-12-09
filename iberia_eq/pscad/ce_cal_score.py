r"""Score CE-equivalent candidates of a fullnet_swing grid against Bassecourt (RUNLOG S34 sec 6, agent claude-main).

usage: python iberia_eq\pscad\ce_cal_score.py dumps/<tag> [--to 80.2]
Variant names encode the candidate: w<H_W>e<H_E>x<X_EW> (H on 50 GVA). For each dump: CE centre of inertia
(KE-weighted CEW / CEE speed) change since the window start vs the Bassecourt change (Fig 1-10 f_CE), RMS and value at r 79.6 /
80.0; the border machine CEW change at r 80.0 (sets the slip rate) and the AC import at r 79.6 (model vs record). base = the
current CE (H 5.84 / 4.2, X_EW 65, replayed governor).
"""
import argparse, csv, glob, os, re
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--to", type=float, default=80.2); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "targets_fig1-10.csv"), encoding="utf-8")))
pts = sorted((float(r_["t_sim_s"]), float(r_["f_CE_Hz"])) for r_ in rows if r_["f_CE_Hz"] and r_["t_sim_s"])
bx, by = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
print(f"{'candidate':12s} | COI mHz @79.6 / @80.0 | Bassecourt @79.6 / @80.0 | rms mHz | CEW mHz @80.0 | AC import @79.6 model / rec")
out = []
for f in sorted(glob.glob(A.tag + "_*.npz")):
    d = np.load(f); t = d["t"]; nm = os.path.basename(f)[len(os.path.basename(A.tag)) + 1:-4]
    m_ = re.match(r"w([\d.]+)e([\d.]+)x([\d.]+)", nm); hw, he = (float(m_.group(1)), float(m_.group(2))) if m_ else (5.84, 4.2)
    coi = (hw * d["mod_uw_CEW"] + he * d["mod_uw_CEE"]) / (hw + he); coi = coi - coi[0]
    bas = np.interp(t, bx, by) - np.interp(t[0], bx, by); m = t <= A.to
    rms = 1000 * np.sqrt(np.mean((coi[m] - bas[m]) ** 2)); g = lambda a, x: float(np.interp(x, t, a))
    cew = d["mod_uw_CEW"] - d["mod_uw_CEW"][0]
    out.append((rms, nm))
    print(f"{nm:12s} | {1000 * g(coi, 79.6):+6.0f} / {1000 * g(coi, 80.0):+6.0f}   | {1000 * g(bas, 79.6):+6.0f} / {1000 * g(bas, 80.0):+6.0f}       | {rms:6.1f}  | "
          f"{1000 * g(cew, 80.0):+6.0f}        | {g(d['mod_tieAC'], 79.6):6.0f} / {g(d['mod_recPfr'], 79.6):6.0f}")
print("best:", sorted(out)[:3])
