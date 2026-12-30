r"""France AC exchange [MW] against the PMU (Fig 4-91 less 1,000 MW HVDC), error split by window (RUNLOG sec 191, claude-paper).
usage: swing_parts.py <out.png> <run> [...]   share = part of the squared error of r 76.5-82 that falls in the window; "offset removed" = the model moved by its error at r 76.0-76.4."""
import sys, numpy as np; import curve_err as ce, swing_free_pred as p; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ok = ce.ok; X, Y = ce.F1["t_sim_s"][ok], ce.F1["P_pmu_MW"][ok] - 1000; WN = [(76.5, 77.9), (77.9, 79.0), (79.0, 79.8), (79.8, 80.7), (80.7, 81.1), (81.1, 82.0)]
fig, ax = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True); g = np.arange(76, 82, .01); m = np.interp(g, X, Y); ax[0].plot(g, m, "k", lw=2.4, label="Report, PMU (Fig 4-91)")
for run in sys.argv[2:]:
    r, y = p.rec(run, "PFR"); q = np.interp(g, r, y); e = q - m; a = g >= 76.5; T = (e[a] ** 2).sum(); k = (g >= 76) & (g < 76.4); off = e[k].mean()
    print(f"{run:16s} rms {np.sqrt(T / a.sum()):5.0f} | import r 76.2 {q[k].mean():6.0f} (report {m[k].mean():.0f}) | offset removed rms {np.sqrt(((e[a] - off) ** 2).mean()):5.0f} | " + " ".join(f"r {u}-{v}: mean {e[(g>=u)&(g<v)].mean():+.0f} share {100*(e[(g>=u)&(g<v)]**2).sum()/T:.0f}%;" for u, v in WN))
    l, = ax[0].plot(g, q, lw=1.4, label=run); ax[1].plot(g, e, color=l.get_color(), lw=1.4)
ax[1].axhline(0, color="k", lw=.8); ax[0].legend(); ax[0].set_ylabel("AC exchange [MW]"); ax[1].set_ylabel("model minus report [MW]"); ax[1].set_xlabel("report time [s after 12:32:00]"); [z.grid(alpha=.3) for z in ax]; fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110)
