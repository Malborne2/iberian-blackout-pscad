"""France exchange and Carmona: measurement, the report's own simulation (Fig 4-91) and PSCAD runs, with the whole-curve error (RUNLOG sec 73, agent claude-paper).
usage: sep_fig.py <out.png> "<run>:<label>" ..."""
import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, curve_err as ce, swing_free_pred as p
C = ["#0072B2", "#E69F00", "#009E73"]; F, V = ce.F1, ce.F7; t = F["t_sim_s"]; a = np.isfinite(F["P_sim_MW"])
fig, ax = plt.subplots(2, 1, figsize=(9, 8), sharex=True); es = ce.err(t[a], F["P_sim_MW"][a] - 1000)["all"]
ax[0].plot(t[ce.ok], F["P_pmu_MW"][ce.ok] - 1000, "k", lw=2.6, label="Measured (Final Report Fig 4-91, less 1,000 MW HVDC)"); ax[0].plot(t[a], F["P_sim_MW"][a] - 1000, color="#888", ls="--", lw=1.8, label=f"Report's own simulation (Fig 4-91): error {es:,.0f} MW"); ax[1].plot(V["t_sim_s"][ce.ov], V["Vmax_400kV"][ce.ov], "k", lw=2.6, label="Measured (Final Report Fig 3-7b)")
for c, s in zip(C, sys.argv[2:]):
    n, l = s.split(":", 1); e = ce.err(*p.rec(n, "PFR"), *p.rec(n, "CAR")); r, y = p.rec(n, "PFR"); ax[0].plot(r, y, color=c, lw=1.8, label=f"{l}: error {e['all']:,.0f} MW"); r, y = p.rec(n, "CAR"); k = max(1, int(.02 / (r[1] - r[0]))); ax[1].plot(r, np.convolve(y, np.ones(k) / k, "same"), color=c, lw=1.4, label=f"{l}: error {e['V_all']:.1f} kV")
ax[0].set_ylabel("AC flow to France [MW]\n(negative = import)"); ax[1].set_ylabel("Carmona 400 kV bus [kV]"); ax[1].set_xlabel("Time after 12:32:00 [s]"); ax[1].set_ylim(405, 485); ax[0].set_xlim(76.4, 82.3)
for x in ax: x.grid(alpha=.25); x.legend(fontsize=8, frameon=False, loc="upper left" if x is ax[0] else "lower left"); [x.spines[q].set_visible(False) for q in ("top", "right")]
ax[0].set_ylim(-6000, 8200); fig.tight_layout(); fig.savefig(sys.argv[1], dpi=130)
