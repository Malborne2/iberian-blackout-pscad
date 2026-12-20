r"""Carmona 400 kV over r 0-55 of B1 records against the report (Fig 1-8), and the French AC flow (RUNLOG S34 sec 218).
usage: python iberia_eq\pscad\fig_rise.py <out.png> <B1 run>[=label] [..]   (env PSCAD_RUNS)"""
import os, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "rms")); from legacy_out import load; from pmu import pmu; import carmona_ref as CR
tr, vr = CR.fig18()[:2]; fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True); ax[0].plot(tr, vr, color="#c0392b", lw=2.6, label="Report Fig 1-8 (Carmona PMU)")
for (k, l), col in zip([(a.split("=", 1) + [a])[:2] for a in sys.argv[2:]], ("k", "#7f8c8d", "#2471a3", "#239b56", "#d35400", "#8e44ad")):
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], k), "v2"); p = pmu(t, *(c[f"V_CAR[{q}]"] for q in (1, 2, 3)), cycles=3); n = 25
    f = lambda y: np.convolve(y, np.ones(n) / n, "valid"); ax[0].plot(f(np.asarray(p["t"]) - 12), f(np.asarray(p["V"])), color=col, lw=1.3, label=l); ax[1].plot(t - 12, c["PFR"], color=col, lw=1.2, label=l)
ax[0].set(xlim=(0, 55), ylim=(405, 428), ylabel="kV", title="Carmona 400 kV before Granada trips (PSCAD)"); ax[1].set(ylabel="MW", xlabel="report time r [s after 12:32:00]", title="France AC flow (+ = export from Spain)")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110); print(sys.argv[1])
