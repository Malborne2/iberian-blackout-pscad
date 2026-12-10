r"""Offline CE inertia screen vs the report (RUNLOG S34b sec 47, agent claude-main): Iberia / CE frequency and AC tie.

usage: python iberia_eq/pscad/fig_ce_inertia.py dumps/s34h --vars base:"label" h2:"label" ... --out figs_s34/x.png
Dumps from fullnet_swing (FULLNET_DUMP=<prefix>); report = Fig 1-10 f_iberia / f_CE, Fig 4-91 P_pmu - 1000 MW HVDC.
"""
import argparse, csv, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("prefix"); ap.add_argument("--vars", nargs="+", required=True); ap.add_argument("--out", required=True)
A = ap.parse_args()
def ref(fn, col, off=0.0):
    return [(float(r["t_sim_s"]), float(r[col]) + off) for r in csv.DictReader(open(os.path.join(D, fn), encoding="utf-8")) if r.get(col) not in ("", None)]
fig, ax = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
ax[0].plot(*zip(*ref("targets_fig1-10.csv", "f_iberia_Hz")), "k", lw=2.4, label="report f Iberia")
ax[0].plot(*zip(*ref("targets_fig1-10.csv", "f_CE_Hz")), "k--", lw=1.6, label="report f CE")
ax[1].plot(*zip(*ref("targets_fig4-91.csv", "P_pmu_MW", -1000.0)), "k", lw=2.4, label="report AC tie (Fig 4-91 - HVDC)")
for spec in A.vars:
    v, l = spec.split(":", 1); d = np.load(f"{A.prefix}_{v}.npz"); t = d["t"]
    ln, = ax[0].plot(t, d["mod_fIb"], lw=1.3, label=l); ax[0].plot(t, d["mod_fCE"], ls="--", lw=1.0, color=ln.get_color())
    tie = d["mod_tieAC"]; tie = -tie if np.nanmean(tie[t < 79.6]) > 0 else tie                  # import < 0 as the report
    ax[1].plot(t, tie, lw=1.3, color=ln.get_color(), label=l)
ax[0].set_ylim(47.8, 50.1); ax[0].set_ylabel("Hz"); ax[1].set_ylabel("AC tie MW (import < 0)"); ax[1].set_xlabel("r = s after 12:32:00")
ax[0].set_xlim(78, 83.5)
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8, loc="lower left")
ax[0].set_title("Offline on L1: CE inertia vs the report (solid Iberia, dashed CE)"); plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
