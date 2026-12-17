r"""Reactive power an ideal source needs to hold a bus at the report's level (twin hold.<BUS> diagnostic, RUNLOG S34 sec 163),
against the report's event times ([FR] Table 3-1): LFDD stages, Morocco and France separations; plus the twin's WAN / MAD
voltage with and without the hold.
usage: python iberia_eq\pscad\fig_holdq.py <screen tag> <name>[,<name>..] [out.png]
"""
import os, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
tag, names = sys.argv[1], sys.argv[2].split(","); out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "figs_s34", f"holdq_{tag}.png")
EV = [(80.473, "Morocco ties"), (80.574, "ES LFDD 49.0"), (80.788, "ES LFDD 48.8"), (81.300, "PT LFDD 48.6"), (81.407, "France ties"),
      (81.537, "PT LFDD 48.4"), (81.838, "ES LFDD 48.2"), (82.080, "ES LFDD 48.0")]
fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
ref = np.load(os.path.join(HERE, "dumps", f"os_{tag}_{tag}ref.npz"))
ax[1].plot(ref["t"][:len(ref["mod_WAN"])], ref["mod_WAN"], color="#7f8c8d", ls="--", lw=1.2, label="twin WAN, no hold")
for i, n in enumerate(names):
    d = np.load(os.path.join(HERE, "dumps", f"os_{tag}_{tag}{n}.npz")); t = d["t"]
    for k in [k for k in d.files if k.startswith("mod_holdQ_")]:
        q = d[k]; ax[0].plot(t[:len(q)], -q / 1000.0, lw=1.4, label=f"{n}: absorption needed at {k[10:]}")
    ax[1].plot(t[:len(d["mod_WAN"])], d["mod_WAN"], lw=1.2, label=f"twin WAN, {n}")
for a_ in ax:
    for x, lab in EV: a_.axvline(x, color="#bbb", lw=0.8, ls=":")
for x, lab in EV: ax[0].text(x, ax[0].get_ylim()[1] if False else 0, lab, rotation=90, fontsize=7, va="bottom", ha="right", color="#666")
ax[0].set_ylabel("Gvar absorbed"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7, loc="upper left")
ax[0].set_title("Extra absorption an ideal source needs to hold the bus at the report's level", fontsize=10)
ax[1].axhline(458, color="#c0392b", lw=1.5, label="report Carmona plateau ~458 kV"); ax[1].set_ylim(380, 560); ax[1].set_ylabel("kV")
ax[1].grid(alpha=.3); ax[1].legend(fontsize=7, loc="upper left"); ax[1].set_xlim(80.0, 84.0); ax[1].set_xlabel("report time r [s after 12:32:00]")
fig.tight_layout(); fig.savefig(out, dpi=110); print(out)
