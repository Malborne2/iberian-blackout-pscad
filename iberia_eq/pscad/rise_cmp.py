r"""Carmona and AC import of G records (r 55-76) against Fig 1-8 (RUNLOG sec 193, claude-paper). usage: rise_cmp.py <out.png> <record> [...]"""
import csv, sys, numpy as np; from legacy_out import load; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = np.array(sorted((float(x["t_sim_s"]), float(x["V_carmona_kV"])) for x in csv.DictReader(open("../../data/targets_fig1-8.csv", encoding="utf-8")) if x["V_carmona_kV"])).T
fig, ax = plt.subplots(2, 1, figsize=(11, 7), sharex=True); q = (B[0] > 55) & (B[0] < 76); ax[0].plot(B[0][q], B[1][q], "k", lw=2.4, label="Report (Fig 1-8)")
for run in sys.argv[2:]:
    t, c = load("C:/PSCAD_work/claude-main/v2_runs/" + run, "v2"); r = np.asarray(t) - 12; n = 200; k = np.ones(n) / n
    v = np.convolve(np.sqrt(sum(np.asarray(c[f"V_CAR[{i}]"], float)[:len(r)] ** 2 for i in (1, 2, 3))), k, "same"); y = np.convolve(np.asarray(c[[z for z in c if z.split(":")[-1] == "PFR"][0]], float)[:len(r)], k, "same"); v = v if v[len(v) // 2] > 300 else v * 1000
    e = v - np.interp(r, *B); m = lambda s, a, b: s[(r >= a) & (r < b)].mean(); w = (r > 57.3) & (r < 75.8); tr = [(z, round(float(r[np.flatnonzero(np.asarray(c[z], float)[:len(r)] > .5)[0]]), 2)) for z in c if z.startswith("T_") and (np.asarray(c[z], float)[:len(r)] > .5).any()]
    print(f"{run:12s} Carmona minus report r 55.3-57 {m(e,55.3,57):+.1f} | 57.3-59.5 {m(e,57.3,59.5):+.1f} | 59.5-66 {m(e,59.5,66):+.1f} | 67-76 {m(e,67,75.8):+.1f} | rise 60-65 to 69-75 {m(v,69,75)-m(v,60,65):+.1f} (report {m(v-e,69,75)-m(v-e,60,65):+.1f}) | rms 57.3-75.8 {np.sqrt((e[w]**2).mean()):.2f} | import r 75.5 {m(y,75.2,75.8):.0f} | trips {tr}")
    w = (r > 55.2) & (r < 75.9); ax[0].plot(r[w], v[w], lw=1.3, label=run); ax[1].plot(r[w], y[w], lw=1.3)
ax[0].legend(); ax[0].set_ylabel("Carmona [kV]"); ax[1].set_ylabel("AC exchange [MW]"); ax[1].set_xlabel("report time [s after 12:32:00]"); [z.grid(alpha=.3) for z in ax]; fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110)
