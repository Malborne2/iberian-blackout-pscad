"""Granada limit for v112r: the test run's stage G signal (v112rG4p2b, channel = the plant that steps at r 57.208) shifted by
the difference of v112rk's and v112k's signals at the end of stage K. usage: python gra_new.py (claude-main 2027-01-02)"""
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def rec(tag):
    t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); r = np.asarray(t) - 12; return r, {k: np.asarray(x, float)[:len(r)] for k, x in c.items()}
al = .001 / .151; lag = lambda x: lfilter([al], [1, al - 1], x, zi=[x[0] * (1 - al)])[0]
g2, T = rec("v112rG4p2b"); k, A = rec("v112kb1"); q, B = rec("v112rkb1")
hit = [n for n, x in T.items() if n.endswith(":STGSH") and any(abs(g2[i + 1] - 57.208) < 0.01 for i in np.flatnonzero(np.diff(x) < -1e-3))]
assert len(hit) == 1, hit
ct = hit[0].replace("STGSH", "VDF"); ck = min((n for n in A if n.endswith(":VDF")), key=lambda n: abs(float(A[n][-1]) - float(T[ct][0])))
yt, yk, yq = T[ct], lag(A[ck]), lag(B["RES_Plant(0):VDF"])
s = float(yq[-1] - yk[-1]); dt = float(np.median(np.diff(g2)))
print(f"test {ct}, K {ck} (join {abs(float(A[ck][-1]) - float(T[ct][0])):.5f}); lagged at r 55: v112rk {yq[-1]:.5f}, v112k {yk[-1]:.5f}, shift {s:+.5f}; v112rk max r 1-55 {yq[q > 1].max():.5f}")
x = np.concatenate([yk[k < g2[0]], yt]); tx = np.concatenate([k[k < g2[0]], g2]); y = lag(x)[tx >= g2[0]]
def trip(vt):
    acc = 0.0
    for t, u in zip(g2, y):
        acc = acc + dt if u >= vt else 0.0
        if acc >= 0.5: return round(float(t), 3)
print("check, no shift, Vt1 1.0310: r", trip(1.0310), "(PSCAD 57.208)")
for vt in (1.0318, 1.0319, 1.0320, 1.0321, 1.0322, 1.0323, 1.0325): print(f"  Vt1 {vt:.4f}: predicted r {trip(vt - s)}")
