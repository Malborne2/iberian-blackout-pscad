r"""Figure for RUNLOG S34 sec 180: fixed twin captrip vs PSCAD, and the safe-threshold design in the twin.
usage: python iberia_eq\pscad\fig_captrip_twin.py <out.png>   (env PSCAD_RUNS)"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from legacy_out import load
from pmu import pmu
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
def ps(run, b):
    t, c = load(os.path.join(R, run), "v2"); p = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); return p["t"] - 12, p["V"]
D = lambda tag, v: np.load(os.path.join(HERE, "dumps", f"os_{tag}_{tag}{v}.npz"))
X = np.arange(76.1, 80.0, 0.02)
fig, ax = plt.subplots(3, 1, figsize=(11, 11))
ref = D("c30", "ref"); base = {b: ps("v42ukk3fc", b) for b in ("SCE", "BAD")}
for v, run, col in (("c113", "v46kk3fc", "C0"), ("c110", "v46c110kk3fc", "C2")):
    d = D("c30", v)
    for b, ls in (("SCE", "-"), ("BAD", "--")):
        tw = np.interp(X, d["t"][:len(d["mod_" + b])], d["mod_" + b]) - np.interp(X, ref["t"][:len(ref["mod_" + b])], ref["mod_" + b])
        pc = np.interp(X, *ps(run, b)) - np.interp(X, *base[b])
        ax[0].plot(X, pc, ls, color=col, lw=2, label=f"PSCAD {b} ctrip {v[1:]}"); ax[0].plot(X, tw, ls, color=col, lw=1, alpha=0.6, label=f"twin (fixed) {b}")
ax[0].set_title("Voltage change from the capacitor trip, r 76-80 (variant - same network without trip)"); ax[0].set_ylabel("kV"); ax[0].legend(fontsize=7, ncol=4); ax[0].grid(alpha=0.3)
for k, (bus, a) in enumerate((("MAD", ax[1]), ("WAN", ax[2]))):
    for v, col, lb in (("ref", "k", "v42 network, no trip"), ("c116", "C3", "ctrip 1.16 pu / 0.2 s"), ("c117", "C1", "ctrip 1.17 pu"), ("c116u", "C4", "ctrip 1.16 + UEL A"), ("u", "C5", "UEL A only")):
        d = D("c31", v); a.plot(d["t"][:len(d["mod_" + bus])], d["mod_" + bus], color=col, lw=1.3, label=lb)
    a.axhspan(456, 461, color="r", alpha=0.15, label="report plateau 456-461 kV"); a.axvline(78.31, color="grey", ls=":", label="first RES aggregate trip (v42u)")
    a.set_xlim(76, 84); a.set_ylim(340, 540); a.set_ylabel("kV"); a.set_title(f"twin (fixed captrip) {bus} 400 kV"); a.legend(fontsize=7, ncol=3); a.grid(alpha=0.3)
ax[2].set_xlabel("report time r [s]"); fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110); print(sys.argv[1])
