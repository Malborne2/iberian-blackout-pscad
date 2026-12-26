r"""Compare our Part II runs with the what-if simulations of the Final Report (RMS model of the expert panel, section 4.4).
Reads the plotted curves from the vector drawings of the PDF (exact path points, no tracing): Fig 4-93/94 (perfect load shedding), 4-95/96
(+20 % inertia), 4-97/98 (HVDC reversal), 4-114/115 (eight 250 MVA condensers), 4-116/117 (no load shedding).
usage: python iberia_eq/pscad/mitigation/part2/report_variants.py --pdf "<Final Report pdf>" [--out DIR]     (PSCAD_RUNS as in settled_check.py)
Writes report_variants.csv (curves), report_variants.png and prints the times. r = s after 12:32:00. Exchange: export positive, AC + HVDC.
"""
import argparse, csv, glob, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..")]
from legacy_out import load
from hvdc_model import hvdc_mw
from pmu import pmu
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ap = argparse.ArgumentParser(); ap.add_argument("--pdf", required=True); ap.add_argument("--out", default=HERE); a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
# title, report pages (exchange, frequency), control record, measure record
CASES = [("Inertia +20 % (P7)", (302, 302), "v68limD0K_0c", "v79hkgDc"), ("HVDC links reverse to import (P6b)", (303, 303), "v68limD0K_0c", "v68limP6bT_1000c"),
         ("No load shedding (C1)", (312, 313), "v68limB0K_0c", "v68limC1B_1c"), ("Load shedding exactly as planned (C2)", (301, 301), "v68limB0K_0c", "v68limC2B_1c"),
         ("Synchronous condensers, 2,000 MVA (P4)", (311, 311), "v68limD0K_0c", "v76p4nkgDc")]
import pymupdf
doc = pymupdf.open(a.pdf)

def cubic(p): u = np.linspace(0, 1, 5)[:, None]; p = [np.array(q) for q in p]; return (1-u)**3*p[0] + 3*(1-u)**2*u*p[1] + 3*(1-u)*u**2*p[2] + u**3*p[3]
def curves(page, kind):
    """kind P or f -> {'base','variant','pmu'}: (r, y)"""
    p = doc[page - 1]; W = p.get_text("words"); D = p.get_drawings()
    V = {"P": {"6,000": 6000, "–6,000": -6000, "–4,000": -4000, "4,000": 4000}, "f": {"50.0": 50, "47.0": 47, "48.0": 48, "49.0": 49}, "V": {"1.25": 500, "1.20": 480, "1.10": 440, "1.00": 400, "0.95": 380}}[kind]
    H = sorted({round(x["rect"].y0, 1) for x in D if x["rect"].height < .2 and x["rect"].width > 300 and x["rect"].width < 480 and x["color"] == (0, 0, 0)})
    lab = [((w[1] + w[3]) / 2, V[w[4]]) for w in W if w[4] in V and w[0] < 140]
    ys = [(min(H, key=lambda h: abs(h - y)), v) for y, v in lab]; ky = np.polyfit([y for y, _ in ys], [v for _, v in ys], 1)
    top, bot = min(y for y, _ in ys) - 2, max(y for y, _ in ys) + 2
    vx = sorted({round(x["rect"].x0, 1) for x in D if x["rect"].width < .2 and x["rect"].height > 100 and x["color"] and x["color"] != (0, 0, 0) and top - 5 < x["rect"].y0 < bot and x["color"][0] > .5 and x["color"][1] > .5})
    tl = [((w[0] + w[2]) / 2, w[4]) for w in W if re.fullmatch(r"\d\d:\d\d\.\d+", w[4]) and bot - 5 < w[1] < bot + 60]
    xs = [(min(vx, key=lambda h: abs(h - x)), int(s[:2]) * 60 + float(s[3:]) - 1920) for x, s in tl]; kx = np.polyfit([x for x, _ in xs], [v for _, v in xs], 1)
    res = [abs(np.polyval(kx, x) - v) for x, v in xs] + [abs(np.polyval(ky, y) - v) / {"P": 12000, "f": 3, "V": 100}[kind] for y, v in ys]
    out = {"pmu": [], "base": [], "variant": []}
    for x in D:
        c, r = x["color"], x["rect"]
        if not c or x["type"] != "s" or r.y0 < top or r.y1 > bot + 60 or r.x0 < min(v for v, _ in xs) - 160: continue
        k = "pmu" if c[0] > .6 and c[1] < .3 else "base" if c[2] > .5 and c[0] < .3 and c[1] < .45 else "variant" if c[1] > .5 and c[0] < .1 and c[2] < .65 else None
        if not k or r.y0 > bot: continue
        pts = [q for i in x["items"] for q in (cubic(i[1:5]) if i[0] == "c" else np.array([i[1], i[2]]) if i[0] == "l" else [])]
        if len(pts) and not (r.width < .6 and r.height > 60): out[k].append(np.array(pts))
    o = {}
    for k, z in out.items():
        if z: q = np.vstack(sorted(z, key=lambda g: g[:, 0].min())); q = q[(q[:, 1] < bot) & (q[:, 1] > top)]; q = q[np.argsort(q[:, 0], kind="stable")]; o[k] = (np.polyval(kx, q[:, 0]), np.polyval(ky, q[:, 1]))
    return o, max(res)

def ours(rec):
    t, c = load(os.path.join(RUNS, rec), "v2"); r = t - 12.0; m = r <= 101; n = max(1, int(.02 / np.median(np.diff(t)))); k = np.ones(n) / n
    h = hvdc_mw(t, c)
    if "P6bT" in rec: h = np.where(r > 79.49, -1000 * sum(np.asarray(c[f"V_CAT[{j}]"]) ** 2 for j in (1, 2, 3)) / 400 ** 2, h)   # patch_hvdc_p --switch: export off, import = fixed conductance (1,000 MW at 400 kV)
    ex = np.convolve(c["PFR"] + h, k, "same"); p = pmu(t, *(c[f"V_MAD[{j}]"] for j in (1, 2, 3)), cycles=3); s = slice(n, -n, max(1, n // 2))
    return (r[s], ex[s]), (np.asarray(p["t"]) - 12.0, np.asarray(p["f"]))
def t_step(r, y):                                               # loss of step: exchange swings back through 0 after the import maximum
    i = np.flatnonzero((r > 78.5) & (y < -1500));
    if not len(i): return None
    j = np.flatnonzero((np.arange(len(y)) > i[0]) & (y > 0)); return round(float(r[j[0]]), 2) if len(j) else None
def t_f(r, f, lim): i = np.flatnonzero((r > 76.5) & (f < lim)); return round(float(r[i[0]]), 2) if len(i) else None

# --- the event itself: measured, report model, our best run
BEST = "v68gw4S1Y6k3ec"; P, _ = curves(300, "P"); P = {"pmu": P["base"], "base": P["pmu"]}   # the legend of Fig 4-91 is swapped in the report (see REPORT_COMPARISON.md)
F, _ = curves(299, "f"); U, _ = curves(299, "V"); t, c = load(os.path.join(RUNS, BEST), "v2"); p = pmu(t, *(c[f"V_MAD[{j}]"] for j in (1, 2, 3)), cycles=1)
X, Fo = ours(BEST); Vo = (np.asarray(p["t"]) - 12.0, np.asarray(p["V"])); fig, ax = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
for x, Z, o, lab, lim in ((ax[0], P, X, "Exchange with France (MW)", (-6000, 6500)), (ax[1], F, Fo, "Frequency, Madrid area (Hz)", (47, 50.2)), (ax[2], U, Vo, "Voltage, Madrid area (kV)", (380, 500))):
    x.plot(*Z["pmu"], c="k", lw=2, label="Measured"); x.plot(*Z["base"], c="#1f6fb2", lw=1.5, label="Report model"); x.plot(*o, c="#c2410c", lw=1.5, label="Our model"); x.set_ylabel(lab); x.set_ylim(*lim); x.grid(alpha=.3)
    for a0, b0 in ((76.2, 80), (80, 81.9)):
        g = np.arange(a0, b0, .02); m = np.interp(g, *Z["pmu"]); print(f"event {lab[:22]:22s} r {a0}-{b0}: RMS error report {np.sqrt(np.mean((np.interp(g, *Z['base']) - m) ** 2)):.2f}, ours {np.sqrt(np.mean((np.interp(g, *o) - m) ** 2)):.2f}")
def t_open(r, y): i = np.flatnonzero((r > 81) & (y > 2500)); j = np.flatnonzero((r > r[i[0]]) & (y < 1500)) if len(i) else i; return round(float(r[j[0]]), 2) if len(j) else None
for n, z in (("measured", P["pmu"]), ("report", P["base"]), ("ours", X)): print(f"event {n}: back through zero r {t_step(*z)}, tie open r {t_open(*z)}")
ax[0].legend(fontsize=8, loc="upper left"); ax[2].set_xlim(76, 83); ax[2].set_xlabel("Seconds after 12:32:00"); fig.tight_layout(); fig.savefig(os.path.join(a.out, "report_event.png"), dpi=130); fig.savefig(os.path.join(a.out, "report_event.pdf"))
rows0 = [("event", k, q, round(float(u), 3), round(float(v), 3)) for q, Z in (("P_MW", P), ("f_Hz", F), ("V_kV", U)) for k in ("pmu", "base") for u, v in list(zip(*Z[k]))[::3]]
fig, ax = plt.subplots(len(CASES), 2, figsize=(12, 3 * len(CASES))); rows = []
for i, (title, pg, ctl, rec) in enumerate(CASES):
    P, e1 = curves(pg[0], "P"); F, e2 = curves(pg[1], "f"); C = ours(ctl); M = ours(rec) if os.path.isdir(os.path.join(RUNS, rec)) else (([], []), ([], [])); has = len(M[0][0]) > 0; end = 100 if "P4" in title else 84
    print(f"== {title}  (axis fit error {max(e1, e2):.1e})")
    for lab, x, f in (("measured", P["pmu"], F["pmu"]), ("report base", P["base"], F["base"]), ("report variant", P["variant"], F["variant"]), ("our base", *C), ("our variant", *M))[:5 if has else 4]:
        g = lambda z, q: float(np.interp(q, *z)) if z[0][-1] >= q else float("nan"); w = (x[0] > 76) & (x[0] < 80.35)
        print(f"  {lab:15s} max import {-x[1][w].min():6.0f} MW at r {x[0][w][np.argmin(x[1][w])]:.2f} | at r 76.2 {g(x, 76.2):.0f} MW | back through 0: {t_step(*x)} | f<49.5: {t_f(*f, 49.5)}  f<48.5: {t_f(*f, 48.5)}  f<47.5: {t_f(*f, 47.5)} | end r {x[0][-1]:.1f}: {x[1][-1]:.0f} MW, {f[1][-1]:.3f} Hz; r 95: {g(x, 95):.0f} MW {g(f, 95):.3f} Hz")
        for q, z in (("P_MW", x), ("f_Hz", f)):
            if "report" in lab or lab == "measured": n = np.unique(np.round(z[0], 2), return_index=True)[1]; rows += [(title, lab, q, round(float(z[0][j]), 3), round(float(z[1][j]), 3)) for j in n]
    for x, Z, u, v in ((ax[i, 0], P, C[0], M[0]), (ax[i, 1], F, C[1], M[1])):
        x.plot(*Z["pmu"], c="k", lw=1, alpha=.75, label="Measured (no measure)"); x.plot(*Z["base"], c="#9aa0a6", lw=1.3, label="Report model, no measure"); x.plot(*u, c="#9aa0a6", lw=1.3, ls="--", label="Our model, no measure")
        x.plot(*Z["variant"], c="#0a8f88", lw=2, label="Report model, with change"); x.plot(*v, c="#c2410c", lw=1.6, ls="--", label="Our model, with change"); x.set_xlim(76, end); x.grid(alpha=.3); x.set_title(title, fontsize=10, loc="left")
    ax[i, 0].set_ylim(-6000, 6000); ax[i, 1].set_ylim(47, 50.2); ax[i, 0].set_ylabel("Exchange with France (MW)"); ax[i, 1].set_ylabel("Frequency (Hz)")
ax[0, 0].legend(fontsize=7, loc="upper left"); [x.set_xlabel("Seconds after 12:32:00") for x in ax[-1]]; fig.tight_layout(); fig.savefig(os.path.join(a.out, "report_variants.png"), dpi=130); fig.savefig(os.path.join(a.out, "report_variants.pdf"))
csv.writer(open(os.path.join(a.out, "report_variants.csv"), "w", newline="", encoding="utf-8")).writerows([("case", "curve", "quantity", "r_s", "value")] + rows0 + rows)
