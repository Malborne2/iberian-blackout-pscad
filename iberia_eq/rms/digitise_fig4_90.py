r"""La Cereal 400 kV PMU voltage of [FR] Fig 4-90 (p.299, "Voltage at La Cereal 400", 12:33:16-12:33:23) from the PDF.

usage: python iberia_eq\rms\digitise_fig4_90.py [--dpi 600] [--no-fig]
       -> data/targets_fig4-90.csv (t_sim_s = s after 12:32:00, V_lacereal_pu, V_lacereal_kV = pu x 400, source)
          plus compatibility columns for fidelity_v2.py / slip_profile.py / stage0/check_digitised.py, which read the older
          stage0/digitise_targets.py file: V_pmu_pu (= V_lacereal_pu) and V_sim_pu (blue [FR] simulation trace, same times)
       -> iberia_eq/pscad/figs_s34/fig4-90_digitised.png (check figure: points over the rendered crop)
The magenta "PMUs" trace (stroke colour ~(0.75, 0.007, 0.50)) is a vector polyline in the PDF (3 paths, 350 segments, ~1 pt
= ~0.02 s per segment); its vertices are the data. The blue "Simulation" trace has another colour and is excluded; the
magenta paths are drawn after the blue ones, so they are never hidden. Axis calibration: x from the 4 vertical gridlines
matched to the tick labels 33:17.568 / 33:19.296 / 33:21.024 / 33:22.752 (12:33:xx.xxx -> r = 60 + xx.xxx); y from the
horizontal gridlines matched to the labels 0.95 ... 1.25 (the bottom label "0" is an axis break, ignored). Linear least-
squares fits on the matched gridline positions. Cross-check: the page is rendered at --dpi, magenta pixels are found by
colour per pixel column (column mean row), and the raster curve is compared with the vector curve (printed RMS / max).
"""
import argparse, csv, os
import numpy as np
import pymupdf

H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..")
PDF = os.path.join(ROOT, "Resources", "Final Report on the Grid Incident in Spain and Portugal on 28 April 2025.pdf")
OUT = os.path.join(ROOT, "data", "targets_fig4-90.csv")
FIG = os.path.join(ROOT, "iberia_eq", "pscad", "figs_s34", "fig4-90_digitised.png")
SRC = "Fig 4-90, p.299 (digitised, PMU trace)"
XLAB = {"33:17.568": 77.568, "33:19.296": 79.296, "33:21.024": 81.024, "33:22.752": 82.752}
YLAB = {f"{v:.2f}": v for v in (0.95, 1.00, 1.05, 1.10, 1.15, 1.20, 1.25)}
is_mag = lambda c: c is not None and abs(c[0] - 0.75) < 0.05 and c[1] < 0.05 and abs(c[2] - 0.50) < 0.05
is_blu = lambda c: c is not None and c[0] < 0.15 and abs(c[1] - 0.25) < 0.05 and abs(c[2] - 0.58) < 0.05


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dpi", type=int, default=600); ap.add_argument("--no-fig", action="store_true")
    a = ap.parse_args()
    doc = pymupdf.open(PDF); pg = doc[298]
    assert "Figure 4-90" in pg.get_text() and "Voltage at La Cereal" in pg.get_text(), "page 299 is not Fig 4-90"
    cap = next(w for w in pg.get_text("words") if w[4] == "4-90:")
    ttl = [w for w in pg.get_text("words") if w[4] == "Voltage" and w[3] < cap[1] and w[1] > cap[1] - 220][0]
    y_lo, y_hi = ttl[3], cap[1]                                     # vertical band of the Fig 4-90 chart
    words = [w for w in pg.get_text("words") if y_lo < w[1] < y_hi]
    cx = lambda w: (w[0] + w[2]) / 2; cy = lambda w: (w[1] + w[3]) / 2
    vgrid, hgrid, mag, blu = [], [], [], []
    for d in pg.get_drawings():
        r = d["rect"]
        if r.y0 < y_lo or r.y1 > y_hi: continue
        if is_mag(d.get("color")) and r.height > 1:                 # trace, not the legend stub
            for it in d["items"]:
                if it[0] == "l": mag += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        elif is_blu(d.get("color")) and r.height > 1:               # [FR] simulation trace (compat column only)
            for it in d["items"]:
                if it[0] == "l": blu += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        elif len(d["items"]) == 1 and d["items"][0][0] == "l":
            if r.width < 0.1 and r.height > 100: vgrid.append(r.x0)
            if r.height < 0.1 and r.width > 300 and r.x0 > 100: hgrid.append(r.y0)   # x0 > 100: not the caption rule
    vgrid, hgrid = np.unique(np.round(vgrid, 2)), np.unique(np.round(hgrid, 2))
    # x: tick label centre -> nearest vertical gridline
    xs, ts = [], []
    for w in words:
        if w[4] in XLAB:
            g = vgrid[np.argmin(abs(vgrid - cx(w)))]; assert abs(g - cx(w)) < 3, (w[4], g, cx(w)); xs.append(g); ts.append(XLAB[w[4]])
    ys, vs = [], []
    for w in words:
        if w[4] in YLAB and w[2] < min(vgrid):
            g = hgrid[np.argmin(abs(hgrid - cy(w)))]; assert abs(g - cy(w)) < 3, (w[4], g, cy(w)); ys.append(g); vs.append(YLAB[w[4]])
    assert len(set(ts)) == 4 and len(set(vs)) == 7, (ts, vs)
    kx = np.polyfit(xs, ts, 1); ky = np.polyfit(ys, vs, 1)
    rx = np.max(abs(np.polyval(kx, xs) - ts)); ry = np.max(abs(np.polyval(ky, ys) - vs))
    print(f"x cal: {kx[0]*1000:.3f} ms/pt, max residual {rx*1000:.2f} ms;  y cal: {ky[0]*1000:.4f} mpu/pt, max residual {ry*1000:.3f} mpu")
    P = np.unique(np.round(np.array(mag), 3), axis=0); P = P[np.argsort(P[:, 0])]
    keep = np.r_[True, np.diff(P[:, 0]) > 1e-3]; P = P[keep]
    t = np.polyval(kx, P[:, 0]); v = np.polyval(ky, P[:, 1])
    Q = np.unique(np.round(np.array(blu), 3), axis=0); Q = Q[np.argsort(Q[:, 0], kind="stable")]
    vsim = np.interp(P[:, 0], Q[:, 0], np.polyval(ky, Q[:, 1]))     # blue at the PMU vertex times (vertical steps: mean of ends)

    # raster cross-check at --dpi: magenta by colour per pixel column
    s = a.dpi / 72.0
    x0p, x1p = min(P[:, 0]) - 4, max(P[:, 0]) + 4; y0p, y1p = min(hgrid) - 4, max(hgrid) + 4
    clip = pymupdf.Rect(x0p, y0p, x1p, y1p)
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(s, s), clip=clip, alpha=False)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3).astype(int)
    R, G, B = img[..., 0], img[..., 1], img[..., 2]
    m = (R > 140) & (G < 110) & (B > 60) & (B < 200) & (R - G > 90) & (R > B + 20)   # magenta, not blue (19,64,148)
    cols = np.where(m.any(0))[0]
    rows = np.array([np.mean(np.where(m[:, c])[0]) for c in cols])
    xr = x0p + (cols + 0.5) / s; yr = y0p + (rows + 0.5) / s
    in_plot = (xr >= P[0, 0]) & (xr <= P[-1, 0])
    tr = np.polyval(kx, xr[in_plot]); vr = np.polyval(ky, yr[in_plot])
    dv = vr - np.interp(tr, t, v)
    n_cols = int(((cols / s + x0p >= P[0, 0]) & (cols / s + x0p <= P[-1, 0])).sum())
    span = int(np.floor((P[-1, 0] - P[0, 0]) * s))
    print(f"raster {a.dpi} dpi: {in_plot.sum()} magenta columns in the trace span of {span} px "
          f"(missing {max(span - n_cols, 0)}); raster - vector: rms {np.sqrt(np.mean(dv**2))*1000:.2f} mpu, max |d| {np.max(abs(dv))*1000:.2f} mpu")
    print(f"resolution: vector {np.median(np.diff(t))*1000:.1f} ms/vertex; raster {kx[0]/s*1000:.2f} ms/px, {abs(ky[0])/s*1000:.3f} mpu/px")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t_sim_s", "V_lacereal_pu", "V_lacereal_kV", "V_pmu_pu", "V_sim_pu", "source"])
        for ti, vi, si in zip(t, v, vsim): w.writerow([f"{ti:.4f}", f"{vi:.4f}", f"{vi*400:.2f}", f"{vi:.4f}", f"{si:.4f}", SRC])
    print(f"{len(t)} points -> {OUT}; t {t[0]:.3f}..{t[-1]:.3f} s")
    i, j = np.argmin(v), np.argmax(v)
    print(f"min {v[i]:.4f} pu at r {t[i]:.3f};  max {v[j]:.4f} pu at r {t[j]:.3f}")
    for q in (78.0, 79.0, 79.6, 80.0, 80.3, 80.6, 81.0, 81.5, 82.0):
        print(f"  r {q:5.1f}  {np.interp(q, t, v):.4f} pu  {np.interp(q, t, v)*400:6.1f} kV")

    if a.no_fig: return
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ext = [np.polyval(kx, x0p), np.polyval(kx, x1p), np.polyval(ky, y1p), np.polyval(ky, y0p)]
    fig, ax = plt.subplots(2, 1, figsize=(13, 9), gridspec_kw={"height_ratios": [3, 1]})
    ax[0].imshow(img.astype(np.uint8), extent=ext, aspect="auto")
    ax[0].plot(t, v, "o", ms=2.2, mfc="none", mec="lime", mew=0.6, label=f"digitised PMU (vector vertices, {len(t)})")
    ax[0].plot(tr[::8], vr[::8], ".", ms=1.2, c="k", label=f"raster {a.dpi} dpi column means (every 8th)")
    ax[0].set_xlabel("r = s after 12:32:00"); ax[0].set_ylabel("V (pu)"); ax[0].legend(loc="lower left", fontsize=8)
    ax[0].set_title("[FR] Fig 4-90 La Cereal 400 kV: digitised PMU trace over rendered crop")
    ax[1].plot(tr, dv * 1000, lw=0.6); ax[1].set_ylabel("raster - vector (mpu)"); ax[1].set_xlabel("r (s)"); ax[1].grid(alpha=.3)
    fig.tight_layout(); os.makedirs(os.path.dirname(FIG), exist_ok=True); fig.savefig(FIG, dpi=150); print("fig ->", FIG)


if __name__ == "__main__":
    main()
