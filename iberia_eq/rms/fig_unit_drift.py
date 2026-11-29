r"""Unit frequency and reactive power of a PSCAD run against its RMS twin (S31 sec 17: G1 Almaraz slip in faulty v5b).

usage: python iberia_eq\rms\fig_unit_drift.py v5b_20s iberia_eq\rms\out_v5b.npz --units "G1 Almaraz II" "G2 Cat nuclear A" "G3 Cat nuclear B"
Writes iberia_eq/pscad/figs/drift_<tag>.png.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pscad_ref import ref

ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("npz"); ap.add_argument("--units", nargs="+", required=True); a = ap.parse_args()
R = ref(a.tag); o = dict(np.load(a.npz)); ru, ou = list(R["units"]), list(o["units"])
fig, ax = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
ax[0].fill_between(R["t"], (R["w"].min(1) - 1) * 50e3, (R["w"].max(1) - 1) * 50e3, color="#bbb", label="PSCAD all units min..max")
for k, u in enumerate(a.units):
    c = plt.get_cmap("tab10")(k); i = ru.index(u); j = ou.index(u) if u in ou else None
    ax[0].plot(R["t"], (R["w"][:, i] - 1) * 50e3, color=c, lw=1.2, label=f"PSCAD {u}")
    ax[1].plot(R["t"], R["Q"][:, i], color=c, lw=1.2, label=f"PSCAD {u}")
    ax[2].plot(R["t"], R["P"][:, i], color=c, lw=1.2, label=f"PSCAD {u}")
    if j is not None:
        ax[1].plot(o["t"], o["Q"][:, j], color=c, lw=1.0, ls="--", label=f"RMS {u}")
        ax[2].plot(o["t"], o["P"][:, j], color=c, lw=1.0, ls="--", label=f"RMS {u}")
ax[0].set_ylabel("frequency deviation [mHz]"); ax[0].set_ylim(-200, 600)
ax[1].set_ylabel("Q [Mvar]"); ax[2].set_ylabel("P [MW]"); ax[2].set_xlabel("model time [s]")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=7, ncol=2)
ax[0].set_title(f"{a.tag}: unit drift vs RMS twin ({os.path.basename(a.npz)})")
out = os.path.join(HERE, "..", "pscad", "figs", f"drift_{a.tag}.png"); fig.tight_layout(); fig.savefig(out, dpi=100); print(os.path.abspath(out))
