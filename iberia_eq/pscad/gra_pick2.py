"""Granada's Vt1 for v112r from the measurement run (paper 2027-01-02): relay input = v112rkb1 (r 0-55) + v112rgmab (r 55-58.5,
Granada unable to trip), lagged 0.151 s; plain relay. Wanted: trip at r 57.27 +-0.05, no trip before, dormant before r 55; widest
voltage margin (kV) before the trip moves by more than 0.3 s. The Granada channel is the one of the measurement's own build, and
its stage K partner is found by continuity at r 55. Scans limit and delay. usage: python gra_pick2.py (claude-main 2027-01-02)"""
import re, sys
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def rec(tag):
    t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); r = np.asarray(t) - 12; return r, {k: np.asarray(x, float)[:len(r)] for k, x in c.items()}
bf = f"{v.W}/v112rgma/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
cl = [[x.strip().strip("'") for x in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
cg = next(o for o, a in zip(order, cl) if a[2] == "T_R1_Granada") + ":VDF"
q, K = rec("v112rkb1"); g, G = rec("v112rgmab"); first = float(G[cg][0])
ranked = sorted((abs(float(x[-1]) - first), n) for n, x in K.items() if n.endswith(":VDF")); ck = ranked[0][1]
t = np.concatenate([q[q < g[0]], g]); x = np.concatenate([K[ck][q < g[0]], G[cg]])
print(f"G {cg}, K {ck} (join {ranked[0][0]:.5f}, next {ranked[1][0]:.5f} {ranked[1][1]}); steps K {np.median(np.diff(q)) * 1000:.3f} ms, G {np.median(np.diff(g)) * 1000:.3f} ms; to r {t[-1]:.2f}; flag Granada max {G['T_R1_Granada'].max():g}")
u = np.arange(1.0, t[-1], 0.001); y = np.interp(u, t, x); al = .001 / .151; y = lfilter([al], [1, al - 1], y, zi=[y[0] * (1 - al)])[0]
U = np.round(np.arange(1.0300, 1.0370, 0.00001), 5); TTs = np.round(np.arange(0.1, 2.51, 0.01), 2)
T = np.full((len(U), len(TTs)), np.nan)
for i, vt in enumerate(U):
    m = np.concatenate(([0], (y >= vt).astype(np.int8), [0])); e = np.diff(m); a, z = np.flatnonzero(e == 1), np.flatnonzero(e == -1) - 1
    if not a.size: continue
    best = np.maximum.accumulate(u[z] - u[a]); j = np.searchsorted(best, TTs); ok = j < a.size; T[i, ok] = u[a][j[ok]] + TTs[ok]
early = y[u <= 55].max()
def margin(i, k, s):
    n = 0
    while 0 <= i + s * (n + 1) < len(U) and abs(T[i + s * (n + 1), k] - T[i, k]) <= 0.3: n += 1
    return round(n * 0.00001 * 400, 3)
res = []
for i, vt in enumerate(U):
    for k, tt in enumerate(TTs):
        if abs(T[i, k] - 57.27) <= 0.05 and vt > early:
            up, dn = margin(i, k, 1), min(margin(i, k, -1), round((vt - early) * 400, 3))
            res.append((min(up, dn), -abs(T[i, k] - 57.27), float(vt), float(tt), float(T[i, k]), up, dn))
res.sort(reverse=True)
def show(x): print(f"  Vt1 {x[2]:.5f} Tt1 {x[3]:.2f} s: trip r {x[4]:.3f}; Vt1 up {x[5]:.3f} kV, down {x[6]:.3f} kV (down also limited by dormancy before r 55)")
print(f"lagged maximum r 1-55 {early:.5f}; best overall:"); [show(x) for x in res[:1]]
for lo, hi in ((0.1, 0.3), (0.3, 0.6), (0.6, 0.9), (0.9, 1.2), (1.2, 1.6), (1.6, 2.51)):
    c = [x for x in res if lo <= x[3] < hi]
    print(f"Tt1 {lo}-{hi}:", end="" if c else " none\n")
    if c: show(c[0])
