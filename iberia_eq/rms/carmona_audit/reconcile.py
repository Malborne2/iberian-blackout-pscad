r"""Carmona voltage reconciliation, step 3 (RUNLOG S32 sec 18, agent claude-mac): every report figure that shows Carmona 400 kV.

usage: python iberia_eq/rms/carmona_audit/reconcile.py <dir of this script> <out.png>
Inputs (all in this folder): traces_clean.npz (compare.py: Figs 1-8, 1-10, 3-7a, 3-7b, 4-78), fig4-99.png (native raster of
Fig 4-99 p.305, "15037 (CARMONA)" PMU vs DynaFlow, matplotlib, 591x443). Anchors that need no digitising:
  Fig 3-27 / 3-28 (p.149) PMU cursor read-outs "1:CARMONA": 12:33:04.66 425.50958, 12:33:16.42 427.5915, 12:33:17.52 432.01813 kV
  footnote 72 (p.224) and Fig 2-4 SCADA: 409.1 kV at 12:32:00.
Prints every figure's offset against the anchors and against each other; writes the reconciliation figure and <out>.npz.
"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
D = sys.argv[1]; OUT = sys.argv[2]
d = np.load(os.path.join(D, "traces_clean.npz"))
def tr(k):
    t, v = d[k + "_t"], d[k + "_v"]; o = np.argsort(t); return t[o], v[o]
T = {k: tr(k) for k in ("F18", "F110", "F37a", "F37b", "F478")}
def clip(k, hi, floor=None):                         # extraction leftovers: event-marker dashes in the trace colour, data tails
    t, v = T[k]; m = t <= hi
    if floor: m &= ~((t > floor[0]) & (v < floor[1]))
    T[k] = (t[m], v[m])
clip("F18", 78.85, (77.9, 433)); clip("F37a", 79.6); clip("F37b", 83.7); clip("F478", 79.0)
# Fig 4-99: blue PMU trace (#1f77b4); grid columns 86 + 52.31 px per minute from 12:25:00, row 356 = 390 kV, 38.43 px / 10 kV
a = np.asarray(Image.open(os.path.join(D, "fig4-99.png")).convert("RGB")).astype(int)
blue = (abs(a[..., 0] - 31) < 45) & (abs(a[..., 1] - 119) < 45) & (abs(a[..., 2] - 180) < 45); blue[:70] = False
R = lambda x: (x - 86) / 52.31 * 60 - 420; V = lambda y: 390 + (356 - y) * 10 / 38.43
xs, med, mx = [], [], []
for x in range(80, 575):
    ys = np.where(blue[:, x])[0]
    if len(ys): xs.append(R(x)); med.append(V(np.median(ys))); mx.append(V(ys.min()))
T["F499"] = (np.array(xs), np.array(med)); F499max = (np.array(xs), np.array(mx))
ANC = [(64.66, 425.50958), (76.42, 427.5915), (77.52, 432.01813)]           # Fig 3-27 / 3-28 cursor values
at = lambda k, r: float(np.interp(r, *T[k])) if T[k][0][0] <= r <= T[k][0][-1] else np.nan
NAME = {"F18": "Fig 1-8", "F110": "Fig 1-10", "F37a": "Fig 3-7a", "F37b": "Fig 3-7b", "F478": "Fig 4-78", "F499": "Fig 4-99 PMU"}
print("figure        span (r)       PMU read-outs (fig - PMU, kV)          r=0 (SCADA 409.1)")
for k in NAME:
    t = T[k][0]
    print(f"{NAME[k]:13s} {t[0]:6.1f}..{t[-1]:5.1f}   " + "  ".join(f"{r}:{at(k, r) - v:+5.1f}" for r, v in ANC) + f"     {at(k, 0.0):6.1f}")
def diff(k, ref, lo, hi):
    x = np.arange(max(lo, T[k][0][0], T[ref][0][0]), min(hi, T[k][0][-1], T[ref][0][-1]), 0.1)
    dd = np.interp(x, *T[k]) - np.interp(x, *T[ref]); return dd.mean(), dd.std(), x[0], x[-1]
print("pairwise vs Fig 1-8, before the cascade (r < 76.3):")
for k in ("F110", "F37a", "F478", "F499"): m, s, x0, x1 = diff(k, "F18", -200, 76.3); print(f"  {NAME[k]:13s} {m:+5.2f} kV (sd {s:.2f}, r {x0:.1f}..{x1:.1f})")
print("during the cascade (r 76.3-78.8), vs Fig 1-8:")
for k in ("F110", "F37a", "F37b"): m, s, x0, x1 = diff(k, "F18", 76.3, 78.8); print(f"  {NAME[k]:13s} {m:+5.2f} kV (sd {s:.2f})")
m, s, *_ = diff("F37b", "F37a", 70, 79.6); print(f"Fig 3-7b - Fig 3-7a (overlap r 70-79.6): {m:+.2f} kV (sd {s:.2f})")
m, s, *_ = diff("F37b", "F110", 78.8, 83.6); print(f"Fig 3-7b - Fig 1-10 after Fig 1-8 ends (r 78.8-83.6): {m:+.2f} kV (sd {s:.2f})")
np.savez(OUT.replace(".png", ".npz"), **{k + "_t": v[0] for k, v in T.items()}, **{k + "_v": v[1] for k, v in T.items()},
         F499max_v=F499max[1], anchors=np.array(ANC))
C = {"F18": "#e67e22", "F110": "#c0392b", "F37a": "#2471a3", "F37b": "#1abc9c", "F478": "#7f8c8d", "F499": "#8e44ad"}
L = {"F18": "Fig 1-8 Carmona (REE, vector, ends r 78.8)", "F110": "Fig 1-10 Carmona (as printed, +5.7 kV)",
     "F37a": 'Fig 3-7a "400 kV max." (r 0-79.6)', "F37b": 'Fig 3-7b "400 kV max." (r 70-85.4)',
     "F478": "Fig 4-78 Carmona (REE, 10 s)", "F499": "Fig 4-99 Carmona PMU (raster, ~1.1 s/px)"}
fig, ax = plt.subplots(3, 1, figsize=(13, 13), gridspec_kw={"height_ratios": [1.1, 1, 0.8]})
for a_, (x0, x1, lo, hi) in zip(ax[:2], ((-125, 86, 398, 465), (60, 86, 418, 465))):
    for k in ("F478", "F499", "F110", "F18", "F37a", "F37b"):
        a_.plot(*T[k], color=C[k], lw=1.1 if k in ("F499", "F478") else 1.5, ls="--" if k == "F37a" else "-", label=L[k], zorder=3)
    a_.scatter([r for r, _ in ANC], [v for _, v in ANC], marker="*", s=180, c="k", zorder=5, label="Fig 3-27/3-28 PMU read-outs (printed)")
    a_.scatter([0], [409.1], marker="D", s=60, c="k", zorder=5, label="SCADA / footnote 72: 409.1 kV at 12:32:00")
    a_.set_xlim(x0, x1); a_.set_ylim(lo, hi); a_.grid(alpha=.3); a_.set_ylabel("kV")
ax[0].set_title("Every Carmona 400 kV voltage in the ENTSO-E final report (r = s after 12:32:00)"); ax[0].legend(fontsize=8, loc="upper left", ncol=2)
ax[1].set_title("Cascade and collapse window")
x = np.arange(-120, 85.4, 0.1)
for k in ("F110", "F37a", "F37b", "F478", "F499"):
    m = (x >= max(T[k][0][0], T["F18"][0][0])) & (x <= min(T[k][0][-1], T["F18"][0][-1]))
    ax[2].plot(x[m], np.interp(x[m], *T[k]) - np.interp(x[m], *T["F18"]), color=C[k], lw=1.2, label=NAME[k] + " - Fig 1-8")
ax[2].scatter([r for r, _ in ANC], [np.interp(r, *T["F18"]) - v for r, v in ANC], marker="*", s=160, c="k", zorder=5, label="Fig 1-8 - PMU read-out")
ax[2].axhline(0, color="k", lw=.6); ax[2].set_xlim(-125, 80); ax[2].set_ylim(-4, 9); ax[2].grid(alpha=.3)
ax[2].set_ylabel("difference to Fig 1-8 [kV]"); ax[2].set_xlabel("r [s after 12:32:00]"); ax[2].legend(fontsize=8, ncol=3, loc="upper left")
fig.tight_layout(); fig.savefig(OUT, dpi=110); print("wrote", OUT)
