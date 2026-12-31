"""Granada with the pick-up latched (patch_hyst: the timer keeps running until the voltage falls below 0.95 x Vt1), on the stored
relay signal v112kb1 (r 1-55) then v112ge2b, 0.15 s lag. (claude-main 2026-12-31) usage: python hyst_gra.py"""
import numpy as np
from scipy.signal import lfilter
import v112_run as v
def rd(n, b):
    t, c = v.load(f"{v.W}/v2_runs/{n}", "v2"); r = np.asarray(t) - 12
    r2, d = v.lagged(n, b)
    return r2, d["T_R1_Granada"]
(a, x), (b, y) = rd("v112kb1", "v112k"), rd("v112ge2b", "v112ge2")
r = np.concatenate([a[a < 55], b[b >= 55]]); s = np.concatenate([x[a < 55], y[b >= 55]]); k = r > 1; r, s = r[k], s[k]
def trip(vt, latch):
    dt = float(np.median(np.diff(r))); on = False; acc = 0.0
    for t, u in zip(r, s):
        on = u >= vt or (latch and on and u >= 0.95 * vt)
        acc = acc + dt if on else 0.0
        if acc >= 0.5: return round(float(t), 3)
for vt in (1.0305, 1.03098, 1.0310, 1.0311, 1.0312, 1.0313, 1.0315, 1.0320):
    print(f"Vt1 {vt:.5f}: plain r {trip(vt, False)}, latched r {trip(vt, True)}")
