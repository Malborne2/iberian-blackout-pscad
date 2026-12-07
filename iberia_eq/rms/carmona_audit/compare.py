r"""Carmona voltage audit, step 2 of 2 (RUNLOG S32 sec 18, agent claude-mac): compare every Carmona-related trace of [FR].

usage: python iberia_eq/rms/carmona_audit/compare.py <traces.json> <fig3-6.png> <out.png>
Inputs from step 1 (extract.py, run where pymupdf is installed): traces.json (vector traces of Figs 1-8, 1-10 V and f, 3-7a,
3-7b, 4-78 with axis fits from the tick labels) and fig3-6.png (the native raster of Fig 3-6, p.128). Prints the offsets,
writes the comparison figure and <out>.npz (clean traces, Fig 3-6 upper envelope).
"""
import json, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
R = {k: (np.array(v[0]), np.array(v[1])) for k, v in json.load(open(sys.argv[1])).items()}
def clean(k, vlo, vhi, tlo=-1e9, thi=1e9, floor=None):
    t, v = R[k]; m = (v > vlo + 0.05) & (v < vhi - 0.05) & (t > tlo) & (t < thi)
    if floor: m &= ~((t > floor[0]) & (v < floor[1]))           # dashed event markers drawn in the trace colour
    t, v = t[m], v[m]; o = np.argsort(t); return t[o], v[o]
F18 = clean("F18", 405, 445, 0.3, 78.85, floor=(70, 425))
_m = np.array([abs(F18[1][i] - np.median(F18[1][max(0, i - 6):i + 7])) < 2.5 for i in range(len(F18[1]))]); F18 = (F18[0][_m], F18[1][_m])   # dashes
F110 = clean("F110", 330, 500, 50.0, 84)
F37a = clean("F37a", 405, 450, -0.1, 79.6); F37b = clean("F37b", 410, 460, 70, 85.4); F478 = clean("F478", 400, 450, -121, 80)
im = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int)   # Fig 3-6 raster: frame rows 25 / 533 = 460 / 400 kV,
y0, y1 = 25, 533; vy = lambda y: 460.0 - (y - y0) * 60.0 / (y1 - y0)  # grid columns 140 ... 1026.5 = 12:32:52 ... 12:33:16
tx = lambda x: 52.0 + (x - 140.0) * 4.0 / ((1026.5 - 140.0) / 6)
sat = im.max(axis=2) - im.min(axis=2); reddish = (im[..., 0] - np.maximum(im[..., 1], im[..., 2]) > 50)
ET, EV = [], []
for x in range(70, 1320):
    col = [y for y in range(28, 531) if sat[y, x] > 60 and not (229 <= y <= 244 and reddish[y, x]) and not (x < 430 and y < 80)]
    if col: ET.append(tx(x)); EV.append(vy(col[0] + 1))
ET, EV = np.array(ET), np.array(EV); EV = np.array([np.median(EV[max(0, i - 3):i + 4]) for i in range(len(EV))])   # despike
at = lambda tr, x: np.interp(x, *tr)
xs = np.arange(50.5, 76.3, 0.1)
print(f"Fig 1-10 - Fig 1-8, r 50.5-76.3: {np.mean(at(F110, xs) - at(F18, xs)):+.2f} kV (sd {np.std(at(F110, xs) - at(F18, xs)):.2f})")
for nm, tr in (("Fig 3-7a", F37a), ("Fig 4-78", F478)):
    x2 = np.arange(0.5, 76.3, 0.1); print(f"{nm} - Fig 1-8, r 0.5-76.3: {np.mean(at(tr, x2) - at(F18, x2)):+.2f} kV (sd {np.std(at(tr, x2) - at(F18, x2)):.2f})")
x3 = np.arange(52.5, 76.3, 0.1); print(f"Fig 3-6 upper envelope - Fig 1-10, r 52.5-76.3: {np.mean(at((ET, EV), x3) - at(F110, x3)):+.2f} kV (sd {np.std(at((ET, EV), x3) - at(F110, x3)):.2f})")
fig, ax = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={"height_ratios": [1.15, 1]})
for a, (x0, x1, lo, hi) in zip(ax, ((-10, 84, 404, 462), (49, 80, 415, 462))):
    a.plot(*F18, color="#e67e22", lw=1.6, label="Fig 1-8 Carmona (REE, vector; ends r 78.8)")
    a.plot(*F478, color="#7f8c8d", lw=1.4, label="Fig 4-78 Carmona (REE, 10 s)")
    a.plot(*F37a, color="#2471a3", lw=1.2, ls="--", label='Fig 3-7a "400 kV maximum"')
    a.plot(*F37b, color="#1a5276", lw=1.6, ls=":", label='Fig 3-7b "400 kV maximum" (zoom)')
    a.plot(*F110, color="#c0392b", lw=2.0, label="Fig 1-10 Carmona (source not stated)")
    a.plot(F110[0], F110[1] - 5.81, color="#c0392b", lw=1.0, ls="--", alpha=0.7, label="Fig 1-10 - 5.81 kV")
    a.plot(ET, EV, color="#8e44ad", lw=1.0, alpha=0.8, label="Fig 3-6: highest of all 400 kV traces (raster)")
    a.plot([0], [409.1], "k*", ms=12, label="Footnote 72 (p.224): 409.1 kV at 12:32:00")
    a.plot([0], [409], "gs", ms=9, mfc="none", mew=2, label="Fig 2-4 SCADA (p.37): CARMONA 409 at 12:32:00")
    a.set_xlim(x0, x1); a.set_ylim(lo, hi); a.grid(alpha=0.3); a.set_ylabel("kV")
ax[0].set_title("Every Carmona-related 400 kV voltage in the ENTSO-E final report (r = s after 12:32:00)", loc="left")
ax[1].set_title("Zoom r 49-80: Fig 1-10 = the REE series + 5.8 kV (same shape); Fig 3-6's top trace = Fig 1-10", loc="left")
ax[0].legend(fontsize=8, loc="upper left"); ax[1].set_xlabel("r [s after 12:32:00]"); fig.tight_layout(); fig.savefig(sys.argv[3], dpi=100)
np.savez(sys.argv[3].replace(".png", ".npz"), **{f"{k}_t": v[0] for k, v in dict(F18=F18, F110=F110, F37a=F37a, F37b=F37b, F478=F478, F36max=(ET, EV)).items()},
         **{f"{k}_v": v[1] for k, v in dict(F18=F18, F110=F110, F37a=F37a, F37b=F37b, F478=F478, F36max=(ET, EV)).items()})
print(sys.argv[3])
