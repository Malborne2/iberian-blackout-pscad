r"""Voltage fit of twin replays against the reconciled report voltages (S31 sec 79).
usage: python vfit_fig.py es_e k6_g   -> iberia_eq/pscad/figs/vfit_twin.png
Panels: Carmona reference (carmona_ref.py, sec 86: Fig 1-8 + zone offset) vs model WAN; model buses vs the point
measurements (Badajoz SCADA r 70, Caceres PMU r 76.42, Granada r 57.2) and the [FR] p.123 text maxima; Iberian frequency."""
import csv, os, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
A, B, F, M = rd("3-5"), rd("1-10"), rd("1-10"), rd("3-7a")
ov = (B["t_sim_s"] >= 50) & (B["t_sim_s"] <= A["t_sim_s"].max()) & np.isfinite(B["V_carmona_kV"])
CSH = float(np.mean(B["V_carmona_kV"][ov] - np.interp(B["t_sim_s"][ov], A["t_sim_s"], A["V_carmona_kV"])))
fig, ax = plt.subplots(3, 1, figsize=(12, 12))
sys.path.insert(0, H); from carmona_ref import ref, ZOFF; tcr, vcr = ref()                    # sec 86
ax[0].plot(tcr, vcr, "r", lw=2, label=f"Carmona (Fig 1-8 / 3-5) + {ZOFF:.1f} kV zone offset = WAN reference (sec 86)")
ax[0].plot(A["t_sim_s"], A["V_carmona_kV"], "r:", lw=1, label="Carmona Fig 3-5 / 1-8 as printed")
mb = (B["t_sim_s"] >= 50) & np.isfinite(B["V_carmona_kV"]); ax[0].plot(B["t_sim_s"][mb], B["V_carmona_kV"][mb], color="m", lw=1, ls="--", label="Fig 1-10 as printed (+5.95 kV bias)")
ax[1].plot(M["t_sim_s"], M["Vmax_400kV"], "r:", lw=1, label="Fig 3-7a 'maximum' (PMU subset)")
ax[1].plot([77, 78], [442.5, 451.4], "k*", ms=12, label="[FR] p.123 text maxima")
for (x, y, lb, mk) in ((70, 434.0, "Badajoz bay SCADA", "s"), (70, 430.2, "Badajoz busbars SCADA", "D"), (76.42, 431.72, "Caceres TS3 PMU", "^"), (57.2, 417.9, "Granada 400 kV", "v")):
    ax[1].plot(x, y, "k" + mk, ms=9, mfc="none", label=lb)
fm = np.isfinite(F["f_iberia_Hz"]); ax[2].plot(F["t_sim_s"][fm], F["f_iberia_Hz"][fm], "r", lw=2, label="Iberian f (Fig 1-10)")
for x, y in ((80.18, 49.5), (80.6, 49.0), (82.04, 48.0)): ax[2].plot(x, y, "r*", ms=9)
SP = ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")
for j, tg in enumerate(sys.argv[1:]):
    d = np.load(os.path.join(H, "sweep", f"cal_{tg}.npz"), allow_pickle=True); r = d["t"] - 12; b = list(d["buses"]); c = f"C{j}"
    V = d["V"] * (400 if d["V"].max() < 5 else 1); ok = np.abs(V).max(1) < 600; r, V = r[ok], V[ok]
    ax[0].plot(r, V[:, b.index("WAN")], c, lw=1.2, label=f"{tg} WAN")
    ax[1].plot(r, V[:, [b.index(x) for x in SP]].max(1), c, lw=1.2, label=f"{tg} bus maximum")
    for n, ls in (("BAD-TS", "--"), ("CAC", "-."), ("GRA", ":")): ax[1].plot(r, V[:, b.index(n)], c, ls=ls, lw=.8, label=f"{tg} {n}" if j == len(sys.argv) - 2 else None)
    w = d["w"][ok]; ul = [str(u) for u in d["units"]]; ib = [i for i, u in enumerate(ul) if not u.startswith(("CE", "Morocco"))]
    ax[2].plot(r, (50 * w[:, ib].mean(1)) if w.max() < 5 else w[:, ib].mean(1), c, lw=1.2, label=tg)
ax[0].set_xlim(-2, 80); ax[0].set_ylim(405, 455); ax[1].set_xlim(50, 80); ax[1].set_ylim(410, 465); ax[2].set_xlim(75, 85); ax[2].set_ylim(47, 50.3)
for x, lb in zip(ax, ("kV", "kV", "Hz")): x.set_ylabel(lb); x.grid(alpha=.3); x.legend(fontsize=7, loc="upper left", ncol=2)
ax[2].set_xlabel("report time r (s after 12:32:00)"); fig.suptitle("Real-time twin voltage fit against the reconciled report voltages", fontsize=11)
out = os.path.join(H, "..", "pscad", "figs", "vfit_twin.png"); fig.tight_layout(); fig.savefig(out, dpi=120); print("written", out)
