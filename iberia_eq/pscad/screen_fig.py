"""Stage C screening batch against the measurement: exchange with France and Carmona voltage, with a table of the marks and the plant trips (RUNLOG sec 66, agent claude-paper).
usage: (PSCAD_RUNS, PSCAD_CASES set) screen_fig.py <out.png> "<run>:<label>" ..."""
import os, re, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import swing_free_pred as p; from legacy_out import load
F1, F7 = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7b.csv"); fig, ax = plt.subplots(2, 1, figsize=(9, 8), sharex=True); ok = np.isfinite(F1["P_pmu_MW"])
ax[0].plot(F1["t_sim_s"][ok], F1["P_pmu_MW"][ok] - 1000, "k", lw=2.4, label="Measured (Final Report Fig 4-91, less 1,000 MW HVDC export)"); ax[1].plot(F7["t_sim_s"], F7["Vmax_400kV"], "k", lw=2.4, label="Measured (Final Report Fig 3-7b)"); T = {}
for a, c, ls in zip(sys.argv[2:], ("#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7"), ("-", "-", "--", "--", ":")):
    run, n = a.split(":", 1); r, y = p.rec(run, "PFR"); rv, v = p.rec(run, "CAR"); w = (r > 76.3) & (r < 82.4); ax[0].plot(r[w], y[w], color=c, ls=ls, lw=1.8, label=n); ax[1].plot(rv[w], v[w], color=c, ls=ls, lw=1.8, label=n)
    k = (r > 79) & (r < 80.7); i = np.flatnonzero(k)[y[k].argmin()]; z = np.flatnonzero((y[i:] > 0) & (r[i:] < 82.4)); z = i + z[0] if len(z) else None; e = z + y[z:z + int(.9 / (r[1] - r[0]))].argmax() if z else None; u = (rv > 79.8) & (rv < 81.2); q = np.flatnonzero(u)[v[u].argmin()]
    print(f"{n:34s} import {-y[i]:5.0f} @{r[i]:.2f} | zero {r[z] if z else float('nan'):.2f} | export {y[e] if z else float('nan'):5.0f} @{r[e] if z else float('nan'):.2f} | Carmona min {v[q]:.1f} @{rv[q]:.2f}, at 77.5 / 79 / 80 " + " / ".join(f"{np.interp(x, rv, v):.0f}" for x in (77.5, 79, 80)) + f" | end r {r[-1]:.2f}")
    t, C = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); T[n] = {re.sub(r"^.*T_", "", c_): next((round(float(t[j] - 12), 2) for j in np.flatnonzero(np.asarray(C[c_]) > .5)[:1]), None) for c_ in C if re.search(r"(^|:)T_[RA]\d", c_)}
for x in next(iter(T.values())): print(f"  {x:14s}", *(f"{T[n].get(x) or '-':>7}" for n in T))
for a, l, lim, loc in zip(ax, ("AC flow to France [MW]\n(negative = import)", "Carmona 400 kV bus [kV]"), ((-6000, 6500), (380, 480)), ("upper left", "lower left")): a.set_ylabel(l); a.set_ylim(*lim); a.grid(alpha=.25); a.legend(fontsize=8, frameon=False, loc=loc); a.spines[["top", "right"]].set_visible(False)
ax[1].set_xlabel("Time after 12:32:00 [s]"); ax[1].set_xlim(76.3, 82.4); fig.tight_layout(); fig.savefig(sys.argv[1], dpi=140)
