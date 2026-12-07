r"""Carmona voltage audit, step 1 of 2 (RUNLOG S32 sec 18, agent claude-mac): extract the Carmona-related traces of [FR].

usage (repository root, needs pymupdf): python iberia_eq/rms/carmona_audit/extract.py
Vector traces with axis fits from the tick-label centres (printed: max residual of each fit): Fig 1-8 (p.15), Fig 1-10 voltage
and Iberian frequency (p.16), Fig 3-7a / 3-7b (p.129), Fig 4-78 top panel (p.287) -> traces.json; the native raster of Fig 3-6
(p.128) -> fig3-6.png. Step 2: compare.py.
"""
import pymupdf, numpy as np, json, os
OUT = os.path.dirname(os.path.abspath(__file__))
d = pymupdf.open("Resources/Final Report on the Grid Incident in Spain and Portugal on 28 April 2025.pdf")
def hms(s): h, m, x = (int(v) for v in s.split(":")); return h * 3600 + m * 60 + x - (12 * 3600 + 32 * 60)
def words(p): return [((w[0] + w[2]) / 2, (w[1] + w[3]) / 2, w[4]) for w in p.get_text("words")]
def fit(pairs):                                  # linear map from label centres
    a = np.array(pairs); k, c = np.polyfit(a[:, 0], a[:, 1], 1); res = a[:, 1] - (k * a[:, 0] + c); return k, c, float(np.abs(res).max())
def trace(pn, col, box, tlab, vlab, tconv=hms, drop_vert=True, tol=0.025):
    p = d[pn - 1]; W = words(p); x0, y0, x1, y1 = box
    tx = fit([(x, tconv(t)) for x, y, t in W if tlab(x, y, t)]); vy = fit([(y, float(t.replace(",", ""))) for x, y, t in W if vlab(x, y, t)])
    P = []
    for dr in p.get_drawings():
        c = dr.get("color")
        if not c or max(abs(c[i] - col[i]) for i in range(3)) > tol: continue
        for it in dr["items"]:
            if it[0] == "l": pts = [it[1], it[2]]
            elif it[0] == "c": pts = [it[1], it[4]]
            else: continue
            a, b = pts
            if not (x0 <= min(a.x, b.x) and max(a.x, b.x) <= x1 and y0 <= min(a.y, b.y) and max(a.y, b.y) <= y1): continue
            if drop_vert and abs(a.x - b.x) < 0.05 and abs(a.y - b.y) > 2: continue
            P += [(a.x, a.y), (b.x, b.y)]
    P = np.array(sorted(set(P)))
    t = tx[0] * P[:, 0] + tx[1]; v = vy[0] * P[:, 1] + vy[1]
    return t, v, (tx[2], vy[2], len(P))
R = {}
# Fig 1-8 p15
R["F18"] = trace(15, (0.92, 0.40, 0.01), (90, 50, 503, 275), lambda x, y, t: 270 < y < 282 and t.startswith("12:3"), lambda x, y, t: x > 500 and 50 < y < 275 and t.isdigit())
# Fig 1-10 p16 voltage; keep vertical segments (steps) this time
R["F110"] = trace(16, (0.93, 0.40, 0.01), (70, 290, 520, 530), lambda x, y, t: 495 < y < 505 and t.startswith("12:3"), lambda x, y, t: x < 75 and 290 < y < 490 and t.isdigit(), drop_vert=False, tol=0.015)
R["F110f"] = trace(16, (0.0, 0.62, 0.89), (70, 290, 520, 495), lambda x, y, t: 495 < y < 505 and t.startswith("12:3"), lambda x, y, t: x > 515 and 290 < y < 490 and t.replace(".", "").isdigit(), drop_vert=False, tol=0.01)
# Fig 3-7a / 3-7b p129
R["F37a"] = trace(129, (0.85, 0.32, 0.10), (100, 125, 510, 346), lambda x, y, t: 348 < y < 356 and t.startswith("12:3"), lambda x, y, t: x > 505 and 125 < y < 350 and t.isdigit(), drop_vert=False)
R["F37b"] = trace(129, (0.85, 0.32, 0.10), (100, 395, 510, 580), lambda x, y, t: 595 < y < 603 and t.startswith("12:3"), lambda x, y, t: x > 505 and 395 < y < 580 and t.isdigit(), drop_vert=False)
# Fig 4-78 p287 top (grey)
R["F478"] = trace(287, (0.34, 0.34, 0.34), (118, 55, 480, 133), lambda x, y, t: 138 < y < 148 and t.startswith("12:3"), lambda x, y, t: x < 130 and 55 < y < 140 and t.isdigit(), drop_vert=False)
# Fig 4-71 p283 third panel (grey), labels HH:MM
out = {}
for k, (t, v, q) in R.items():
    print(f"{k}: {q[2]} points, axis fit max residual t {q[0]:.3f} s / v {q[1]:.3f}; t {t.min():.2f}..{t.max():.2f}, v {v.min():.1f}..{v.max():.1f}")
    out[k] = [t.tolist(), v.tolist()]
json.dump(out, open(os.path.join(OUT, "traces.json"), "w"))
p = d[127]; im = p.get_images(full=True)[0]; pix = pymupdf.Pixmap(d, im[0])     # Fig 3-6: one embedded raster
if pix.n > 3: pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
pix.save(os.path.join(OUT, "fig3-6.png")); print("fig3-6.png", pix.width, pix.height)
