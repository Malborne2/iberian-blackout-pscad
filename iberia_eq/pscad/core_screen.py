"""Offline estimate of the final fall with other transformer-core data (RUNLOG sec 98, agent claude-paper). Quasi-static on a PSCAD record:
at every load bus the core current law of patch_core.py is evaluated at the new voltage; bus voltages follow from a reactance matrix (V drop = X dQ / V). X: one own reactance per bus plus a common part, calibrated with --xs / --xc.
usage: core_screen.py <run> <knee0> [--xs own ohm] [--xc common ohm] [--es 95] [--pt 40.7] [--xair 0.2] <knee[:es:pt:xair]> ...   frequency path = the record (a lower voltage unloads the grid: the real fall is slightly later)"""
import argparse, os, sys, numpy as np
from legacy_out import load
import fall_err as fe
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("k0", type=float); ap.add_argument("cases", nargs="+"); ap.add_argument("--fig"); ap.add_argument("--xs", type=float, default=4.); ap.add_argument("--xc", type=float, default=3.); ap.add_argument("--es", type=float, default=95.); ap.add_argument("--pt", type=float, default=40.7); ap.add_argument("--xair", type=float, default=.2); a = ap.parse_args()
LP = dict(WAN=3.2, SCE=3.4, MAD=6.0, CAT=4.2, N=4.0, CYL=1.6, VAL=2.6, ARA=1.2, CAR=0.0, PT=6.)
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], a.run), "v2"); r = np.asarray(t, float) - 12; w = r > 79.5; r = r[w]; n = int(round(.06 / np.median(np.diff(r)))); sm = lambda x: np.convolve(x, np.ones(n) / n, "same")
bus = [k[2:-3] for k in c if k.startswith("V_") and k.endswith("[1]")]; V = {b: np.sqrt(sm(sum(np.asarray(c[f"V_{b}[{i}]"], float)[w] ** 2 for i in (1, 2, 3)))) for b in bus}
W = np.array([np.asarray(c[k], float)[w] for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")]); f = np.median(W, 0) * 50 / (100 * np.pi)
B = [b for b in LP if b in V and LP[b] > 0]; print("buses used:", B, "| all:", bus); tot = sum(LP[b] for b in B if b != "PT")
def qc(v, S, k, x):
    F = v / 400 / (f / 50); al = np.arcsin(np.clip(k / np.maximum(F, 1e-3), -1, 1)); I = np.where(F > k, 2 * F / (np.pi * x) * (np.pi / 2 - al - np.sin(2 * al) / 2), 0); return S * 1e3 * I * v / 400
def S(b, es, pt): return pt if b == "PT" else es * LP[b] / tot
q0 = {b: qc(V[b], S(b, a.es, a.pt), a.k0, a.xair) for b in B}; D = lambda: np.arange(0)
g = np.arange(80.5, min(83.7, r[-1] - .06), .01); m = np.interp(g, *fe.MV); X = (82, 82.5, 83, 83.5, 83.7)
print("report           ", *(f"{np.interp(x, *fe.MV):5.0f}" for x in X)); print(f"record {a.k0:4.2f}      ", *(f"{np.interp(x, r, V['CAR']):5.0f}" if x < r[-1] - .06 else "    -" for x in X), f"  err {np.sqrt(np.mean((np.interp(g, r, V['CAR']) - m) ** 2)):5.1f} kV   core Gvar at 83: {sum(np.interp(83, r, q0[b]) for b in B) / 1e3:.1f}")
P = [(f"PSCAD run, knee {a.k0:g}", V["CAR"])]
for z in a.cases:
    p = [float(x) for x in z.split(":")]; k, es, pt, x = p + [a.es, a.pt, a.xair][len(p) - 1:]; v = dict(V)
    for _ in range(60):
        dq = {b: qc(v[b], S(b, es, pt), k, x) - q0[b] for b in B}; s = sum(dq.values())
        for b in B: v[b] = .8 * v[b] + .2 * (V[b] - (a.xs * dq[b] + a.xc * s) / 400)
        v["CAR"] = V["CAR"] - (a.xs * .5 * (dq.get("SCE", 0) + dq.get("WAN", 0)) + a.xc * s) / 400
    print(f"{z:16s} ", *(f"{np.interp(q, r, v['CAR']):5.0f}" if q < r[-1] - .06 else "    -" for q in X), f"  err {np.sqrt(np.mean((np.interp(g, r, v['CAR']) - m) ** 2)):5.1f} kV   core Gvar at 83: {sum(np.interp(83, r, dq[b] + q0[b]) for b in B) / 1e3:.1f}")
    P.append((f"offline estimate, knee {z}", v["CAR"]))
if a.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    F, A = plt.subplots(figsize=(9, 5)); q = (r > 80) & (r < r[-1] - .06); A.plot(*fe.MV, "k", lw=3, label="Measured (Final Report Fig 3-7b)")
    for (l, y), c_ in zip(P, ["#0072B2", "#009E73", "#E69F00"]): A.plot(r[q], y[q], color=c_, lw=1.8, ls="-" if l[0] == "P" else "--", label=l)
    A.set_xlim(80, 84.5); A.set_ylim(340, 500); A.set_xlabel("Time after 12:32:00 [s]"); A.set_ylabel("Carmona 400 kV bus [kV]"); A.grid(alpha=.25); A.legend(frameon=False, loc="lower left"); F.tight_layout(); F.savefig(a.fig, dpi=130)
