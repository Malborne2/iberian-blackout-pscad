"""Which channel of v112rkb1 is Granada / Badajoz 4a: matched to the v112k channels over r 0-20 (both from the same snapshot),
then their difference over stage K. usage: python gra_fit2.py (claude-main 2027-01-02: build-order mapping was not reliable)"""
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def rec(tag):
    t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); r = np.asarray(t) - 12; return r, {k: np.asarray(x, float)[:len(r)] for k, x in c.items() if k.endswith(":VDF")}
ro, O = rec("v112ge2b"); k, A = rec("v112kb1"); q, B = rec("v112rkb1"); _, d = v.lagged("v112ge2b", "v112ge2"); al = .001 / .151
lag = lambda x: lfilter([al], [1, al - 1], x, zi=[x[0] * (1 - al)])[0]
g = np.arange(1.0, 20.0, 0.01); G = np.arange(40.0, 55.0, 0.01)
for f in ("T_R1_Granada", "T_R2_Badajoz4a"):
    ref = next(n for n, x in O.items() if np.allclose(lag(x), d[f]))
    ch_k = min(A, key=lambda n: float(np.max(np.abs(np.interp(ro[(ro > 1) & (ro < 55.5)], k, A[n]) - O[ref][(ro > 1) & (ro < 55.5)]))))
    ranked = sorted((float(np.max(np.abs(np.interp(g, q, B[n]) - np.interp(g, k, A[ch_k])))), n) for n in B)
    ch_q = ranked[0][1]; a, b = lag(A[ch_k]), lag(B[ch_q]); df = np.interp(G, q, b) - np.interp(G, k, a)
    print(f"{f}: v112k {ch_k}, v112rk {ch_q} (match r1-20 {ranked[0][0]:.5f}, next {ranked[1][0]:.5f}); max r1-55 v112rk {b[q > 1].max():.5f}, v112k {a[k > 1].max():.5f}; difference r 40-55 {df.min():+.5f} to {df.max():+.5f}, tail {b[q > q[-1] - .5].mean() - a[k > k[-1] - .5].mean():+.5f}")
