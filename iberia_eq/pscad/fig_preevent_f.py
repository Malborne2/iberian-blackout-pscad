r"""Pre-event frequency (r 0-55) of PSCAD B1 records vs the report (RUNLOG S34c sec 65, agent claude-main).

usage: python iberia_eq/pscad/fig_preevent_f.py "<B1 run>:<label>" ... --out figs_s34/x.png
Model: median SyncUnit speed (Wspd / 2 pi), 1 s mean. Report: [FR] 3.1.2.1.2 (~50.0 Hz before 12:32:00, 49.98 by 12:32:55) and
Fig 1-10 f_iberia where digitised (r >= 50).
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); A = ap.parse_args()
fig, ax = plt.subplots(figsize=(10, 5))
fi = np.array([(float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")) if q.get("f_iberia_Hz")]).T
m = fi[0] <= 56; ax.plot(fi[0][m], fi[1][m], "k", lw=2.2, label="report Fig 1-10 (Carmona PMU)")
ax.plot([0, 55], [50.0, 49.98], "rs", ms=8, label="[FR] 3.1.2.1.2: ~50.0 at 12:32:00, 49.98 by 12:32:55")
for spec in A.runs:
    run, lab = spec.split(":", 1); t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12
    W = [np.asarray(c[k]) / (2 * np.pi) for k in c if k.endswith(":Wspd") and k.startswith("SyncUnit")]
    n = min(len(r), *map(len, W)); f = np.median(np.array([w[:n] for w in W]), axis=0); k = max(1, int(round(1.0 / np.median(np.diff(r[:n])))))
    ax.plot(r[:n], np.convolve(f, np.ones(k) / k, mode="same"), lw=1.4, label=lab)
ax.set_xlim(0, 55); ax.set_ylim(49.90, 50.02); ax.grid(alpha=.3); ax.legend(fontsize=8, loc="lower left")
ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("Hz"); ax.set_title("Pre-event frequency: the refitted CE (60-80 / 8 s) holds the report's drift")
plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
