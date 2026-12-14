r"""Madrid 400 kV voltage of PSCAD runs vs the La Cereal PMU ([FR] Fig 4-90; RUNLOG S34c sec 53, agent claude-main).

usage: python iberia_eq/pscad/fig_lacereal.py "<run>:<label>" ... --out figs_s34/x.png [--bus MAD]
Report: data/targets_fig4-90.csv V_pmu_pu (PMU, magenta) and V_sim_pu (the Expert Panel's simulation, blue), x 400 kV.
Model: the run's V_<bus> (MAD hub; La Cereal is north of Madrid), MAD PMU method (3 cycles).
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--bus", default="MAD"); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig4-90.csv"), encoding="utf-8")))
tr = np.array([float(q["t_sim_s"]) for q in rows]); pm = np.array([float(q["V_pmu_pu"]) for q in rows]); sm = np.array([float(q["V_sim_pu"]) for q in rows])
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(tr, pm * 400, "k", lw=2.4, label="report: La Cereal PMU (Fig 4-90)")
ax.plot(tr, sm * 400, color="grey", lw=1.2, ls="--", label="report: Expert Panel simulation (Fig 4-90)")
for spec in A.runs:
    run, lab = spec.split(":", 1); t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), run), "v2")
    ph = [np.asarray(c[f"V_{A.bus}[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(p[:n] for p in ph), cycles=3)
    ax.plot(q["t"] - 12, q["V"], lw=1.4, label=f"{lab} ({run}, {A.bus})")
ax.set_xlim(76, 83); ax.set_ylim(300, 480); ax.grid(alpha=.3); ax.legend(fontsize=8, loc="lower left")
ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("kV (400 kV level)")
ax.set_title("Central Spain voltage: the slip dip is ~0.6 s later and ~50 kV deeper in the model"); plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
