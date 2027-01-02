"""Granada relay signal (lagged, 0.151 s) in stage K records and the G records that follow; plain relay 0.5 s.
usage: python gra_chk.py (claude-main 2027-01-02: v112r2 stage G tripped Granada at r 55.43)"""
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def flag(rec, build, name):
    r, d = v.lagged(rec, build); return r, d[name]
def show(label, r, y):
    for a, b in ((30, 40), (40, 45), (45, 50), (50, 53), (53, 54), (54, 54.5), (54.5, 55.1)):
        m = (r >= a) & (r < b)
        if m.any(): print(f"  {label} r {a}-{b}: lowest {y[m].min():.5f}, highest {y[m].max():.5f}")
    for vt in (1.0310,):
        i = np.flatnonzero(y >= vt); j = np.flatnonzero((y < vt) & (r > 1))
        k = len(y) - 1
        if y[k] >= vt:
            while k > 0 and y[k - 1] >= vt: k -= 1
            print(f"  {label}: above {vt} without a break from r {r[k]:.3f} to the end r {r[-1]:.3f}")
        else: print(f"  {label}: below {vt} at the end (last value {y[-1]:.5f})")
for rec, build in (("v112rkb1", "v112rk"), ("v112kb1", "v112k")):
    r, y = flag(rec, build, "T_R1_Granada"); show(rec, r, y)
