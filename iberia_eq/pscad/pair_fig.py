"""Figure: a normal and a pre-calibrated run of one design against the best run and the measurement: France AC flow, Carmona voltage, RES output lost (RUNLOG sec 52).
usage: (PSCAD_RUNS, PSCAD_CASES set) python iberia_eq/pscad/pair_fig.py <best run> <normal run> <pre-calibrated run> <out.png>"""
import os, re, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import swing_free as sf, swing_free_pred as p
from legacy_out import load
def loss(run):
    """RES output lost since r 76.2 [MW], all plants: (VD ID + VQ IQ) x Sbase, 40 ms mean"""
    w = os.path.join(os.environ["PSCAD_CASES"], sf.case_of(run), "v2.gf81_x86"); rd = lambda n: open(os.path.join(w, n), encoding="latin-1").read()
    od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', rd("v2.map")))); fs = re.sub(r"&\s*\n\s*&", "", rd("Main.f")); cl = re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S); assert len(od) == len(cl)
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12
    P = sum((c[u + ":VD"] * c[u + ":ID"] + c[u + ":VQ"] * c[u + ":IQ"]) * float(v.split(",")[3]) for u, v in zip(od, cl)); P = np.convolve(P, np.ones(40) / 40, "same"); return r, P[np.abs(r - 76.2) < .02].mean() - P
F1, F7, F6 = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7b.csv"), p.rd("targets_fig3-7a.csv"); fig, ax = plt.subplots(3, 1, figsize=(9, 10), sharex=True); ok = np.isfinite(F1["P_pmu_MW"])
ax[0].plot(F1["t_sim_s"][ok], F1["P_pmu_MW"][ok] - 1000, "k", lw=2, label="Measured (Final Report Fig 4-91, less the 1,000 MW HVDC export)"); ax[1].plot(F7["t_sim_s"], F7["Vmax_400kV"], "k", lw=2, label="Measured (Final Report Fig 3-7b)")
q = np.isfinite(F6["cum_imbalance_MW"]); ti, y = F6["t_sim_s"][q], F6["cum_imbalance_MW"][q]; ax[2].plot(ti, y - np.interp(76.2, ti, y), "k", lw=2, label="Final Report Fig 3-7a")
for run, col, ls, n in zip(sys.argv[1:4], ("#0072B2", "#E69F00", "#009E73"), (":", "--", "-"), ("Best run now", "v80, normal relay settings", "v80, pre-calibrated relays")):
    for a, bus in zip(ax, ("PFR", "CAR")):
        r, y = p.rec(run, bus); w = (r > 76.4) & (r < 81.3); a.plot(r[w], y[w], color=col, ls=ls, lw=1.8, label=n)
    r, y = loss(run); w = (r > 76.4) & (r < 81.3); ax[2].plot(r[w], y[w], color=col, ls=ls, lw=1.8, label=n)
for a, l, lim, loc in zip(ax, ("AC flow to France [MW]\n(negative = import)", "Carmona 400 kV bus [kV]", "Renewable output lost\nsince 76.2 s [MW]"), ((-6000, 6500), (380, 480), (0, 11000)), ("upper left", "lower left", "upper left")):
    a.set_ylabel(l); a.set_ylim(*lim); a.grid(alpha=.25); a.legend(fontsize=8, frameon=False, loc=loc); a.spines[["top", "right"]].set_visible(False)
ax[2].set_xlabel("Time after 12:32:00 [s]"); ax[2].set_xlim(76.4, 81.3); fig.tight_layout(); fig.savefig(sys.argv[4], dpi=140)
