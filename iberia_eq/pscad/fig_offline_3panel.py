r"""Offline variants vs their PSCAD record and the report, three panels (RUNLOG S34c sec 75, agent claude-main).

usage: python iberia_eq/pscad/fig_offline_3panel.py dumps/<prefix>_<variant>:<label> ... --out figs_s34/x.png [--hvdc 1000]
Panels: (1) Madrid hub voltage vs the La Cereal PMU and the Expert Panel simulation ([FR] Fig 4-90); (2) Iberian frequency vs
[FR] Fig 1-10; (3) France AC tie (import < 0) vs [FR] Fig 4-91 minus the 1,000 MW HVDC. The first dump also supplies the PSCAD
record itself (rec_MAD, mod_recFIb, mod_recPfr), drawn dashed as "PSCAD record".
"""
import argparse, csv, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("dumps", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--hvdc", type=float, default=1000.0)
ap.add_argument("--rec-label", default="PSCAD record"); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(D, "targets_fig4-90.csv"), encoding="utf-8")))
tr = np.array([float(q["t_sim_s"]) for q in rows])
fi = np.array([(float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in csv.DictReader(open(os.path.join(D, "targets_fig1-10.csv"), encoding="utf-8")) if q.get("f_iberia_Hz")]).T
pt = np.array([(float(q["t_sim_s"]), float(q["P_pmu_MW"]) - A.hvdc) for q in csv.DictReader(open(os.path.join(D, "targets_fig4-91.csv"), encoding="utf-8")) if q.get("P_pmu_MW")]).T
fig, ax = plt.subplots(3, 1, figsize=(11, 11), sharex=True)
ax[0].plot(tr, np.array([float(q["V_pmu_pu"]) for q in rows]) * 400, "k", lw=2.6, label="report: La Cereal PMU (Fig 4-90)")
ax[0].plot(tr, np.array([float(q["V_sim_pu"]) for q in rows]) * 400, color="grey", ls="--", lw=1.1, label="Expert Panel simulation (Fig 4-90)")
ax[1].plot(*fi, "k", lw=2.6, label="report Fig 1-10"); ax[2].plot(*pt, "k", lw=2.6, label="report Fig 4-91 (AC = PMU - HVDC)")
d0 = np.load(A.dumps[0].split(":")[0] + ".npz"); t0 = d0["t"]
tie_sign = -1.0 if np.nanmean(d0["mod_tieAC"][t0 < 79.6]) > 0 else 1.0
if "rec_MAD" in d0.files: ax[0].plot(t0, d0["rec_MAD"], color="tab:gray", lw=1.6, ls=":", label=A.rec_label)
ax[1].plot(t0, d0["mod_recFIb"], color="tab:gray", lw=1.6, ls=":", label=A.rec_label)
ax[2].plot(t0, tie_sign * d0["mod_recPfr"] if np.nanmean(d0["mod_recPfr"][t0 < 79.6]) > 0 else d0["mod_recPfr"], color="tab:gray", lw=1.6, ls=":", label=A.rec_label)
for spec in A.dumps:
    f, lab = spec.split(":", 1); d = np.load(f + ".npz"); t = d["t"]
    ln, = ax[0].plot(t, d["mod_MAD"], lw=1.5, label=lab); ax[1].plot(t, d["mod_fIb"], lw=1.5, color=ln.get_color(), label=lab)
    ax[2].plot(t, tie_sign * d["mod_tieAC"], lw=1.5, color=ln.get_color(), label=lab)
ax[0].set_ylabel("kV, Madrid / La Cereal"); ax[0].set_ylim(340, 470); ax[1].set_ylabel("Hz, Iberia"); ax[1].set_ylim(47.6, 50.0)
ax[2].set_ylabel("MW, France AC tie (import < 0)"); ax[2].set_xlabel("r = s after 12:32:00"); ax[2].set_xlim(78, 83)
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8, loc="lower left"); a.axvline(81.40, color="k", ls=":", lw=0.8)
ax[0].set_title("Offline variants vs the PSCAD record and the report (dotted vertical: report France separation)")
plt.tight_layout(); plt.savefig(A.out, dpi=115); print("written", A.out)
