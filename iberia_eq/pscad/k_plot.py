r"""Carmona and AC exchange r 0-55 of saved main curves against the report (RUNLOG sec 213, claude-paper). usage: k_plot.py <out.png> <curves.npz>=<label> ..."""
import sys, csv, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = np.array(sorted((float(x["t_sim_s"]), float(x["V_carmona_kV"])) for x in csv.DictReader(open("../../data/targets_fig1-8.csv", encoding="utf-8")) if x["V_carmona_kV"])).T; C = ["#2563eb", "#ea7317", "#0d9488", "#7c3aed"]
f, a = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True); q = (B[0] >= 0) & (B[0] < 55); a[0].plot(B[0][q], B[1][q], "k", lw=2.4, label="Report (Fig 1-8)"); a[1].plot([54, 76.2], [-550, -1108], "k*", ms=13, label="Report, about 550 MW import at 54 s")
for c, s in zip(C, sys.argv[2:]):
    p, l = s.split("="); z = np.load(p); r = z["t"] - 12; k = np.ones(40) / 40; g = slice(40, -40); v = np.convolve(z["V_CAR"], k, "same")[g]; y = np.convolve(z["PFR"], k, "same")[g]; r = r[g]; a[0].plot(r, v, color=c, lw=1.4, label=l); a[1].plot(r, y, color=c, lw=1.4)
    m = r > r[-1] - 3; print(l, "end r %.1f Carmona - report %+.1f kV, exchange %.0f MW (last 3 s)" % (r[-1], (v - np.interp(r, *B))[m].mean(), y[m].mean()))
a[0].set_ylabel("Carmona, 400 kV bus [kV]"); a[1].set_ylabel("AC exchange with France [MW], import negative"); a[1].set_xlabel("report time [s after 12:32:00]"); a[1].set_xlim(0, 56); [(x.grid(alpha=.3), x.legend(loc="best", fontsize=9)) for x in a]; f.tight_layout(); f.savefig(sys.argv[1], dpi=110)
