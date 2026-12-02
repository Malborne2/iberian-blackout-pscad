r"""Carmona 400 kV voltage of [FR] Fig 1-8 (p.15) from the PDF's vector paths (S31 sec 86).

usage: python iberia_eq\rms\digitise_fig1_8.py      -> data/targets_fig1-8.csv (t_sim_s = s after 12:32:00, V_carmona_kV)
The orange trace (stroke colour 0.92 / 0.40 / 0.01) is drawn as line segments; the vertical dashed event lines in the same
colour are dropped (segments with |dx| < 0.05 pt and |dy| > 2 pt). Axis calibration from the text layer: x from the tick
labels 12:32:00 and 12:33:15 (label centres), y from the right-axis labels 405 and 445 kV (label centres). Checks printed:
the value at 12:32:00 (report footnote 72, p.224: 409.1 kV) and at 12:32:57 (Fig 3-5 digitised: 421.8 kV).
"""
import csv, os
import numpy as np
import pymupdf
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..")
pdf = os.path.join(ROOT, "Resources", "Final Report on the Grid Incident in Spain and Portugal on 28 April 2025.pdf")
pg = pymupdf.open(pdf)[14]
W = {w[4]: ((w[0] + w[2]) / 2, (w[1] + w[3]) / 2) for w in pg.get_text("words") if w[1] < 300}
x0, x1 = W["12:32:00"][0], W["12:33:15"][0]; y405, y445 = W["405"][1], W["445"][1]
tx = lambda x: (x - x0) / (x1 - x0) * 75.0; vy = lambda y: 405.0 + (y - y405) / (y445 - y405) * 40.0
P = []
for d in pg.get_drawings():
    c = d.get("color")
    if not c or abs(c[0] - 0.92) > 0.02 or abs(c[1] - 0.40) > 0.02: continue
    for it in d["items"]:
        if it[0] != "l": continue
        a, b = it[1], it[2]
        if abs(a.x - b.x) < 0.05 and abs(a.y - b.y) > 2: continue          # dashed event marker
        P += [(tx(a.x), vy(a.y)), (tx(b.x), vy(b.y))]
P = np.array(sorted(set(P))); t, v = P[:, 0], P[:, 1]
g = np.round(np.arange(0.0, t.max(), 0.1), 2); vg = np.array([v[(t >= x - 0.05) & (t < x + 0.05)].mean() if np.any((t >= x - 0.05) & (t < x + 0.05)) else np.nan for x in g])
ok = np.isfinite(vg); vg = np.interp(g, g[ok], vg[ok])
out = os.path.join(ROOT, "data", "targets_fig1-8.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["t_sim_s", "V_carmona_kV", "source"])
    for x, y in zip(g, vg): w.writerow([f"{x:.2f}", f"{y:.2f}", "Fig 1-8, p.15 (PDF vector path, 0.1 s bins)"])
print(f"{len(P)} points, t 0-{t.max():.1f} s; V at r 0 {np.interp(0.5, g, vg):.1f} (footnote 72: 409.1), r 57 {np.interp(57.0, g, vg):.1f}"
      f" (Fig 3-5: 421.8), r 76 {np.interp(76.0, g, vg):.1f}, max {vg.max():.1f} at r {g[np.argmax(vg)]:.1f}; written {out}")
