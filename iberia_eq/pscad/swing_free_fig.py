"""Figure: France import and Carmona voltage, measured / best run / two offline candidates (RUNLOG sec 49). usage: swing_free_fig.py <dir with .npy> <out.png>"""
import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import swing_free_pred as p
B = "v68gw4S1Y6k3ec"; d, out = sys.argv[1:3]; F1, F7 = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7b.csv"); fig, ax = plt.subplots(2, 1, figsize=(9, 7.6), sharex=True)
ok = np.isfinite(F1["P_pmu_MW"]); ax[0].plot(F1["t_sim_s"][ok], F1["P_pmu_MW"][ok] - 1000, "k", lw=2, label="Measured (Final Report Fig 4-91, less the 1,000 MW HVDC export)")
ax[1].plot(F7["t_sim_s"], F7["Vmax_400kV"], "k", lw=2, label="Measured (Final Report Fig 3-7b)")
for a, bus in zip(ax, ("PFR", "CAR")):
    r, y = p.rec(B, bus); w = (r > 76.4) & (r < 81.3); a.plot(r[w], y[w], color="#0072B2", lw=1.8, label="Best run now (PSCAD)")
    for n, col, l in (("y15t", "#D55E00", "Candidate 1: right swing (offline estimate)"), ("s24t", "#009E73", "Candidate 2: smaller dip, late swing (offline estimate)")): a.plot(p.G, p.pred(B, d, n, bus), color=col, lw=1.5, ls="--", label=l)
    a.grid(alpha=.25); a.legend(fontsize=8, frameon=False, loc="upper left" if bus == "PFR" else "lower left"); a.spines[["top", "right"]].set_visible(False)
ax[0].set_ylabel("AC flow to France [MW]\n(negative = import)"); ax[0].set_ylim(-6000, 6500); ax[1].set_ylabel("Carmona 400 kV bus [kV]"); ax[1].set_ylim(350, 480); ax[1].set_xlabel("Time after 12:32:00 [s]"); ax[1].set_xlim(76.4, 81.3)
fig.tight_layout(); fig.savefig(out, dpi=140)
