r"""Why the Iberian dive is missing (RUNLOG S34c sec 52, agent claude-main): loss budget and bus voltages, model vs report.

usage: python iberia_eq/pscad/fig_dive_cause.py <run> --out figs_s34/x.png
Left: cumulative generation loss since r 76.2, the report's list (Table 3-3 named + Table 3-1 unnamed, loss_budget_t31.py) and
Fig 3-7a, vs the run's RES output drop (res_budget.py). Right: 400 kV bus voltages of the run (MAD PMU method) vs [FR] Fig 1-10
Carmona.
"""
import argparse, csv, os, re, subprocess, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", required=True); A = ap.parse_args()
D = os.path.join(HERE, "..", "..", "data")
out = subprocess.run([sys.executable, os.path.join(HERE, "loss_budget_t31.py"), A.run], capture_output=True, text=True).stdout.splitlines()
rows = [l for l in out if re.match(r"^\s*\d+\.\d+ \|", l)]
r_ = np.array([float(l.split("|")[0]) for l in rows]); t31 = np.array([float(l.split("|")[1].split()[2]) for l in rows])
mod = np.array([float(l.split("|")[3].split()[0]) for l in rows])
f37 = np.array([(float(q["t_sim_s"]), float(q["cum_imbalance_MW"])) for q in csv.DictReader(open(os.path.join(D, "targets_fig3-7a.csv"), encoding="utf-8")) if q.get("cum_imbalance_MW")]).T
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
ax[0].plot(r_, t31 / 1000, "k", lw=2.2, marker="o", label="report: Table 3-3 named + Table 3-1 unnamed")
m = f37[0] >= 76.2; ax[0].plot(f37[0][m], (f37[1][m] - np.interp(76.2, *f37)) / 1000, color="grey", lw=1.4, label="report Fig 3-7a (imbalance)")
ax[0].plot(r_, mod / 1000, lw=1.8, marker="s", label=f"{A.run}: RES output lost")
ax[0].set_xlabel("r = s after 12:32:00"); ax[0].set_ylabel("GW lost since r 76.2"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=8)
ax[0].set_title("Generation lost: the model loses more, earlier")
car = np.array([(float(q["t_sim_s"]), float(q["V_carmona_kV"])) for q in csv.DictReader(open(os.path.join(D, "targets_fig1-10.csv"), encoding="utf-8")) if q.get("V_carmona_kV")]).T
ax[1].plot(*car, "k", lw=2.4, label="report Carmona (Fig 1-10)")
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2")
for bus in ("CAR", "MAD", "VAL", "N", "CAT"):
    ph = [np.asarray(c[f"V_{bus}[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(p[:n] for p in ph), cycles=3)
    ax[1].plot(q["t"] - 12, q["V"], lw=1.2, ls="--" if bus == "CAR" else "-", label=f"{A.run}: {bus}")
ax[1].set_xlim(78, 82); ax[1].set_ylim(100, 480); ax[1].set_xlabel("r = s after 12:32:00"); ax[1].set_ylabel("kV (400 kV level)")
ax[1].grid(alpha=.3); ax[1].legend(fontsize=8, loc="lower left"); ax[1].set_title("Voltages: the model collapses in the north / Catalonia")
plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
