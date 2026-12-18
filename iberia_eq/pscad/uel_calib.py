r"""Twin lever-response calibration against PSCAD pairs (RUNLOG S34 sec 157): for each twin screen tag, the change of the twin's
MAD / WAN trace (variant - ref) against the PSCAD change (record variant - v38gk3ec), r 80.5-84; RMS error and mean ratio.
usage: python iberia_eq\pscad\uel_calib.py <screen tag> [<tag> ..]   (env CAL_PAIRS=<variant>=<run>,.. for other pairs; default pairs: A -> v38guAk3ec, T -> v38guTk3ec; twin WAN ~ PSCAD WAN)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
def ps(run, b):
    t, c = load(os.path.join(R, run), "v2"); p = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); return p["t"] - 12.0, p["V"]
PAIR = dict(x.split("=") for x in os.environ["CAL_PAIRS"].split(",")) if os.environ.get("CAL_PAIRS") else {"A": "v38guAk3ec", "T": "v38guTk3ec"}   # sec 173: CAL_PAIRS="E=v43kk3fc,.."
tt = np.arange(float(os.environ.get("CAL_R0", 81.0)), float(os.environ.get("CAL_R1", 83.0)), 0.02)   # sec 157: default r 81-83 (PSCAD collapse timing after 83 differs)
base = {b: ps(os.environ.get("CAL_BASE", "v38gk3ec"), b) for b in ("MAD", "WAN")}   # sec 177: CAL_BASE = PSCAD reference record of the pairs
for tag in sys.argv[1:]:
    ref = np.load(os.path.join(HERE, "dumps", f"os_{tag}_{tag}{os.environ.get('CAL_REFV', 'ref')}.npz"))   # sec 173: CAL_REFV = the screen variant used as reference
    for v, run in PAIR.items():
        f_ = os.path.join(HERE, "dumps", f"os_{tag}_{tag}{v}.npz")
        if not os.path.exists(f_): continue
        d = np.load(f_); out = []
        for b in ("MAD", "WAN"):
            tw = np.interp(tt, d["t"][:len(d["mod_" + b])], d["mod_" + b]) - np.interp(tt, ref["t"][:len(ref["mod_" + b])], ref["mod_" + b])
            pr = ps(run, b); pc = np.interp(tt, pr[0], pr[1]) - np.interp(tt, base[b][0], base[b][1])
            out.append(f"{b}: twin d {tw.mean():+6.1f} PSCAD d {pc.mean():+6.1f} kV (mean), rms err {np.sqrt(np.mean((tw - pc) ** 2)):5.1f}")
        print(f"{tag:6s} {v}: " + " | ".join(out))
