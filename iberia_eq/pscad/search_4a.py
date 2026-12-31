"""Badajoz 4a as a plain relay: Vt1 / Tt1 that operate at r 76.44 +-0.05 and stay within 0.2 s of that when the relay voltage is
shifted by +-s kV; widest s. Stored signal: v112kb1, v112ge2b, then run E (channel 0, 4a at r 76.567; after that the signal is
without 4a, so later operating times are approximate). (paper 2026-12-31) usage: python search_4a.py"""
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def rd(n, k):
    t, c = v.load(f"{v.W}/v2_runs/{n}", "v2"); r = np.asarray(t) - 12; return r, np.asarray(c[f"RES_Plant({k}):VDF"], float)[:len(r)]
parts = [rd("v112kb1", 2), rd("v112ge2b", 3), rd("v112ge2Cwc", 0)]      # 4a's channel in each record (sec 448, 450)
r = np.concatenate([p[0][p[0] < q] for p, q in zip(parts, (55.0, 76.001, 1e9))]); y = np.concatenate([p[1][p[0] < q] for p, q in zip(parts, (55.0, 76.001, 1e9))])
keep = r > 1.0; r, y = r[keep], y[keep]
dt = float(np.median(np.diff(r))); al = dt / (0.15 + dt); y = lfilter([al], [1, al - 1], y, zi=[y[0] * (1 - al)])[0]
step = 0.0001; U = np.round(np.arange(1.0550, 1.0900, step), 4); runs = []
for u in U:
    m = np.concatenate(([0], (y >= u).astype(np.int8), [0])); d = np.diff(m); a, b = np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1
    runs.append((r[a], r[b] - r[a]))
TT = np.round(np.arange(0.1, 16.001, 0.05), 2); T = np.full((len(U), len(TT)), np.nan)
for i, (start, length) in enumerate(runs):
    best = np.maximum.accumulate(length) if len(length) else length
    j = np.searchsorted(best, TT) if len(length) else np.full(len(TT), 0)
    ok = j < len(length); T[i, ok] = start[j[ok]] + TT[ok]
res = []
for i in range(len(U)):
    for k in range(len(TT)):
        if not abs(T[i, k] - 76.44) <= 0.05: continue
        n = 0
        while i - n - 1 >= 0 and i + n + 1 < len(U) and abs(T[i - n - 1, k] - 76.44) <= 0.2 and abs(T[i + n + 1, k] - 76.44) <= 0.2: n += 1
        res.append((n, -abs(T[i, k] - 76.44), float(U[i]), float(TT[k]), float(T[i, k])))
res.sort(reverse=True)
def show(x): n, _, u, tt, t = x; print(f"  Vt1 {u:.4f} Tt1 {tt:5.2f} s: operates r {t:.3f}, holds +-{n * step * 400:.2f} kV")
print("best:"); show(res[0]); second = next((x for x in res if abs(x[3] - res[0][3]) > 1.0), res[1]); print("second (Tt1 more than 1 s away):"); show(second)
print("widest per Tt1 band:")
for lo, hi in ((0.1, 1), (1, 3), (3, 6), (6, 9), (9, 12), (12, 16)):
    c = [x for x in res if lo <= x[3] < hi]
    if c: show(max(c))
i0 = int(np.argmin(abs(U - 1.0703))); k0 = int(np.argmin(abs(TT - 11.0))); print(f"present 1.0703 / 11 s: r {T[i0, k0]:.3f}; -0.0001 pu r {T[i0 - 1, k0]:.3f}, +0.0001 pu r {T[i0 + 1, k0]:.3f}, -0.001 r {T[i0 - 10, k0]:.3f}, +0.001 r {T[i0 + 10, k0]:.3f}")
