r"""Figure: zone voltages and tie flow of PSCAD runs against twin replays with the same settings, report time 40-78 s
(S31 sec 61). usage: python iberia_eq\rms\drift_cmp_fig.py <pscad tag>=<twin tag> ...   -> pscad/figs/drift_cmp.png"""
import os, sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "pscad"))
from legacy_out import load
from pmu import pmu
fig, ax = plt.subplots(4, 1, figsize=(12, 12), sharex=True); cols = plt.cm.tab10(np.arange(10))
for j, pr in enumerate(sys.argv[1:]):
    ps, tw = pr.split("="); t, c = load(os.path.join(r"C:\PSCAD_work\v2_runs", ps), "v2"); r = (t - 12) * 5; s = (r > 38) & (r < 78)
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tw}.npz"), allow_pickle=True); rr = (d["t"] - 12) * 5; st = (rr > 38) & (rr < 78); bl = [str(b) for b in d["buses"]]
    for x, b in zip(ax[:3], ("BAD_TS", "SCE", "GRA")):
        q = pmu(t[s], c[f"V_{b}[1]"][s], c[f"V_{b}[2]"][s], c[f"V_{b}[3]"][s], cycles=3)
        x.plot((q["t"] - 12) * 5, q["V"], color=cols[j], lw=1.3, label=f"PSCAD {ps}"); x.plot(rr[st], d["V"][st, bl.index(b.replace("_", "-"))], color=cols[j], ls="--", lw=1.1, label=f"twin {tw}")
        x.set_ylabel(f"{b} [kV]")
    ax[3].plot(r[s], c["PFR"][s], color=cols[j], lw=1.0, label=f"PSCAD {ps}"); ax[3].plot(rr[st], d["Ptie"][st], color=cols[j], ls="--", lw=1.0, label=f"twin {tw}")
ax[3].set_ylabel("AC tie [MW]"); ax[3].set_xlabel("report time [s]")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=7); x.axvline(57.22, color="#999", lw=0.6, ls=":")
out = os.path.join(HERE, "..", "pscad", "figs", os.environ.get("DRIFT_OUT", "drift_cmp") + ".png"); fig.tight_layout(); fig.savefig(out, dpi=90); print(out)
