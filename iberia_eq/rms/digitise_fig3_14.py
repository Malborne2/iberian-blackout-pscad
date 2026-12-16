r"""Digitise [FR] Fig 3-14 (p.136): HVDC Santa Llogaia-Baixas P and Santa Llogaia 400 kV voltage, 12:32:00-12:33:25 (RUNLOG S34c
sec 107, claude-main). Input: notes/FR_p136_fig3-14.png (page clip rendered at 200 dpi). Calibration from the plot's own grid:
vertical grid lines every 10 s from 12:32:00; horizontal grid lines at the printed tick values. Red trace = median red pixel row
per column; values outside the axis (clipped below ~345 kV) are NaN. Output data/targets_fig3-14.csv: r (s after 12:32:00),
P_hvdc_MW, V_sllogaia_kV.
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
img = np.asarray(Image.open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "notes", "FR_p136_fig3-14.png")).convert("RGB")).astype(int)
H, W, _ = img.shape
red = (img[..., 0] > 180) & (img[..., 1] < 90) & (img[..., 2] < 90)
gray = (abs(img[..., 0] - img[..., 1]) < 8) & (abs(img[..., 1] - img[..., 2]) < 8) & (img[..., 0] > 150) & (img[..., 0] < 215)
def panel(y0, y1, ticks):
    sub = gray[y0:y1]
    cols = np.where(sub.mean(axis=0) > 0.5)[0]                   # vertical grid lines (incl. frame)
    vx = [c for i, c in enumerate(cols) if i == 0 or c - cols[i - 1] > 3]
    rows = np.where(sub.mean(axis=1) > 0.5)[0]
    hy = [r + y0 for i, r in enumerate(rows) if i == 0 or r - rows[i - 1] > 3]
    return vx, hy
out = {}
for name, (y0, y1), tk in (("P", (int(.10 * H), int(.48 * H)), [1000, 800, 600, 400, 200, 0]),
                           ("V", (int(.52 * H), int(.92 * H)), [440, 420, 400, 380, 360])):
    vx, hy = panel(y0, y1, tk)
    x0 = vx[0]; dx = np.median(np.diff(vx[:9]))                  # 12:32:00 at the first line, 10 s per spacing
    hy = np.array(hy[1:])                                         # drop the frame line; some grid lines are hidden by the trace
    sp = np.median(np.diff(hy)[np.diff(hy) < 1.5 * np.min(np.diff(hy))])   # one tick spacing in px
    step = tk[0] - tk[1]; ylast = hy[-1]                           # the bottom detected line is the lowest tick
    a = -step / sp; b = tk[-1] - a * ylast
    r, v = [], []
    for c in range(int(x0), W):
        ys = np.where(red[y0:y1, c])[0]
        r.append((c - x0) / dx * 10.0); v.append(a * (np.median(ys) + y0) + b if len(ys) else np.nan)
    out[name] = (np.array(r), np.array(v)); print(f"{name}: x0 {x0} dx {dx:.1f} px/10 s, {len(hy)} h-lines, scale {a:.3f}/px")
r = out["V"][0]; P = np.interp(r, *out["P"])
np.savetxt(os.path.join(ROOT, "data", "targets_fig3-14.csv"), np.c_[r, P, out["V"][1]], delimiter=",", fmt="%.3f",
           header="r_s_after_12_32_00,P_hvdc_MW,V_sllogaia_kV", comments="")
V = out["V"][1]
for x in (5, 30, 60, 75, 76.5, 77.5, 78.5, 79, 79.5, 80, 80.5, 81, 81.5, 82):
    k = np.argmin(abs(r - x)); print(f"r {x:5.1f}: P {P[k]:6.0f} MW  V {V[k]:6.1f} kV")
