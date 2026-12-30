"""Exchange with France and Carmona of several stage-C records against the report's measurements (RUNLOG sec 177, claude-paper). usage: python swing_cmp.py <out.png> <run> ..."""
import sys, swing_free_pred as p, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
F, V = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7b.csv"); o, q = np.isfinite(F["P_pmu_MW"]), np.isfinite(V["Vmax_400kV"]); f, a = plt.subplots(2, 1, figsize=(10, 9))
a[0].plot(F["t_sim_s"][o], F["P_pmu_MW"][o] - 1000, "k", lw=2.4, label="Report, PMU (Fig 4-91), AC part"); a[1].plot(V["t_sim_s"][q], V["Vmax_400kV"][q], "k", lw=2.4, label="Report (Fig 3-7b)")
for r in sys.argv[2:]:
    x, y = p.rec(r, "PFR"); a[0].plot(x, y, label=r); m = (x > 78) & (x < 80.2); print(r, "end r", round(float(x[-1]), 2), "zero crossings", [round(float(x[i]), 2) for i in np.flatnonzero(np.diff(np.sign(y + 1000))) if 79.8 < x[i] < 82], "import max", round(float(-y[m].min())), "at", round(float(x[m][y[m].argmin()]), 2)); x, y = p.rec(r, "CAR"); a[1].plot(x, y, label=r)
for z in a: z.set_xlim(76.3, 85); z.grid(alpha=.3); z.legend()
a[0].set_ylim(-6000, 6000); a[1].set_ylim(400, 475); a[0].set_ylabel("Exchange, AC [MW]"); a[1].set_ylabel("Carmona [kV]"); a[1].set_xlabel("Report time after 12:32:00 [s]"); f.tight_layout(); f.savefig(sys.argv[1], dpi=110)
