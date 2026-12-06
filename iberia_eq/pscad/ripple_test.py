r"""Ripple test (S30 sec 32): does the 2 s voltage step in the south go with the 10-15 Hz RES-machine ripple?

usage: python iberia_eq\pscad\ripple_test.py v4b_settle rp_pod0_6s rp_ci05_6s rp_both_6s [--rms iberia_eq\rms\out_v4b.npz ...]
Per run and bus (SCE, WAN_TS, BAD_TS, GRA, NW): PMU |V| mean and p-p over 1.5-1.95 s (units still sources) and 4-6 s
(machines on), the step between them, and the Spanish 400 kV mean - load flow at 4-6 s. RMS runs (--rms, .npz of
rms_sim.py) give the ripple-free reference for the same windows. Figure figs/ripple_test.png: |V| of SCE and NW.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu

ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--rms", nargs="*", default=[]); a = ap.parse_args()
BUS = ["SCE", "WAN_TS", "BAD_TS", "GRA", "NW"]; W0, W1 = (1.5, 1.95), (4.0, 6.0)
fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
for tg in a.tags:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tg), "v2"); out = []
    for k, b in enumerate(BUS):
        r = pmu(t, *(c[f"V_{b}[{j}]"] for j in (1, 2, 3))); s0 = (r["t"] >= W0[0]) & (r["t"] < W0[1]); s1 = (r["t"] >= W1[0]) & (r["t"] < W1[1])
        out.append(f"{b} {r['V'][s0].mean():.1f}->{r['V'][s1].mean():.1f} ({r['V'][s1].mean() - r['V'][s0].mean():+.1f}) p-p {np.ptp(r['V'][s0]):.1f}->{np.ptp(r['V'][s1]):.1f}")
        if b in ("SCE", "NW"): ax[0 if b == "SCE" else 1].plot(r["t"], r["V"], lw=.8, label=tg)
    print(f"{tg:12s} " + " | ".join(out))
for f in a.rms:
    o = np.load(f); rb = [x.replace("-", "_").replace(" ", "_") for x in o["buses"]]; t = o["t"]; out = []
    for b in BUS:
        v = o["V"][:, rb.index(b)]; s0 = (t >= W0[0]) & (t < W0[1]); s1 = (t >= W1[0]) & (t < W1[1])
        out.append(f"{b} {v[s0].mean():.1f}->{v[s1].mean():.1f} ({v[s1].mean() - v[s0].mean():+.1f})")
        if b in ("SCE", "NW"): ax[0 if b == "SCE" else 1].plot(t, v, lw=1.5, ls="--", label="RMS " + os.path.basename(f))
    print(f"RMS {os.path.basename(f):12s} " + " | ".join(out))
for x_, b in zip(ax, ("SCE", "NW")):
    x_.set_ylabel(f"|V| {b} [kV] (PMU)"); x_.grid(alpha=.3); x_.axvline(2, c="grey", ls=":"); x_.legend(fontsize=8); x_.set_xlim(0.5, 6)
ax[0].set_title("ripple test: voltage step at the 2 s machine hand-over (PSCAD variants solid, RMS dashed)"); ax[1].set_xlabel("t [s]")
fig.tight_layout(); fp = os.path.join(HERE, "figs", "ripple_test.png"); fig.savefig(fp, dpi=110); print(fp)
