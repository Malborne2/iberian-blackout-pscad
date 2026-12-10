r"""Granada 400 kV voltage path: report Fig 4-10 (SCADA) vs model runs (RUNLOG S34b sec 40, agent claude-main).

usage: python iberia_eq/pscad/fig_granada_path.py --twin tw_gra_x0:GRA "tw_gra_q30:GRA-TS" ... [--pscad v26g0600b1,v26g0608b:GRA] --out figs_s34/granada_path.png
Twin npz from iberia_eq/pscad/twin_s34 (bus name after ':'); PSCAD records joined in order, fundamental (pmu.py, 3 cycles), 1 s means.
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--twin", nargs="*", default=[]); ap.add_argument("--pscad", nargs="*", default=[])
ap.add_argument("--out", required=True); ap.add_argument("--title", default="Granada 400 kV TS1: report Fig 4-10 vs model"); A = ap.parse_args()
T = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig4-10.csv"), encoding="utf-8")))
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot([float(r["t_sim_s"]) for r in T], [float(r["V_granada_kV"]) for r in T], "o-", color="k", lw=2, label="report Fig 4-10 (SCADA)")
for spec in A.pscad:
    runs, bus = spec.split(":"); rr, vv = [], []
    for run in runs.split(","):
        t, c = load(os.path.join(RUNS, run), "v2"); k = "V_" + bus.replace("-", "_")
        ph = [np.asarray(c[f"{k}[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(p[:n] for p in ph), cycles=3)
        rr.append(q["t"] - 12); vv.append(q["V"])
    rr = np.concatenate(rr); vv = np.concatenate(vv); g = np.arange(0, min(rr.max(), 70), 1.0)
    ax.plot(g, [vv[(rr > x - 1) & (rr <= x)].mean() for x in g], lw=1.5, label=f"PSCAD {runs.split(',')[-1]} {bus}")
for spec in A.twin:
    tag, bus = spec.split(":"); d = np.load(os.path.join(HERE, "twin_s34", f"{tag}.npz"), allow_pickle=True)
    r = d["t"] - 12; v = d["V"][:, list(d["buses"]).index(bus)]; m = (r >= -5) & (r <= 70)
    ax.plot(r[m], v[m], lw=1.2, label=f"twin {tag} {bus}")
ax.axvline(57.14, color="m", ls=":", lw=1); ax.text(57.4, 398, "event 3\n12:32:57.14", color="m", fontsize=8)
ax.axhline(417.9, color="m", ls="--", lw=0.8); ax.text(-28, 418.4, "trip level at 400 kV (417.9 kV; 242 kV on the 220 kV side)", color="m", fontsize=8)
ax.set_xlim(-30, 62); ax.set_ylim(394, 432); ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("kV"); ax.set_title(A.title); ax.grid(alpha=0.3)
ax.legend(fontsize=8, loc="upper left"); plt.tight_layout(); out = os.path.join(HERE, A.out); os.makedirs(os.path.dirname(out), exist_ok=True); plt.savefig(out, dpi=130)
print("written", out)
