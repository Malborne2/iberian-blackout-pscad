r"""What sets the size and the timing of the Iberia - France swing at r 78-81.5? Two-area study (agent claude-paper).

usage: python iberia_eq/pscad/france_swing_study.py [--runs v68gw4S1Y6k3ec v71kgCc v38gk3ec] [--out DIR]
       PSCAD_RUNS, PSCAD_WORK as in twoarea_slip.py; RECORDS_DIR = folder with v38gk3ec.npz
Swing equation of Iberia:  2 H S dw/dt = A + P_AC      P_AC = AC import from France, A = everything else (generation - load - losses, HVDC).
1. A(t) is worked out from each PSCAD record and from the measurement (exchange Fig 4-93 "PMUs", frequency; HVDC as in the best run).
2. Tie curve P_AC(angle) straight from each record; a replay with the own deficit must give back the record.
3. Swing equation solved with other deficits and the tie curve of another run; path model for the lowest voltages in the slip.
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", default=["v68gw4S1Y6k3ec", "v71kgCc"]); ap.add_argument("--out"); A = ap.parse_args()
sys.argv = ["twoarea_slip.py", A.runs[0], "--from", "76.3", "--to", "82.5", "--debug"]
import io, contextlib
src = open(os.path.join(HERE, "twoarea_slip.py"), encoding="utf-8").read().split("if A.debug:")[0]
ns = {"__file__": os.path.join(HERE, "twoarea_slip.py"), "__name__": "two"}; exec(compile(src, "twoarea_slip.py", "exec"), ns)
import legacy_out; from legacy_out import load
if os.environ.get("RECORDS_DIR"): legacy_out.RECORDS = os.environ["RECORDS_DIR"]      # folder with exported <run>.npz (v38gk3ec)
from hvdc_model import hvdc_mw
W0 = 2 * np.pi * 50; G = np.arange(76.4, 82.0, 0.01)
sm = lambda y, w: np.convolve(np.pad(y, (w // 2, w - w // 2 - 1), mode="edge"), np.ones(w) / w, "valid")
C = {}
for n in A.runs:
    x = ns["extract"](n); g = lambda y: np.interp(G, x["r"], y)
    C[n] = dict(P=g(x["Pt"]), wI=g(x["wI"]), wC=g(x["wC"]), HS=x["HS_I"], HC=x["HS_C"])
t, c = load(os.path.join(ns["RUNS"], A.runs[0]), "v2"); H = np.interp(G, t - 12, hvdc_mw(t, c))
R = [q for q in csv.reader(open(os.path.join(HERE, "mitigation", "part2", "report_variants.csv"), encoding="utf-8"))][1:]
ref = lambda q: np.array([(float(z[3]), float(z[4])) for z in R if z[0] == "event" and z[1] == "pmu" and z[2] == q]).T
P, F = ref("P_MW"), ref("f_Hz"); b = C[A.runs[0]]
C["measured"] = dict(P=np.interp(G, *P) * -1 + H, wI=np.interp(G, *F) / 50, wC=b["wC"], HS=119474., HC=b["HC"])   # 119,474 MWs: [FR] Table 2-4
for k, x in C.items():
    x["A"] = 2 * x["HS"] * np.gradient(sm(x["wI"], 25), 0.01) - sm(x["P"], 15)
    q = (G > 78.5) & (G < 80.1) if k == "measured" else (G > 78.5) & (G < 80.9); x["Pm"] = x["P"][q].max(); x["tp"] = G[q][np.argmax(x["P"][q])]
print("HS of Iberia [MWs]", {k: round(x["HS"]) for k, x in C.items()}, "; HVDC export at r 79.6", round(float(np.interp(79.6, G, H))))
print("AC import peak [MW] @ r", {k: (round(x["Pm"]), round(float(x["tp"]), 2)) for k, x in C.items()})
print("\nPower Iberia is short of (without the AC tie), MW, 0.2 s means\n r     " + " ".join(f"{k[:14]:>15s}" for k in C))
for r0 in np.arange(76.6, 80.3, 0.2):
    q = abs(G - r0) <= 0.1; print(f"{r0:5.1f}  " + " ".join(f"{-x['A'][q].mean():15.0f}" for x in C.values()))
# RES output lost since r 76.2 (as res_budget.py) and the report's own loss (Fig 3-7a to r 79.7, then Fig 3-7b)
def res_lost(n):
    import re
    w = os.path.join(ns["WORK"], re.sub(r"c$", "", n), "v2.gf81_x86"); order = list(dict.fromkeys(re.findall(r"(RES_Plant\(\d+\)):", open(os.path.join(w, "v2.map"), encoding="latin-1").read())))
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read()); sb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    assert len(sb) == len(order), (len(sb), len(order))
    t, c = load(os.path.join(ns["RUNS"], n), "v2"); r = t - 12; m = (r > 76) & (r < 82.6)
    tot = sm(sum((c[u + ":VD"][m] * c[u + ":ID"][m] + c[u + ":VQ"][m] * c[u + ":IQ"][m]) * q for u, q in zip(order, sb)), 40)
    return np.interp(G, r[m], np.interp(76.2, r[m], tot) - tot)
def fig37(x):
    q = np.array([(float(z["t_sim_s"]), float(z["cum_imbalance_MW"])) for z in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", x), encoding="utf-8")) if z.get("cum_imbalance_MW")]).T
    return np.interp(G, *q) - np.interp(76.2, *q)
FR = np.where(G <= 79.7, fig37("targets_fig3-7a.csv"), np.maximum(fig37("targets_fig3-7b.csv"), 3868))
# Tie curve P_AC(d) of each run straight from its record (it holds the voltage drop of the slip); 90 deg = the import peak
def curve(x):
    z = np.flatnonzero((G > 79) & (x["P"] < 0))[0]; i = np.argmax(np.where((G > 78) & (np.arange(len(G)) < z), x["P"], -9e9))
    d = np.cumsum((x["wC"] - x["wI"]) * W0 * .01); d = d - d[i] + np.pi / 2; y = sm(x["P"], 5)
    e = np.flatnonzero(d > d[np.searchsorted(G, 77.6)] + 2 * np.pi); e = e[0] if len(e) else len(G); q = slice(np.searchsorted(G, 77.0), e)
    B = np.arange(np.floor(np.degrees(d[q]).min() / 4) * 4, np.degrees(d[q]).max() + 4, 4); j = np.digitize(np.degrees(d[q]), B)
    u = [k for k in range(1, len(B)) if (j == k).any()]; xs = np.radians([np.degrees(d[q])[j == k].mean() for k in u]); return d, (xs, np.array([y[q][j == k].mean() for k in u]))
def solve(a, crv, d0, y0, r0=77.6):                            # own deficit must give back the record: the check of the method
    k0 = np.searchsorted(G, r0); wI, wC, d = y0["wI"][k0], y0["wC"][k0], d0; p0 = np.full(len(G), np.nan); f = p0.copy(); AC = 2 * y0["HC"] * np.gradient(sm(y0["wC"], 25), .01) + y0["P"]
    for k in range(k0, len(G)):
        p = np.interp(d if d <= crv[0][-1] else crv[0][-1] - 2 * np.pi + (d - crv[0][-1]) % (2 * np.pi), *crv); p0[k] = p; f[k] = 50 * wI; wI += .01 * (a[k] + p) / (2 * y0["HS"]); wC += .01 * (AC[k] - p) / (2 * y0["HC"]); d += (wC - wI) * W0 * .01
    return p0, f
def marks(p):
    q = (G > 78.0) & (G < 81.9); g, y = G[q], p[q]; z = np.flatnonzero((y[:-1] > 0) & (y[1:] <= 0)); e = z[0] if len(z) else len(y) - 1; i = np.argmax(y[:e + 1])
    return y[i], g[i], (g[z[0]] if len(z) else float("nan"))
print("\nReplay with the recorded tie curve: AC import peak MW @ r, first zero crossing of the AC flow r, frequency at r 79 / 80 / 81")
fz = lambda f: " / ".join(f"{np.interp(q, G, f):.2f}" for q in (79, 80, 81))
for k, x in C.items(): m = marks(x["P"]); print(f"  RECORD {k:58s} {m[0]:6.0f} @ {m[1]:.2f}  zero {m[2]:.2f}  f {fz(50 * x['wI'])}")
OUT = {}
for n in A.runs:
    x = C[n]; d, crv = curve(x); print("  tie curve deg:MW", {int(round(np.degrees(u))): int(v) for u, v in zip(crv[0][::6], crv[1][::6])}); L = res_lost(n); k0 = np.searchsorted(G, 77.6); w = lambda y: np.where(G >= 77.6, y, 0)
    ov = np.maximum(L - FR, 0) * (G > 79.5)                      # the model's extra loss after r 79.5
    V = {"own deficit": x["A"], "losses as in the report": x["A"] - w(FR - L), "early losses as in the report, late burst kept": x["A"] - w(FR - L + ov),
         "report losses + 0.5 GW from r 78.4": x["A"] - w(FR - L + 500 * np.clip((G - 78.2) / .4, 0, 1)), "report losses + 1.0 GW from r 78.4": x["A"] - w(FR - L + 1000 * np.clip((G - 78.2) / .4, 0, 1)),
         "deficit of the measurement": C["measured"]["A"]}
    print(f" tie of {n}   (loss at r 78.5/79/79.5/80: model {np.interp((78.5, 79, 79.5, 80), G, L).round()}, report {np.interp((78.5, 79, 79.5, 80), G, FR).round()})")
    for v, a in V.items():
        p, f = solve(a, crv, d[k0], x); OUT[n, v] = p, f; m = marks(p); print(f"  {v:65s} {m[0]:6.0f} @ {m[1]:.2f}  zero {m[2]:.2f}  f {fz(f)}")
if A.out: np.savez(os.path.join(A.out, "france_swing_study.npz"), G=G, FR=FR, **{f"{k}|{v}": C[k][v] for k in C for v in ("P", "A", "wI")}, **{f"{a}|{b}|{q}": OUT[a, b][i] for a, b in OUT for i, q in enumerate("Pf")})
# Independent check: tie curve of one run, deficit of another run
if len(A.runs) > 2:
    print("\nCross check: tie curve of A with the deficit of B (B has the same tie as A)")
    for a, b in ((A.runs[1], A.runs[2]), (A.runs[2], A.runs[1])):
        da, ca = curve(C[a]); y = C[b]; k0 = np.searchsorted(G, 77.6); m = slice(0, int(np.argmax(ca[1][: len(ca[1]) // 2])) + 1)
        d0 = float(np.interp(y["P"][k0], ca[1][m], ca[0][m])); p, f = solve(y["A"], ca, d0, y); q = marks(p); w = marks(y["P"])
        print(f"  tie {a}, deficit {b}: predicted {q[0]:.0f} @ {q[1]:.2f} zero {q[2]:.2f}  f {fz(f)};  record {w[0]:.0f} @ {w[1]:.2f} zero {w[2]:.2f}  f {fz(50 * y['wI'])}")
# Where the voltage collapses during the slip. At 180 deg the voltage falls evenly along the reactance from the Iberian machines to the middle of the
# path, so V_bus = E (1 - x_bus / (X/2)); X = E E_CE / Pm. Reads x_bus (ohm from the Iberian machines) out of each record.
E_, ECE = 450., 420.; Z = ("CAR", "MAD", "ARA", "N", "CAT", "FR"); XB = {}
print(f"\nPath model (Iberia {E_:.0f} kV, France {ECE:.0f} kV): total X and distance of each bus from the Iberian machines, ohm; in brackets the lowest voltage in the first slip, kV")
for n in A.runs:
    t, c = load(os.path.join(ns["RUNS"], n), "v2"); r = t - 12; zc = marks(C[n]["P"])[2]; m = (r > zc - .1) & (r < zc + .5); X = E_ * ECE / C[n]["Pm"]
    v = {z: float(sm(np.sqrt(sum(c[f"V_{z}[{i}]"][m] ** 2 for i in (1, 2, 3))), 20).min()) for z in Z}; XB[n] = {z: (1 - v[z] / E_) * X / 2 for z in Z}
    print(f"  {n:16s} X {X:4.1f}  " + "  ".join(f"{z} {XB[n][z]:4.1f} ({v[z]:.0f})" for z in Z))
Xm = E_ * ECE / 4609; av = {z: np.mean([XB[n][z] for n in A.runs]) for z in Z}
print(f"  Predicted lowest voltage with the measured tie limit (4,609 MW, X {Xm:.1f} ohm), Spanish part of the path scaled, total kept:")
for k in (1, .75, .5, .35): print(f"    x{k:4.2f}: " + "  ".join(f"{z} {E_ * (1 - k * av[z] / (Xm / 2)):.0f}" for z in Z[:5]))
if A.out:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    a, b = A.runs[:2]; fig, ax = plt.subplots(3, 1, figsize=(9, 9), sharex=True); hv = lambda p: -p + H; k = "report losses + 0.5 GW from r 78.4"
    for nm, cl, lb, w in (("measured", "k", "Measured", 2.2), (a, "#0072B2", "Best run", 1.5), (b, "#D55E00", "Trial: stronger tie only", 1.5)):
        x = C[nm]; ax[0].plot(G, hv(x["P"]), c=cl, lw=w, label=lb); ax[1].plot(G, 50 * x["wI"], c=cl, lw=w); ax[2].plot(G, -sm(x["A"], 15) / 1000, c=cl, lw=w)
    p, f = OUT[b, k]; aa = C[b]["A"] - np.where(G >= 77.6, FR - res_lost(b) + 500 * np.clip((G - 78.2) / .4, 0, 1), 0)
    ax[0].plot(G, hv(p), c="#009E73", lw=2, ls="--", label="Predicted: stronger tie and earlier losses"); ax[1].plot(G, f, c="#009E73", lw=2, ls="--"); ax[2].plot(G, -sm(aa, 15) / 1000, c="#009E73", lw=2, ls="--")
    for x, l, y in zip(ax, ("Exchange with France (MW)", "Frequency of Iberia (Hz)", "Power Iberia is short of (GW)"), ((-5000, 6500), (48, 50.1), (0, 8))): x.set_ylabel(l); x.set_ylim(*y); x.grid(alpha=.3)
    ax[0].legend(fontsize=9, loc="upper left"); ax[2].set(xlim=(77, 81.2), xlabel="Seconds after 12:32:00"); fig.tight_layout(); fig.savefig(os.path.join(A.out, "france_swing_study.png"), dpi=120)
