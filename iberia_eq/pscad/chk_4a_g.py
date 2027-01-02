"""4a relay signal of a G4a test (stage G record + running stage C), found by its value at the common start (v112ge2b channel
of T_R2_Badajoz4a): plain-relay pick-up and operate time for some settings. usage: python chk_4a_g.py <case> (claude-main 2027-01-02)"""
import sys
import numpy as np
from scipy.signal import lfilter
import v112_run as v
from r_trips_lib import out_channels
case = sys.argv[1]
def load(tag):
    t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); r = np.asarray(t) - 12; return r, c
ro, o = load("v112ge2b"); _, d = v.lagged("v112ge2b", "v112ge2"); al0 = .001 / .151
ref = None
for k, x in o.items():
    if k.endswith(":VDF"):
        x = np.asarray(x, float)[:len(ro)]
        if np.allclose(lfilter([al0], [1, al0 - 1], x, zi=[x[0] * (1 - al0)])[0], d["T_R2_Badajoz4a"]): ref = x
rb, b = load(case + "b"); names = [k for k in b if k.endswith(":VDF")]
i0 = ro < 55.5
ch = min(names, key=lambda k: float(np.max(np.abs(np.asarray(b[k], float)[:i0.sum()] - ref[i0]))))
print("4a channel", ch, "difference to ge2b up to r 55.5:", round(float(np.max(np.abs(np.asarray(b[ch], float)[:i0.sum()] - ref[i0]))), 5))
s = out_channels(f"{v.W}/{case}/v2.gf81_x86", {ch})
r = rb; y = np.asarray(b[ch], float)[:len(rb)]
if ch in s:
    rc, yc = s[ch]; m = rc > r[-1]; r = np.concatenate([r, rc[m]]); y = np.concatenate([y, yc[m]])
dt = float(np.median(np.diff(r))); al = dt / (.15 + dt); y = lfilter([al], [1, al - 1], y, zi=[y[0] * (1 - al)])[0]
def trip(vt, tt):
    acc = 0.0; start = None
    for t, u in zip(r, y):
        if u >= vt:
            start = t if acc == 0 else start; acc += dt
            if acc >= tt: return round(float(start), 2), round(float(t), 3)
        else: acc = 0.0
    return None
print(f"signal to r {r[-1]:.2f}")
for vt, tt in ((1.0746, 9.9), (1.0703, 11.0), (1.0661, 12.4)): print(vt, tt, "(pick-up, operate):", trip(vt, tt))
for a, c in ((55, 60), (60, 65), (65, 70), (70, 76), (76, 78)):
    m = (r >= a) & (r < c)
    if m.any(): print(f"  r {a}-{c}: lowest {y[m].min():.5f}, mean {y[m].mean():.5f}")
print("ge2b lowest r 65-70:", round(float(d["T_R2_Badajoz4a"][(ro >= 65) & (ro < 70)].min()), 5), "mean", round(float(d["T_R2_Badajoz4a"][(ro >= 65) & (ro < 70)].mean()), 5))
