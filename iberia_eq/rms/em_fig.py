r"""Twin replays with emergent events (S31 sec 78) against the report: RES loss since 76 s, 400 kV maximum, Iberian
frequency, AC import. usage: python em_fig.py rt2_w612 et_b es_e   -> iberia_eq/pscad/figs/em_twin.png"""
import csv, os, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
A, B, F = rd("3-7a"), rd("3-7b"), rd("1-10")
fig, ax = plt.subplots(4, 1, figsize=(11, 12), sharex=True)
for T in (A, B):
    ax[0].plot(T["t_sim_s"], T["cum_imbalance_MW"] - np.interp(76, T["t_sim_s"], T["cum_imbalance_MW"]), "r", lw=2, alpha=.6)
    ax[1].plot(T["t_sim_s"], T["Vmax_400kV"], "r", lw=2, alpha=.6)
ax[0].plot([], [], "r", lw=2, label="report Fig 3-7a/b"); ax[1].plot([77, 78], [442.5, 451.4], "r*", ms=10, label="[FR] p.123 text")
ax[2].plot(F["t_sim_s"], F["f_iberia_Hz"], "r", lw=2, label="report Fig 1-10")
for x, y in ((80.18, 49.5), (80.6, 49.0), (82.04, 48.0)): ax[2].plot(x, y, "r*", ms=9)
ax[3].plot(79.62, 4609, "rv", ms=10, label="[CA] AC import peak 4,609 MW")
SP = ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")
for j, tg in enumerate(sys.argv[1:]):
    d = np.load(os.path.join(H, "sweep", f"cal_{tg}.npz"), allow_pickle=True); r = d["t"] - 12; b = list(d["buses"]); c = f"C{j}"
    k76 = np.argmin(abs(r - 76)); L = d["Pres"][k76].sum() - d["Pres"].sum(1); ok = np.abs(L) < 5e4
    ax[0].plot(r[ok], L[ok], c, label=tg)
    vm = d["V"][:, [b.index(x) for x in SP]].max(1) * (400 if d["V"].max() < 5 else 1); ax[1].plot(r, np.clip(vm, 300, 520), c, lw=1)
    w = d["w"]; units = list(d["units"]); ib = [i for i, u in enumerate(units) if not str(u).startswith(("CE", "Morocco"))]
    ax[2].plot(r, 50 * w[:, ib].mean(1) if w.max() < 5 else w[:, ib].mean(1), c, lw=1)
    ax[3].plot(r, -d["Ptie"], c, lw=1)
for x, lb in zip(ax, ("MW lost since 76 s", "400 kV max [kV]", "Iberian f [Hz]", "AC import [MW]")): x.set_ylabel(lb); x.grid(alpha=.3); x.legend(fontsize=8, loc="upper left")
ax[0].set_ylim(-500, 10000); ax[1].set_ylim(420, 480); ax[2].set_ylim(47, 50.3); ax[3].set_xlim(74, 85); ax[3].set_xlabel("report time r (s after 12:32:00)")
fig.suptitle("Real-time twin, emergent events (Granada relay, aggregate OV withstand stages, nuclear UF) vs report", fontsize=11)
out = os.path.join(H, "..", "pscad", "figs", "em_twin.png"); fig.tight_layout(); fig.savefig(out, dpi=120); print("written", out)
