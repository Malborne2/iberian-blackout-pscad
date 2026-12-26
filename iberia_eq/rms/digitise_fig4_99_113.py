r"""Curves of [FR] Figs 4-99 to 4-113 (p.305-310): the expert panel's quasi-static voltage study (DynaFlow), 12:25-12:34. The figures are pictures.

usage: python iberia_eq/rms/digitise_fig4_99_113.py --pdf "<Final Report pdf>" [--check DIR]   -> data/targets_fig4-99_113.csv
Axis calibration: least-squares fit of the grey grid lines (pixel centres) to the tick values. Curve: per pixel column the mean height of the
pixels of the curve's colour; a steep column (> 6 px) gives its top and bottom in the direction of travel. t_sim_s = s after 12:32:00.
Resolution: 1 pixel = about 1 s and 0.25 kV (voltage) or 15-25 MW. The orange curve is drawn over the blue one: gaps in blue are real gaps.
"""
import argparse, csv, io, os
import numpy as np, pymupdf
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..")
ap = argparse.ArgumentParser(); ap.add_argument("--pdf", required=True); ap.add_argument("--check", default=""); a = ap.parse_args()
KV, FR = list(range(460, 389, -10)), [4000, 2000, 0, -2000, -4000]
# figure: (image number in the PDF, y ticks from top to bottom, quantity, case)
F = {"4-99": (5903, KV, "V Carmona kV", "base"), "4-100": (5904, FR, "P Spain-France MW", "base"), "4-101": (5906, list(range(3000, -501, -500)), "P Spain-Portugal MW", "base"),
     "4-102": (5905, [800, 600, 400, 200, 0], "P Spain-Morocco MW", "base"), "4-103": (5913, KV, "V Carmona kV", "Morocco exchange fixed"), "4-104": (5914, FR, "P Spain-France MW", "Morocco exchange fixed"),
     "4-105": (5924, KV, "V Carmona kV", "Portugal exchange fixed"), "4-106": (5925, FR, "P Spain-France MW", "Portugal exchange fixed"), "4-107": (5934, KV, "V Carmona kV", "TSO-DSO exchange fixed"),
     "4-108": (5935, [1000, 0, -1000, -2000, -3000, -4000], "P Spain-France MW", "TSO-DSO exchange fixed"), "4-109": (5936, KV, "V Carmona kV", "small PV and wind fixed"), "4-110": (5937, FR, "P Spain-France MW", "small PV and wind fixed"),
     "4-111": (5946, [400, 300, 200, 100, 0], "V Carmona kV", "400 kV lines not closed"), "4-112": (5947, KV, "V Carmona kV", "more generator margin"), "4-113": (5952, KV, "V Carmona kV", "150 Mvar reactor Caparacena")}
doc = pymupdf.open(a.pdf); near = lambda I, c, tol: (np.abs(I.astype(int) - np.array(c)).max(2) <= tol)
def centres(D):                                                  # darkness per line (median over the figure) -> darkness-weighted centres of the grid lines
    i = np.flatnonzero(D > 8); g = np.split(i, np.flatnonzero(np.diff(i) > 1) + 1); return [float((x * D[x]).sum() / D[x].sum()) for x in g if len(x) and D[x].sum() > 40 and 1 < x.mean() < len(D) - 2]
rows = []
for fig, (xref, yt, q, case) in F.items():
    I = np.array(Image.open(io.BytesIO(doc.extract_image(xref)["image"])).convert("RGB")); h, w, _ = I.shape
    dark = I.max(2) < 120; fx = [i for i in range(w) if dark[:, i].mean() > .5]; fy = [i for i in range(h) if dark[i].mean() > .5]
    x0, x1, y0, y1 = min(fx), max(fx), min(fy), max(fy); B = I[y0 + 2:y1 - 1, x0 + 2:x1 - 1]
    K = np.where(np.ptp(B.astype(int), axis=2) < 20, 255.0 - B.mean(2), 0); gx, gy = centres(np.median(K, 0)), centres(np.median(K, 1))
    if yt[-1] == 390: yt = yt[:-1]                               # the 390 kV tick is the frame itself
    if len(gx) != 10 or len(gy) != len(yt): raise SystemExit(f"{fig}: {len(gx)} x lines, {len(gy)} y lines for {len(yt)} ticks: {gx} {gy} {B.shape}")
    kx, ky = np.polyfit(gx, np.arange(10) * 60 - 420, 1), np.polyfit(gy, yt, 1); e = max(abs(np.polyval(kx, gx) - (np.arange(10) * 60 - 420)).max() / 60, abs(np.polyval(ky, gy) - yt).max() / abs(yt[0] - yt[1]))
    for name, col in (("measured", (31, 119, 180)), ("report model", (255, 127, 14))):
        m = near(B, col, 60); last = None; n = 0
        for i in range(m.shape[1]):
            j = np.flatnonzero(m[:, i])
            if not len(j): continue
            ys = [j.mean()] if np.ptp(j) <= 6 else ([j.min() + 1, j.max() - 1] if last is None or abs(j.min() - last) < abs(j.max() - last) else [j.max() - 1, j.min() + 1]); last = ys[-1]
            for y in ys: rows.append((fig, case, q, name, round(float(np.polyval(kx, i)), 2), round(float(np.polyval(ky, y)), 2))); n += 1
        print(f"Fig {fig:6s} {name:13s} {n:4d} points, 1 px = {kx[0]:.2f} s, {-ky[0]:.2f}; axis fit error {e * 100:.1f} % of a tick")
with open(os.path.join(ROOT, "data", "targets_fig4-99_113.csv"), "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([("fig", "case", "quantity", "curve", "t_sim_s", "value")] + rows)
if a.check:                                                       # redraw next to the original
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fg, ax = plt.subplots(3, 5, figsize=(22, 11))
    for x, fig in zip(ax.flat, F):
        for nm, c in (("measured", "#1f77b4"), ("report model", "#ff7f0e")): z = [r for r in rows if r[0] == fig and r[3] == nm]; x.plot([r[4] for r in z], [r[5] for r in z], c=c, lw=1)
        x.set_title(f"{fig} {F[fig][3]}", fontsize=8); x.grid(alpha=.4)
    fg.tight_layout(); fg.savefig(os.path.join(a.check, "check_4-99_113.png"), dpi=70)
