r"""Catalonia in / out of step after the continental separation (S31 sec 117): bus frequencies f(CAT) and f(MAD) (PMU, 3
cycles) of one stage-C run, and their difference. The report has one Iberian frequency until 12:33:24 (Fig 1-10): any
sustained f(CAT) - f(MAD) beat is a model loss of synchronism inside Iberia.

usage: python iberia_eq\pscad\cat_split_fig.py <run> [--t0 12] [--xlim 79 84.5]   -> figs/catsplit_<run>.png
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--xlim", type=float, nargs=2, default=[79.0, 84.5]); a = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.run), "v2")
F = {}
for b in ("CAT", "MAD"):
    q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); F[b] = (q["t"] - a.t0, q["f"])
r = F["MAD"][0]; fc = np.interp(r, *F["CAT"])
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
ax[0].plot(r, F["MAD"][1], color="#1f4e79", lw=1.4, label="Model: f(MAD) (Iberian core)")
ax[0].plot(r, fc, color="#c0392b", lw=1.2, label="Model: f(CAT) (Catalonia)")
ax[0].set_ylabel("frequency [Hz]"); ax[0].set_ylim(44, 52); ax[0].legend(loc="lower left", fontsize=9)
ax[1].plot(r, fc - F["MAD"][1], color="#c0392b", lw=1.2, label="Model: f(CAT) - f(MAD)")
ax[1].axhline(0, color="k", lw=0.8, label="Report: 0 (one Iberian frequency, Fig 1-10)")
ax[1].set_ylabel("f(CAT) - f(MAD) [Hz]"); ax[1].set_ylim(-3, 8); ax[1].legend(loc="upper left", fontsize=9)
for x in ax:
    x.grid(alpha=0.3)
    for tv, lb in ((80.25, "cont. angle 180 deg"), (81.40, "FR sep. (report)")): x.axvline(tv, color="grey", ls=":", lw=0.8)
ax[1].set_xlim(*a.xlim); ax[1].set_xlabel("report time [s after 12:32:00]")
ax[0].set_title(f"{a.run}: Catalonia against the Iberian core")
os.makedirs(os.path.join(HERE, "figs"), exist_ok=True); out = os.path.join(HERE, "figs", f"catsplit_{a.run}.png")
fig.tight_layout(); fig.savefig(out, dpi=110); print(out)
