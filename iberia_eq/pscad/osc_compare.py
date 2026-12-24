r"""Compare stage-C runs over r 76-84 (S36 sec 25): Carmona 400 kV vs [FR] Fig 3-7b, Iberian f vs Fig 1-10, France AC tie PFR.

usage: python iberia_eq\pscad\osc_compare.py <run> [<run> ...] --fig out.png [--xlim 76 84] [--win 79.5-82]
Prints per run over --win: Carmona rms error vs Fig 3-7b, path length (sum |dV| of the 0.1 s mean, kV; the size of the swings),
f rms vs Fig 1-10 (mHz).
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from legacy_out import load
import carmona_ref as CRF
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--fig", required=True)
ap.add_argument("--xlim", type=float, nargs=2, default=[76.0, 84.0]); ap.add_argument("--win", default="79.5-82"); A = ap.parse_args()
WA, WB = map(float, A.win.split("-"))
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")))
TI, VI = np.array(sorted((float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in rows if q["f_iberia_Hz"])).T
TC, VC = (np.asarray(x) for x in CRF.fig37b()); k = np.isfinite(VC); TC, VC = TC[k], VC[k]
fig, ax = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
ax[0].plot(TC, VC, color="#b03a2e", lw=2.5, label="Report Fig 3-7b (Carmona)"); ax[1].plot(TI, VI, color="#b03a2e", lw=2.5, label="Report Fig 1-10")
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
for run in A.runs:
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12; dt = t[1] - t[0]
    def sm(x, w): n = max(1, int(w / dt)); return np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
    car = sm(np.sqrt(sum(c[f"V_CAR[{i}]"] ** 2 for i in (1, 2, 3))), 0.1)
    ws = sorted(q for q in c if q.startswith("SyncUnit(") and q.endswith(":Wspd")); ce = [q for q in ws if abs(np.median(c[q.replace("Wspd", "POUT")])) < 0.05]
    fi = np.median(np.array([sm(c[q], 0.2) for q in ws if q not in ce]) / (2 * np.pi), axis=0); pf = sm(c["PFR"], 0.2)
    m = (r >= WA) & (r <= WB); e = car[m] - np.interp(r[m], TC, VC); ef = fi[m] - np.interp(r[m], TI, VI)
    print(f"{run:22s} CAR r{A.win} rms {np.sqrt(np.mean(e ** 2)):.2f} mean {e.mean():+.2f} kV, path {np.sum(np.abs(np.diff(car[m][::int(0.1 / dt) or 1]))):.0f} kV | f rms {1000 * np.sqrt(np.mean(ef ** 2)):.0f} mHz")
    v = (r >= A.xlim[0]) & (r <= A.xlim[1])
    ax[0].plot(r[v], car[v], lw=1, label=run); ax[1].plot(r[v], fi[v], lw=1, label=run); ax[2].plot(r[v], pf[v], lw=1, label=run)
for a, yl in zip(ax, ("Carmona 400 kV [kV]", "Iberian frequency [Hz]", "France AC tie PFR [MW]")):
    a.set_ylabel(yl); a.grid(alpha=0.3); a.legend(fontsize=8); a.axvspan(WA, WB, color="0.9", zorder=0)
for x, lb in ((79.62, "max import"), (80.26, "zero"), (80.52, "max export"), (81.407, "OOS trip")):   # [CA] p.54/105 (SOURCES 12.5)
    ax[2].axvline(x, color="#b03a2e", ls="--", lw=1); ax[2].text(x, ax[2].get_ylim()[1], lb, fontsize=7, color="#b03a2e", ha="center", va="bottom")
ax[0].set_ylim(400, 475); ax[1].set_ylim(48.0, 50.4); ax[2].set_xlim(*A.xlim); ax[2].set_xlabel("report time r [s after 12:32:00]")
fig.tight_layout(); fig.savefig(A.fig, dpi=110); print("figure", A.fig)
