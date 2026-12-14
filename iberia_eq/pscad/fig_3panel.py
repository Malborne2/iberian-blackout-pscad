r"""Three-panel event comparison, voltage and frequency together (RUNLOG S34c sec 70, agent claude-main).

usage: python iberia_eq/pscad/fig_3panel.py "<stage-C run>:<label>" ... --out figs_s34/x.png [--prefix <run>=<b2>,<b1> ...] [--xlim 70 84.5]
Panels: (1) Carmona 400 kV: [FR] Fig 1-8 to r 78.8 and Fig 3-7b after (carmona_ref.py, never stitched) vs the run's V_CAR;
(2) central Spain: La Cereal PMU and the Expert Panel simulation ([FR] Fig 4-90) vs the run's V_MAD; (3) Iberian frequency:
Fig 1-10 (Carmona PMU) vs the run's MAD-bus PMU frequency. Model quantities via pmu.py (3 cycles). With --prefix the run's
B2 / B1 records are drawn before r 76.
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from legacy_out import load
from pmu import pmu
import carmona_ref as CR
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); D = os.path.join(HERE, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True)
ap.add_argument("--prefix", nargs="*", default=[]); ap.add_argument("--xlim", type=float, nargs=2, default=[70.0, 84.5]); A = ap.parse_args()
PRE = dict(p.split("=", 1) for p in A.prefix)
fig, ax = plt.subplots(3, 1, figsize=(11, 12), sharex=True)
r18, v18 = CR.fig18(); r3b, v3b = CR.fig37b()
ax[0].plot(r18, v18, "k", lw=2.4, label="report Fig 1-8 (Carmona)"); ax[0].plot(r3b, v3b, "k--", lw=1.8, label="report Fig 3-7b (Carmona level, r > 78.8)")
rows = list(csv.DictReader(open(os.path.join(D, "targets_fig4-90.csv"), encoding="utf-8")))
tr = np.array([float(q["t_sim_s"]) for q in rows])
ax[1].plot(tr, np.array([float(q["V_pmu_pu"]) for q in rows]) * 400, "k", lw=2.4, label="report La Cereal PMU (Fig 4-90)")
ax[1].plot(tr, np.array([float(q["V_sim_pu"]) for q in rows]) * 400, color="grey", ls="--", lw=1.2, label="Expert Panel simulation (Fig 4-90)")
fi = np.array([(float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in csv.DictReader(open(os.path.join(D, "targets_fig1-10.csv"), encoding="utf-8")) if q.get("f_iberia_Hz")]).T
ax[2].plot(*fi, "k", lw=2.4, label="report Fig 1-10 (Carmona PMU)")
def series(run, bus):
    out = []
    for r_ in ([*PRE.get(run, "").split(",")[::-1]] if run in PRE else []) + [run]:
        if not r_: continue
        t, c = load(os.path.join(RUNS, r_), "v2"); ph = [np.asarray(c[f"V_{bus}[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph))
        q = pmu(t[:n], *(p[:n] for p in ph), cycles=3); out.append((q["t"] - 12, q["V"], q["f"]))
    return [np.concatenate([o[k] for o in out]) for k in range(3)]
for spec in A.runs:
    run, lab = spec.split(":", 1)
    r, v, _ = series(run, "CAR"); ln, = ax[0].plot(r, v, lw=1.3, label=lab)
    r, v, f = series(run, "MAD"); ax[1].plot(r, v, lw=1.3, color=ln.get_color(), label=lab); ax[2].plot(r, f, lw=1.3, color=ln.get_color(), label=lab)
ax[0].set_ylabel("kV, Carmona"); ax[1].set_ylabel("kV, Madrid / La Cereal"); ax[2].set_ylabel("Hz, Iberia")
ax[0].set_ylim(400, 470); ax[1].set_ylim(300, 470); ax[2].set_ylim(47.6, 50.05); ax[2].set_xlim(*A.xlim); ax[2].set_xlabel("r = s after 12:32:00")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8, loc="lower left"); a.axvline(81.40, color="k", ls=":", lw=0.8)
ax[0].set_title("Voltage and frequency vs the report (dotted: report France separation 81.40)")
plt.tight_layout(); plt.savefig(A.out, dpi=115); print("written", A.out)
