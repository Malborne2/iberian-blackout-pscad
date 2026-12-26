r"""Marks the swapped legend of [FR] Fig 4-91 (p.300) beside Fig 4-93 (p.301), which names the same measured curve correctly.
usage: python iberia_eq/pscad/fig_legend_swap.py --pdf "<Final Report pdf>" --out DIR     (reads page pictures only; output is for checking, not for publication)
"""
import argparse, os
import pymupdf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Rectangle
ap = argparse.ArgumentParser(); ap.add_argument("--pdf", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
d = pymupdf.open(a.pdf); Z = 3; TOP = {300: (95, 312), 301: (258, 474)}
fig, ax = plt.subplots(2, 1, figsize=(10, 11.5))
for x, n, title in ((ax[0], 300, "Final Report p. 300, Fig. 4-91: the two names are swapped"), (ax[1], 301, "Final Report p. 301, Fig. 4-93: same curves, names correct")):
    p = d[n - 1]; y0, y1 = TOP[n]; c = pymupdf.Rect(90, y0, 505, y1); m = p.get_pixmap(matrix=pymupdf.Matrix(Z, Z), clip=c)
    x.imshow(np.frombuffer(m.samples, np.uint8).reshape(m.height, m.width, m.n)[:, :, :3], extent=(c.x0, c.x1, c.y1, c.y0)); x.axis("off"); x.set_title(title, fontsize=12, loc="left", weight="bold")
    W = [w for w in p.get_text("words") if y0 < w[1] < y1]; lab = {w[4]: w for w in W}
    t = {w[4]: (w[0] + w[2]) / 2 for w in W if w[4].startswith("33:")}; k = list(t); gx = lambda s: t["33:17.568"] + (s - 77.568) * (t["33:22.752"] - t["33:17.568"]) / 5.184
    yv = {w[4]: (w[1] + w[3]) / 2 for w in W if w[4] in ("4,000", "–4,000")}; gy = lambda v: yv["4,000"] + (4000 - v) * (yv["–4,000"] - yv["4,000"]) / 8000
    names = [w for w in W if w[4] in (("Simulation", "PMUs") if n == 300 else ("Base", "PMUs"))]
    for w in names: x.add_patch(Rectangle((w[0] - 13, w[1] - 3), w[2] - w[0] + (15 if w[4] != "Base" else 32), w[3] - w[1] + 6, fill=False, ec="red" if n == 300 else "green", lw=2.2))
    A = dict(arrowstyle="->", color="red", lw=1.5); L = dict(fontsize=9, color="red", weight="bold", ha="left")
    x.annotate("1  Peak about 5,600 MW.\n   Measured value in the Spanish\n   report, p. 105: 5,587 MW", (gx(80.50), gy(5600)), (gx(78.0), gy(4700)), arrowprops=A, va="center", **L)
    x.annotate("2  Lowest about -3,800 MW.\n   Measured: -3,807 MW", (gx(79.62), gy(-3750)), (gx(77.0), gy(-4900)), arrowprops=A, va="center", **L)
    v = gx(81.407); x.plot([v, v], [gy(6000), gy(-6000)], c="red", ls=":", lw=1.4); x.text(v + 4, gy(-3600), "3  Real opening of the line,\n   81.407 s (Table 3-1)", va="center", **L)
    if n == 300: w = names[0]; x.text(w[2] + 95, (w[1] + w[3]) / 2, "names swapped here", fontsize=10, color="red", weight="bold", va="center")
fig.tight_layout(); fig.savefig(os.path.join(a.out, "legend_swap.png"), dpi=120)
