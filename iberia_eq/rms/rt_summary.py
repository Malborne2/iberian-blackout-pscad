r"""Loss, 400 kV maximum and import of twin cascade replays against Fig 3-7a and [FR] p.123 (S31 sec 51).
usage: python iberia_eq\rms\rt_summary.py <twin tag> ...     (reads sweep\cal_<tag>.npz)"""
import csv, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
F = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7a.csv")))); tr = np.array([float(x["t_sim_s"]) for x in F])
cr = np.array([float(x["cum_imbalance_MW"]) for x in F]); vr = np.array([float(x["Vmax_400kV"]) for x in F])
print("report       loss since 76 at 77/78/79/79.62: " + " / ".join(f"{np.interp(x, tr, cr) - np.interp(76, tr, cr):.0f}" for x in (77, 78, 79, 79.62))
      + "; Vmax Fig 3-7a " + " / ".join(f"{np.interp(x, tr, vr):.1f}" for x in (77, 78, 79, 79.62)) + "; [FR] p.123 442.5 (77), 451.4 (78); import 4609")
for tg in sys.argv[1:]:
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tg}.npz"), allow_pickle=True); t = d["t"]; r = (t - 12 if t[-1] > 50 else np.where(t < 27.2, (t - 12) * 5, 76 + (t - 27.2)))
    sp = [list(d["buses"]).index(b) for b in ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")]
    k76 = np.argmin(abs(r - 76)); L = d["Pres"][k76].sum() - d["Pres"].sum(1); vm = d["V"][:, sp].max(1); s = (r > 70) & (r < 81.4)
    K = [np.argmin(abs(r - x)) for x in (77, 78, 79, 79.62)]
    w = lambda x0, x1: vm[(r >= x0) & (r < x1)].max()
    K2 = [np.argmin(abs(r - x)) for x in (80.5, 81.5, 82.5)]
    print(f"{tg:12s} loss since 76 at 80.5 / 81.5 / 82.5: " + " / ".join(f"{L[k]:.0f}" for k in K2) + "   (report Fig 3-7b ~6,110 / 7,985 / 8,148 incl. 4a group)")
    print(f"{tg:12s} loss since 76 at 77/78/79/79.62: " + " / ".join(f"{L[k]:.0f}" for k in K) + "; Vmax " + " / ".join(f"{vm[k]:.1f}" for k in K)
          + f"; peak in 76.5-77.5 {w(76.5, 77.5):.1f}, 77.5-78.5 {w(77.5, 78.5):.1f}, 78.5-79.6 {w(78.5, 79.6):.1f}; import peak {-d['Ptie'][s].min():.0f}")
