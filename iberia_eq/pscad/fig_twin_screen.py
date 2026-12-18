r"""Twin screen figure: MAD / WAN 400 kV and Iberian frequency of os_screen variants against the report (RUNLOG S34 sec 184).
usage: python iberia_eq\pscad\fig_twin_screen.py <out.png> <tag> <variant>=<label> [..]"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); out, tag = sys.argv[1], sys.argv[2]
fig, ax = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
for i, kv in enumerate(sys.argv[3:]):
    v, lb = kv.split("=", 1); d = np.load(os.path.join(HERE, "dumps", f"os_{tag}_{tag}{v}.npz")); t = d["t"]
    for a, k in zip(ax, ("mod_MAD", "mod_WAN", "mod_fIb")):
        a.plot(t[:len(d[k])], d[k], lw=1.6 if i == 0 else 1.1, color="k" if i == 0 else f"C{i}", label=lb)
    if i == 0: ax[2].plot(t[:len(d["mod_recFIb"])], d["mod_recFIb"], color="grey", ls=":", label="PSCAD record (best run)")
for a, ttl in zip(ax[:2], ("Madrid 400 kV (twin)", "WAN 400 kV (twin)")):
    a.axhspan(456, 461, color="r", alpha=0.15, label="report plateau 456-461 kV"); a.set_ylim(340, 540); a.set_ylabel("kV"); a.set_title(ttl)
ax[2].set_ylim(46.5, 50.2); ax[2].set_ylabel("Hz"); ax[2].set_title("Iberian frequency (twin)")
for x, lb in ((80.18, "report f<49.5"), (80.6, "f<49"), (82.04, "f<48")): ax[2].axvline(x, color="r", ls=":", lw=0.8)
for a in ax: a.grid(alpha=0.3); a.legend(fontsize=7, ncol=3)
ax[2].set_xlim(76, 84); ax[2].set_xlabel("report time r [s]"); fig.suptitle(f"twin screen {tag}"); fig.tight_layout(); fig.savefig(out, dpi=110); print(out)
