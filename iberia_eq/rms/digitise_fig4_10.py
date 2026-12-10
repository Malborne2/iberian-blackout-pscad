r"""Granada 400 kV TS1 voltage of [FR] Fig 4-10 (p.225, SCADA, 12:27:16-12:32:56) from the PDF's vector paths (RUNLOG S34b sec 40).

usage: python iberia_eq\rms\digitise_fig4_10.py   -> data/targets_fig4-10.csv (t_sim_s = s after 12:32:00, V_granada_kV)
The orange trace is drawn as line segments between SCADA points; the points are the segment end points. Axis calibration from the
text layer of the lower chart: x from the tick labels 12:28:00 and 12:33:00, y from the labels 380 and 420 (label centres). Check:
the printed point labels (e.g. 400.6 at 12:32:12 and 417.2 / 417.7 at 12:32:56, [FR] text p.225).
"""
import csv, os
import numpy as np
import pymupdf
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..")
pdf = os.path.join(ROOT, "Resources", "Final Report on the Grid Incident in Spain and Portugal on 28 April 2025.pdf")
doc = pymupdf.open(pdf); pg = next(doc[i] for i in range(215, 235) if "Figure 4-10" in doc[i].get_text())
H2 = pg.rect.height
words = [w for w in pg.get_text("words") if w[1] > H2 * 0.55]                 # lower chart only (Fig 4-10)
cx = lambda w: ((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)
xl = {w[4]: cx(w)[0] for w in words if w[4] in ("12:28:00", "12:33:00")}
yl = {w[4]: cx(w)[1] for w in words if w[4] in ("380", "420")}
x0, x1 = xl["12:28:00"], xl["12:33:00"]; y380, y420 = yl["380"], yl["420"]
tx = lambda x: -240.0 + (x - x0) / (x1 - x0) * 300.0                         # 12:28:00 = r -240, 12:33:00 = r +60
vy = lambda y: 380.0 + (y - y380) / (y420 - y380) * 40.0
P = set()
for d in pg.get_drawings():
    c = d.get("color")
    if not c or not (c[0] > 0.85 and 0.3 < c[1] < 0.5 and c[2] < 0.3): continue   # orange
    r_ = d.get("rect")
    if r_ is None or r_.y0 < H2 * 0.55: continue
    for it in d["items"]:
        if it[0] != "l": continue
        a, b = it[1], it[2]
        if abs(a.x - b.x) < 0.05 and abs(a.y - b.y) > 2: continue
        P |= {(round(tx(a.x), 2), round(vy(a.y), 2)), (round(tx(b.x), 2), round(vy(b.y), 2))}
P = np.array(sorted(P))
keep = [P[0]]
for p in P[1:]:
    if abs(p[0] - keep[-1][0]) > 0.5: keep.append(p)
P = np.array(keep)
out = os.path.join(ROOT, "data", "targets_fig4-10.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["t_sim_s", "V_granada_kV", "source"])
    for t, v in P: w.writerow([f"{t:.2f}", f"{v:.2f}", "Fig 4-10, p.225 (PDF vector path; SCADA points)"])
print(f"{len(P)} points -> {out}")
for t, v in P: print(f"  r {t:7.1f}  {v:6.1f} kV")
