r"""PSCAD stage-C records side by side against the report, r 76-84.5 (RUNLOG S34 sec 156): Carmona 400 kV (CAR, report
Fig 3-7b / Fig 1-10), Madrid 400 kV (dip and overshoot), Iberian frequency (machine mean; report Fig 1-10).
usage: python iberia_eq\pscad\fig_runs_cmp.py <out.png> <run>[=label] [<run>[=label] ..]     (env PSCAD_RUNS)
"""
import csv, os, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); DATA = os.path.join(HERE, "..", "..", "data")
from legacy_out import load
from pmu import pmu
def rd(n, col):
    rows = [r for r in csv.DictReader(open(os.path.join(DATA, f"targets_fig{n}.csv"), encoding="utf-8")) if r.get(col)]
    return np.array([float(r["t_sim_s"]) for r in rows]), np.array([float(r[col]) for r in rows])
out = sys.argv[1]; runs = [(a.split("=", 1) + [a])[:2] for a in sys.argv[2:]]
fig, ax = plt.subplots(3, 1, figsize=(11, 11), sharex=True)
t7, v7 = rd("3-7b", "Vmax_400kV"); t1, v1 = rd("1-10", "V_carmona_kV"); tf, f1 = rd("1-10", "f_iberia_Hz")
ax[0].plot(t7, v7, color="#c0392b", lw=2.4, label="Report Fig 3-7b (400 kV max, Carmona level)")
ax[0].plot(t1, v1, color="#e67e22", lw=1.4, label="Report Fig 1-10 Carmona")
ax[2].plot(tf, f1, color="#c0392b", lw=2.4, label="Report Fig 1-10 Iberian frequency")
lc = [(float(q["t_sim_s"]), float(q["V_lacereal_kV"])) for q in csv.DictReader(open(os.path.join(DATA, "targets_fig4-90.csv"), encoding="utf-8")) if q.get("V_lacereal_kV")]
ax[1].plot(*zip(*lc), color="#c0392b", lw=2.4, label="Report Fig 4-90 La Cereal PMU (north of Madrid)")   # S34 sec 198
cols = ["k", "#2471a3", "#239b56", "#8e44ad", "#d35400", "#16a085", "#7f8c8d"]
for i, (run, lab) in enumerate(runs):
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); st = dict(color=cols[i % len(cols)], lw=1.4 if i else 1.8)
    for k, b in ((0, "CAR"), (1, "MAD")):
        p = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); ax[k].plot(p["t"] - 12.0, p["V"], label=lab, **st)
    ins = sorted({k_.split(":")[0] for k_ in c if k_.startswith("SyncUnit(")}); F = np.array([c[i_ + ":Wspd"] for i_ in ins]) / (2 * np.pi)
    kg = min(int(np.searchsorted(np.asarray(t) - 12.0, 82.5)), F.shape[1] - 1); F = F[np.abs(F[:, kg] - np.median(F[:, kg])) < 1.0]   # as report_overlay, at r 82.5 (sec 168)
    ax[2].plot(t - 12.0, F.mean(axis=0), label=lab, **st)
for a_, yl, tt in ((ax[0], (400, 540), "Carmona 400 kV: dip and post-r 81 overshoot"), (ax[1], (340, 520), "Madrid 400 kV"), (ax[2], (47.0, 50.2), "Iberian frequency (machine mean, as report_overlay)")):
    a_.set_xlim(76, 84.5); a_.set_ylim(*yl); a_.grid(alpha=.3); a_.set_title(tt, fontsize=10); a_.legend(fontsize=7, loc="upper left")
ax[0].set_ylabel("kV"); ax[1].set_ylabel("kV"); ax[2].set_ylabel("Hz"); ax[2].set_xlabel("report time r [s after 12:32:00]")
fig.suptitle(os.environ.get("FIG_TITLE", "PSCAD stage C from the r 76 snapshots vs the report"), fontsize=11); fig.tight_layout(); fig.savefig(out, dpi=110); print(out)
