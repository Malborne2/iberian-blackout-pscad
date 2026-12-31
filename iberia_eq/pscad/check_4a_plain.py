"""Does Badajoz 4a (646.67 MW, Vt1 1.0703, Tt1 11 s, Trel 0.15 s) operate as a plain relay after r 76? (paper 2026-12-31)
The relay input is the recorded VDF lagged by Trel: v112ge2b up to r 76, then a run from that snapshot (the signal does not
depend on 4a's compare until 4a operates). usage: python check_4a_plain.py <run record from v112ge2b>"""
import sys, numpy as np
from scipy.signal import lfilter
import v112_run as v
def rd(n):
    t, c = v.load(f"{v.W}/v2_runs/{n}", "v2"); t = np.asarray(t); return t - 12, {k: np.asarray(c[f"RES_Plant({k}):VDF"], float)[:len(t)] for k in range(21)}
ra, A = rd("v112ge2b"); rb, B = rd(sys.argv[1])
g = np.arange(rb[0], rb[0] + 0.045, 0.001)
j = min(range(21), key=lambda k: np.sqrt(np.mean((np.interp(g, ra, A[3]) - np.interp(g, rb, B[k])) ** 2)))   # channel 3 = 4a in v112ge2b (sec 448)
gap = np.sqrt(np.mean((np.interp(g, ra, A[3]) - np.interp(g, rb, B[j])) ** 2))
r = np.concatenate([ra[ra < rb[0]], rb]); y = np.concatenate([A[3][ra < rb[0]], B[j]])
dt = float(np.median(np.diff(r))); al = dt / (0.15 + dt); y = lfilter([al], [1, al - 1], y, zi=[y[0] * (1 - al)])[0]
print(f"{sys.argv[1]}: 4a channel {j} (join difference {gap:.5f} pu), sample step {dt * 1000:.2f} ms")
run = 0.0; start = trip = None
for i in range(len(y)):
    if r[i] < 1.0: continue
    if y[i] >= 1.0703: start = r[i] if run == 0 else start; run += dt
    else: run = 0.0
    if run >= 11.0: trip = r[i]; break
w = (r >= 65.57) & (r <= 76.57)
print(f"plain relay operates at r {None if trip is None else round(float(trip), 3)} (pickup r {None if start is None else round(float(start), 3)})")
print(f"lowest signal r 65.57-76.57: {y[w].min():.5f} at r {r[w][np.argmin(y[w])]:.3f} (limit 1.0703)")
