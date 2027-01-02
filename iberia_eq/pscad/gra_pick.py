"""Granada's Vt1 for v112r from the measurement run (paper 2027-01-02): relay input = v112rkb1 (r 0-55) + v112rgmab (r 55-58.5,
Granada unable to trip), lagged 0.151 s; plain relay. Wanted: trip at r 57.27 +-0.05, no trip before, dormant before r 55; widest
voltage margin (kV) before the trip moves by more than 0.3 s. The Granada channel is the one of the measurement's own build, and
its stage K partner is found by continuity at r 55. usage: python gra_pick.py [Tt1] (claude-main 2027-01-02)"""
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
TT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
def trip(vt):
    m = np.concatenate(([0], (y >= vt).astype(np.int8), [0])); e = np.diff(m); a, z = np.flatnonzero(e == 1), np.flatnonzero(e == -1) - 1
    j = np.flatnonzero(u[z] - u[a] >= TT) if a.size else []
    return None if not len(j) else (round(float(u[a][j[0]]), 3), round(float(u[a][j[0]] + TT), 3))
U = np.round(np.arange(1.0300, 1.0345, 0.00001), 5); T = [trip(v_) for v_ in U]
print(f"Tt1 {TT} s; lagged maximum r 1-55 {y[u <= 55].max():.5f}")
good = []
for i, (vt, p) in enumerate(zip(U, T)):
    if p is None or abs(p[1] - 57.27) > 0.05 or y[u <= 55].max() >= vt: continue
    lim = []
    for s in (1, -1):
        n = 0
        while 0 <= i + s * (n + 1) < len(U) and T[i + s * (n + 1)] is not None and abs(T[i + s * (n + 1)][1] - p[1]) <= 0.3: n += 1
        lim.append(n * 0.00001 * 400)
    good.append((min(lim), -abs(p[1] - 57.27), float(vt), p, lim))
for x_ in sorted(good, reverse=True)[:1]: print(f"best Vt1 {x_[2]:.5f}: pick-up r {x_[3][0]}, trip r {x_[3][1]}; Vt1 up {x_[4][0]:.3f} kV, down {x_[4][1]:.3f} kV before the trip moves > 0.3 s")
if not good: print("no Vt1 trips within r 57.27 +-0.05")
# the trip against the limit, in steps
last = None
for vt, p in zip(U, T):
    k = None if p is None else round(p[1], 1)
    if k != last: print(f"  from Vt1 {vt:.5f}: trip {None if p is None else p[1]}"); last = k
