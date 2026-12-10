r"""Iberian frequency of several stage-C runs vs the report (RUNLOG S34b sec 41, agent claude-main): the krt bracket.

usage: python iberia_eq/pscad/fig_krt_bracket.py --runs "v33k1ex2c:k1 no krt" "v33k2e60c:krt 60" "v33k2e120c:krt 120" --out figs_s34/krt_bracket.png
Model f = MAD fundamental (pmu.py, 3 cycles); report f = Fig 1-10 f_iberia (PMU) and Fig 4-89 f_pmu. Vertical ticks: each run's BRKFR.
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); D = os.path.join(HERE, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--title", default="Iberian frequency: krt bracket (per-plant Q, relays refit) vs report; dotted = model France separation")
ap.add_argument("--out", required=True); A = ap.parse_args()
fig, ax = plt.subplots(figsize=(10, 5))
for fn, col, lab in (("targets_fig1-10.csv", "f_iberia_Hz", "report Fig 1-10 (PMU)"), ("targets_fig4-89.csv", "f_pmu_Hz", "report Fig 4-89 (PMU)")):
    R = [(float(r["t_sim_s"]), float(r[col])) for r in csv.DictReader(open(os.path.join(D, fn), encoding="utf-8")) if r.get(col)]
    if R: ax.plot(*zip(*R), color="k", lw=2.2 if "1-10" in fn else 1.2, alpha=0.9 if "1-10" in fn else 0.5, label=lab)
for spec in A.runs:
    run, lab = spec.split(":", 1); t, c = load(os.path.join(RUNS, run), "v2")
    ph = [np.asarray(c[f"V_MAD[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(p[:n] for p in ph), cycles=3)
    ln, = ax.plot(q["t"] - 12, q["f"], lw=1.3, label=f"{lab} ({run})")
    b = np.asarray(c["BRKFR"]) if "BRKFR" in c else None
    if b is not None:
        k = np.argmax(b[:n] > 0.5) if (b[:n] > 0.5).any() else None
        if k: ax.axvline(t[k] - 12, color=ln.get_color(), ls=":", lw=1)
ax.axvline(81.40, color="k", ls="--", lw=1); ax.text(81.45, 50.03, "report France separation 81.40", fontsize=8)
ax.set_xlim(76, 84.5); ax.set_ylim(47.6, 50.1); ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("Hz"); ax.grid(alpha=0.3)
ax.set_title(A.title); ax.legend(fontsize=8, loc="lower left")
plt.tight_layout(); out = os.path.join(HERE, A.out); plt.savefig(out, dpi=130); print("written", out)
