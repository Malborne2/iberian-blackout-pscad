r"""The report's south-Spain 400 kV traces after r 78 side by side (RUNLOG S34 sec 159): Fig 3-7b ('400 kV maximum', Carmona
level), Fig 1-10 Carmona, and the Fig 4-99 raster points (about 1.1 s per pixel, timing +0.52 s, sd 0.60 vs the others), with
+-1 s bars on the raster times. Shows that the raster's 423.7 kV at r 82.39 sits at the onset of the final collapse.
usage: python iberia_eq\pscad\fig_south_traces.py [out.png]"""
import csv, os, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "rms")); import carmona_ref as C
D = os.path.join(HERE, "..", "..", "data")
rows = [r for r in csv.DictReader(open(os.path.join(D, "targets_fig1-10.csv"), encoding="utf-8")) if r.get("V_carmona_kV")]
t1 = np.array([float(r["t_sim_s"]) for r in rows]); v1 = np.array([float(r["V_carmona_kV"]) for r in rows])
t7, v7 = C.fig37b(); t9, v9 = C.fig499()
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(t7, v7, color="#c0392b", lw=2.2, label="Fig 3-7b (400 kV maximum, Carmona level)")
ax.plot(t1, v1, color="#e67e22", lw=1.4, label="Fig 1-10 Carmona")
m = t9 >= 76; ax.errorbar(t9[m], v9[m], xerr=1.0, fmt="o", color="#8e44ad", capsize=3, label="Fig 4-99 raster points (+-1 s timing)")
ax.annotate("423.7 kV at r 82.39:\nwithin 1 s of the collapse onset", xy=(82.39, 423.7), xytext=(79.2, 415), arrowprops=dict(arrowstyle="->"), fontsize=8)
ax.set_xlim(76, 85); ax.set_ylim(380, 480); ax.grid(alpha=.3); ax.legend(fontsize=8, loc="lower left")
ax.set_xlabel("report time r [s after 12:32:00]"); ax.set_ylabel("kV"); ax.set_title("South Spain 400 kV in the Final Report after r 76", fontsize=10)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "figs_s34", "south_traces.png"); fig.tight_layout(); fig.savefig(out, dpi=110); print(out)
