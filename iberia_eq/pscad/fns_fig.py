r"""Figure of one fullnet_swing variant against the report (RUNLOG S34 sec 7, agent claude-main). One report curve vs one model curve.

usage: python iberia_eq\pscad\fns_fig.py dumps/<tag>_<variant>.npz [--label "..."] [--out figs/fns_<variant>.png] [--hvdc 1000]
Panels: Iberian frequency (replay median of the Iberian units) vs Fig 1-10; AC export Spain -> France (replay tieAC) vs Fig 4-91
net exchange minus the HVDC (--hvdc MW, [FR] p.136: 2 x 500 MW until r 84); CE speed (replay) vs Bassecourt (Fig 1-10 f_CE).
"""
import argparse, csv, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("--label", default="offline model"); ap.add_argument("--out")
ap.add_argument("--hvdc", type=float, default=1000.0); A = ap.parse_args()
def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    pts = sorted((float(r_["t_sim_s"]), float(r_[col])) for r_ in rows if r_.get(col) not in ("", None) and r_["t_sim_s"])
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
d = np.load(A.npz); t = d["t"]; lo, hi = t[0], t[-1]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(3, 1, figsize=(9.5, 9), sharex=True)
for a_, (nm, col, key, off, yl) in zip(ax, (("fig1-10", "f_iberia_Hz", "mod_fIb", 0.0, "Iberian f [Hz]"),
                                             ("fig4-91", "P_pmu_MW", "mod_tieAC", A.hvdc, "AC export Spain -> France [MW]"),
                                             ("fig1-10", "f_CE_Hz", "mod_fCE", 0.0, "CE f [Hz]"))):
    x, y = ref(nm, col); m = (x >= lo) & (x <= hi)
    a_.plot(x[m], y[m] - off, "k", lw=1.8, label=f"report {nm.replace('fig', 'Fig ')}" + (f" (net - {off:.0f} MW HVDC)" if off else ""))
    a_.plot(t, d[key], "C3", lw=1.3, label=A.label); a_.set_ylabel(yl); a_.grid(alpha=0.3); a_.legend(fontsize=8, loc="lower left")
ax[2].set_xlabel("report time r [s after 12:32:00]"); ax[0].set_title("Offline whole-network replay (closed-loop protections) vs report")
fig.tight_layout(); out = A.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs", "fns_" + os.path.basename(A.npz)[:-4] + ".png")
fig.savefig(out, dpi=110); print("figure", out)
