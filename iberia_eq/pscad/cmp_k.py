"""Stage K of the new clean chain against v112rkb1: Granada and 4a relay signals (lagged 0.151 s) at r 50-55 (paper
2027-01-02: over 0.0001 pu, tell the paper before stage G). Channels of the new record by its own build (intact until stage G
is built); those of v112rkb1 by continuity (Granada RES_Plant(0), 4a RES_Plant(10), sec 465). usage: python cmp_k.py"""
import re, sys
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def rec(tag):
    t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); r = np.asarray(t) - 12; return r, {k: np.asarray(x, float)[:len(r)] for k, x in c.items()}
q, K = rec("v112rkb1"); n, N = rec("v112rq2b1"); _, d = v.lagged("v112rq2b1", "v112rq2")
al = .001 / .151; lag = lambda x: lfilter([al], [1, al - 1], x, zi=[x[0] * (1 - al)])[0]
g = np.arange(50.0, 55.0, 0.001); worst = 0.0
for f, ck in (("T_R1_Granada", "RES_Plant(0):VDF"), ("T_R2_Badajoz4a", "RES_Plant(10):VDF")):
    a = np.interp(g, q, lag(K[ck])); b = np.interp(g, n, d[f]); diff = float(np.max(np.abs(a - b))); worst = max(worst, diff)
    print(f"{f}: r 50-55 largest difference {diff:.6f} pu; max r 1-55 new {d[f][(n > 1) & (n <= 55)].max():.5f}, v112rkb1 {lag(K[ck])[(q > 1) & (q <= 55)].max():.5f}")
print("SAME" if worst <= 0.0001 else "DIFFERS"); sys.exit(0 if worst <= 0.0001 else 3)
