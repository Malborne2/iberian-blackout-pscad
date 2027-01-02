"""Shift of v112rk's Granada and 4a signals against v112k at the end of stage K, and the Granada trip predicted from the test
run's stage G signal plus that shift. usage: python gra_fit.py (claude-main 2027-01-02)"""
import numpy as np
import v112_run as v
q, B = v.lagged("v112rkb1", "v112rk"); k, A = v.lagged("v112kb1", "v112k"); o, C = v.lagged("v102kb1", "v102k")
sh = {}
for f in ("T_R1_Granada", "T_R2_Badajoz4a"):
    mb, ma, mc = (float(s[f][t > t[-1] - .5].mean()) for t, s in ((q, B), (k, A), (o, C))); sh[f] = mb - ma
    g = np.arange(40, 55, 0.01); d = np.interp(g, q, B[f]) - np.interp(g, k, A[f])
    print(f"{f}: last 0.5 s mean v112rk {mb:.5f}, v112k {ma:.5f}, shift {mb - ma:+.5f} pu; shift r 40-55 {d.min():+.5f} to {d.max():+.5f}; max r 1-55 v112rk {B[f][q > 1].max():.5f}")
    if f == "T_R1_Granada": print(f"  paper sec 219 rule 1.0342 + (v112rk - v102k tail) = {1.0342 + mb - mc:.5f}")
g2, D = v.lagged("v112rG4p2b", "v112rG4p2"); y = D["T_R1_Granada"]
def trip(vt, tt=0.5):
    acc = 0.0; dt = float(np.median(np.diff(g2)))
    for t, u in zip(g2, y):
        acc = acc + dt if u >= vt else 0.0
        if acc >= tt: return round(float(t), 2)
s = sh["T_R1_Granada"]
for vt in (1.0318, 1.0320, 1.0321, 1.0322, 1.0324): print(f"Vt1 {vt:.4f}: predicted Granada trip r {trip(vt - s)}; dormant in K: {B['T_R1_Granada'][q > 1].max() < vt}")
