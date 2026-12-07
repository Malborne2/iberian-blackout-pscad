r"""One offline variant against the report after r 76 (RUNLOG S32 sec 20, claude-mac): CAR proxy (0.9859 x WAN, offline_car.py)
vs Fig 3-7b as printed, the model 400 kV maximum vs the [FR] p.123 PMU maxima, MAD frequency vs Fig 1-10.

usage: python iberia_eq/pscad/offline_car_fig.py <dump.npz> --out <png> [--label text]
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from carmona_ref import fig37b, fig18
ap = argparse.ArgumentParser(); ap.add_argument("dump"); ap.add_argument("--out", required=True); ap.add_argument("--label", default="offline best"); A = ap.parse_args()
K = 409.36 / 415.23
d = np.load(A.dump); t = d["t"]; car = K * d["mod_WAN"]
V = np.vstack([d[k] for k in d.files if k.startswith("mod_")]); vmax = np.nanmax(V, axis=0)
R = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")))
ft = np.array([float(x["t_sim_s"]) for x in R if x["f_iberia_Hz"]]); fv = np.array([float(x["f_iberia_Hz"]) for x in R if x["f_iberia_Hz"]])
t7, v7 = fig37b(); t8, v8 = fig18()
fig, ax = plt.subplots(2, 1, figsize=(12, 9), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
ax[0].plot(t7, v7, color="#c0392b", lw=2.4, label="Report: Fig 3-7b as printed (Carmona level)")
ax[0].plot(t8[t8 >= 76], v8[t8 >= 76], color="#e67e22", lw=1.6, label="Report: Fig 1-8 (ends r 78.8)")
ax[0].plot([77, 78], [442.5, 451.4], "k*", ms=12, label="[FR] p.123 PMU network maxima")
ax[0].plot(t, car, color="#2471a3", lw=1.6, label=f"Offline {A.label}: CAR proxy = 0.9859 x WAN")
ax[0].plot(t, vmax, color="#2471a3", lw=0.8, ls=":", label="Offline: 400 kV maximum over the dumped buses")
ax[0].set_ylim(380, 580); ax[0].set_ylabel("kV"); ax[0].set_title("After r 76: offline model (fullnet_swing, D 50, xd 0.45) vs report")
ax[1].plot(ft, fv, color="#c0392b", lw=2.2, label="Report: Iberian frequency (Fig 1-10)")
ax[1].plot(d["f_t"], d["f_mad"], color="#2471a3", lw=1.4, label="Offline: MAD frequency")
for lv, rt in ((49.5, 80.18), (49.0, 80.60), (48.0, 82.04)): ax[1].plot(rt, lv, "kx", ms=9)
ax[1].set_ylim(45, 50.5); ax[1].set_ylabel("Hz"); ax[1].set_xlabel("r [s after 12:32:00]")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=8, loc="upper left"); x.set_xlim(76, 83.8)
fig.tight_layout(); fig.savefig(A.out, dpi=105); print(A.out)
