r"""Offline dip-depth screens vs the La Cereal PMU (RUNLOG S34c sec 56, agent claude-main).

usage: python iberia_eq/pscad/fig_depth_screens.py --dumps "dumps/s34s1_ce:label" ... --out figs_s34/x.png
Left: Madrid hub voltage of each fullnet_swing dump vs [FR] Fig 4-90 (PMU, Expert Panel simulation). Right: Iberian frequency vs
Fig 1-10.
"""
import argparse, csv, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("--dumps", nargs="+", required=True); ap.add_argument("--out", required=True); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(D, "targets_fig4-90.csv"), encoding="utf-8")))
tr = np.array([float(q["t_sim_s"]) for q in rows]); pm = np.array([float(q["V_pmu_pu"]) for q in rows]) * 400; sm = np.array([float(q["V_sim_pu"]) for q in rows]) * 400
fi = np.array([(float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in csv.DictReader(open(os.path.join(D, "targets_fig1-10.csv"), encoding="utf-8")) if q.get("f_iberia_Hz")]).T
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
ax[0].plot(tr, pm, "k", lw=2.4, label="report: La Cereal PMU"); ax[0].plot(tr, sm, color="grey", ls="--", lw=1.2, label="report: Expert Panel simulation")
ax[1].plot(*fi, "k", lw=2.4, label="report Fig 1-10")
for spec in A.dumps:
    f, lab = spec.split(":", 1); d = np.load(f + ".npz"); ln, = ax[0].plot(d["t"], d["mod_MAD"], lw=1.3, label=lab); ax[1].plot(d["t"], d["mod_fIb"], lw=1.3, color=ln.get_color(), label=lab)
ax[0].set_xlim(78, 82.5); ax[0].set_ylim(340, 470); ax[0].set_ylabel("kV (Madrid / La Cereal)"); ax[0].set_title("Slip dip depth: no screened lever closes the gap")
ax[1].set_xlim(78, 82.5); ax[1].set_ylim(47.8, 50.0); ax[1].set_ylabel("Hz"); ax[1].set_title("Iberian frequency")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=7, loc="lower left"); a.set_xlabel("r = s after 12:32:00")
plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
