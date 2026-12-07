r"""Twin Carmona bus CAR against Fig 1-8 as printed (RUNLOG S32 sec 20, claude-mac).

usage: python iberia_eq/rms/car_fig.py <tag> [<tag> ...] --out <png> [--labels a,b] [--wan]
Reads sweep/cal_<tag>.npz. Panel 1: Fig 1-8 (r 0-78.8) and the printed Carmona PMU values (Figs 3-27 / 3-28) against each
run's CAR (and WAN with --wan). Panel 2: CAR - Fig 1-8. Panel 3: r 70-80.2 (the twin's scope) with Fig 3-7b as printed.
Prints per run: mean / RMS of CAR - Fig 1-8 over r 0-30, 30-57, 57-76, 76-78.8 and 0-76.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from carmona_ref import fig18, fig37b
ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--labels"); ap.add_argument("--wan", action="store_true")
ap.add_argument("--sweep", default=os.path.join(H, "sweep")); a = ap.parse_args()
t8, v8 = fig18(); t7, v7 = fig37b(); ANC = [(64.66, 425.51), (76.42, 427.59), (77.52, 432.02)]
labels = a.labels.split(",") if a.labels else a.tags
CM = ["#2471a3", "#27ae60", "#8e44ad", "#d68910", "#17a589", "#7f8c8d"]
fig, ax = plt.subplots(3, 1, figsize=(12, 13), gridspec_kw={"height_ratios": [1.2, 0.8, 1]})
ax[0].plot(t8, v8, color="#c0392b", lw=2.4, label="Report: Carmona 400 kV (Fig 1-8, as printed)")
ax[0].plot(*zip(*ANC), "k*", ms=11, label="[FR] Fig 3-27/3-28 Carmona PMU (printed values)")
ax[2].plot(t7, v7, color="#c0392b", lw=2.4, label="Report: Fig 3-7b as printed (Carmona level)")
ax[2].plot(t8, v8, color="#e67e22", lw=1.6, label="Report: Fig 1-8")
W = ((0, 30), (30, 57), (57, 76), (76, 78.8), (0, 76))
for k, (tg, lb) in enumerate(zip(a.tags, labels)):
    d = np.load(os.path.join(a.sweep, f"cal_{tg}.npz"), allow_pickle=True); r = d["t"] - 12; b = list(d["buses"])
    V = d["V"] * (400 if d["V"].max() < 5 else 1); c = CM[k % len(CM)]
    ok = np.isfinite(V).all(1) & (np.abs(V).max(1) < 700); r, V = r[ok], V[ok]
    car = V[:, b.index("CAR")] if "CAR" in b else V[:, b.index("WAN")]
    ax[0].plot(r[r <= 78.8], car[r <= 78.8], color=c, lw=1.4, label=f"Twin {lb}: {'CAR' if 'CAR' in b else 'WAN (no CAR bus)'}")
    if a.wan and "CAR" in b: ax[0].plot(r[r <= 78.8], V[r <= 78.8, b.index("WAN")], color=c, lw=0.8, ls=":", label=f"Twin {lb}: WAN")
    e = np.where(t8 <= r[-1], np.interp(t8, r, car) - v8, np.nan)   # no extrapolation past the run's end
    ax[1].plot(t8, e, color=c, lw=1.2, label=lb)
    ax[2].plot(r[r >= 70], car[r >= 70], color=c, lw=1.4, label=f"Twin {lb}: CAR")
    st = []
    for a_, b_ in W:
        m = (t8 >= a_) & (t8 < b_) & np.isfinite(e)
        st.append(f"r {a_:g}-{b_:g}: {e[m].mean():+5.2f} / {np.sqrt((e[m] ** 2).mean()):4.2f}" if m.any() else f"r {a_:g}-{b_:g}: (not run)")
    print(f"{tg}: CAR - Fig 1-8 mean / RMS [kV]  " + "   ".join(st))
ax[0].set_xlim(-2, 80); ax[0].set_ylim(402, 450); ax[0].set_ylabel("kV"); ax[0].set_title("Carmona 400 kV: twin CAR bus vs Fig 1-8 (r = s after 12:32:00)")
ax[1].axhline(0, color="k", lw=0.6); ax[1].set_xlim(-2, 80); ax[1].set_ylim(-8, 8); ax[1].set_ylabel("CAR - Fig 1-8 [kV]")
ax[2].set_xlim(70, 80.5); ax[2].set_ylim(415, 470); ax[2].set_ylabel("kV"); ax[2].set_xlabel("r [s after 12:32:00]"); ax[2].set_title("Cascade window (twin scope to r 80.2)")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=8, loc="upper left")
fig.tight_layout(); fig.savefig(a.out, dpi=105); print(a.out)
