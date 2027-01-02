"""Voltage margin (trip moves >0.2 s) of two 4a settings; also the retune of Badajoz 4a (plain relay) from the signal of a G4a test: v112kb1 (r 0-55), the test's stage G (r 55-76) and its
running stage C. Vt1/Tt1 that operate at r 76.44 +-0.05; voltage margin = largest shift (kV) that keeps it within 0.1 s.
usage: python search_4a_g.py <case> ...   (claude-main 2027-01-02, paper's retune rule)"""
import sys
import numpy as np
from scipy.signal import lfilter
import v112_run as v
from r_trips_lib import out_channels
def rec(tag):
    t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); return np.asarray(t) - 12, c
ro, o = rec("v112ge2b"); _, d = v.lagged("v112ge2b", "v112ge2"); al0 = .001 / .151
for k, x in o.items():
    if k.endswith(":VDF"):
        x = np.asarray(x, float)[:len(ro)]
        if np.allclose(lfilter([al0], [1, al0 - 1], x, zi=[x[0] * (1 - al0)])[0], d["T_R2_Badajoz4a"]): ref = x; break
rk, ck = rec("v112kb1")
for case in sys.argv[1:]:
    rb, b = rec(case + "b"); i0 = ro < 55.5
    near = lambda c, r: min((k for k in c if k.endswith(":VDF")), key=lambda k: float(np.max(np.abs(np.interp(ro[i0 & (ro >= r[0])], r, np.asarray(c[k], float)[:len(r)]) - ref[i0 & (ro >= r[0])]))))
    ch = near(b, rb); chk = near(ck, rk)
    r = np.concatenate([rk[rk < 55.0], rb]); y = np.concatenate([np.asarray(ck[chk], float)[:len(rk)][rk < 55.0], np.asarray(b[ch], float)[:len(rb)]])
    s = out_channels(f"{v.W}/{case}/v2.gf81_x86", {ch})
    if ch in s:
        rc, yc = s[ch]; m = rc > r[-1]; r = np.concatenate([r, rc[m]]); y = np.concatenate([y, yc[m]])
    keep = r > 1.0; r, y = r[keep], y[keep]; g = np.arange(r[0], r[-1], 0.001); y = np.interp(g, r, y); r = g
    y = lfilter([al0], [1, al0 - 1], y, zi=[y[0] * (1 - al0)])[0]
    U = np.round(np.arange(1.0550, 1.0900, 0.0001), 4); TT = np.round(np.arange(0.1, 16.001, 0.05), 2); T = np.full((len(U), len(TT)), np.nan)
    for i, u in enumerate(U):
        m = np.concatenate(([0], (y >= u).astype(np.int8), [0])); e = np.diff(m); a, z = np.flatnonzero(e == 1), np.flatnonzero(e == -1) - 1
        if not a.size: continue
        best = np.maximum.accumulate(r[z] - r[a]); j = np.searchsorted(best, TT); ok = j < a.size; T[i, ok] = r[a][j[ok]] + TT[ok]
    def margin(i, k):
        n = 0
        while i - n - 1 >= 0 and i + n + 1 < len(U) and abs(T[i - n - 1, k] - 76.44) <= 0.1 and abs(T[i + n + 1, k] - 76.44) <= 0.1: n += 1
        return n
    res = sorted(((margin(i, k), -abs(T[i, k] - 76.44), float(U[i]), float(TT[k]), float(T[i, k])) for i in range(len(U)) for k in range(len(TT)) if abs(T[i, k] - 76.44) <= 0.05), reverse=True)
    def show(x): n, _, u, tt, t = x; i = int(np.argmin(abs(U - u))); k = int(np.argmin(abs(TT - tt))); print(f"  Vt1 {u:.4f} Tt1 {tt:5.2f} s: r {t:.3f}, +-{n * 0.04:.2f} kV, pick-up r {t - tt:.2f}")
    def trip(u, tt):
        m = np.concatenate(([0], (y >= u).astype(np.int8), [0])); e = np.diff(m); a, z = np.flatnonzero(e == 1), np.flatnonzero(e == -1) - 1
        j = np.flatnonzero(r[z] - r[a] >= tt); return (None, None) if not j.size else (round(float(r[a][j[0]]), 3), round(float(r[a][j[0]] + tt), 3))
    print(case, f"signal to r {r[-1]:.2f}")
    for vt, tt in ((1.0746, 9.67), (1.0731, 9.9)):
        t0 = trip(vt, tt); lim = {}
        for sign in (1, -1):
            n = 0
            while n < 2000:
                t = trip(vt - sign * (n + 1) * 0.005 / 400, tt)[1]
                if t is None or abs(t - t0[1]) > 0.2: break
                n += 1
            lim[sign] = (n * 0.005, trip(vt - sign * (n + 1) * 0.005 / 400, tt)[1])
        print(f"  {vt} / {tt}: pick-up, trip {t0}; voltage up {lim[1][0]:.3f} kV (then r {lim[1][1]}), down {lim[-1][0]:.3f} kV (then r {lim[-1][1]})")
    for lo, hi in ((0.1, 3), (3, 7), (7, 9), (9, 11), (11, 13), (13, 16)):
        c = [x for x in res if lo <= x[3] < hi]
        if c: show(max(c))
    for vt, tt in ((1.0746, 9.9), (1.0661, 12.4)):
        print(f"  present {vt} / {tt}: r {T[int(np.argmin(abs(U - vt))), int(np.argmin(abs(TT - tt)))]:.3f}")
