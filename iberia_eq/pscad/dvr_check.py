"""Does the changed Kiq act after the restart? Waits for v108kb1 to reach t 22 and compares every SyncUnit DVR with v105kb1."""
import glob, os, sys, time, warnings
warnings.filterwarnings("ignore")
W = "C:/PSCAD_work/claude-main"; os.environ["PSCAD_WORK"] = W; sys.path.insert(0, W + "/w36/iberia_eq/pscad")
from legacy_out import load
import numpy as np
def rd(run, build):
    for d in (f"{W}/{build}/v2.gf81_x86", f"{W}/v2_runs/{run}"):
        if glob.glob(d + "/v2_*.out"): return load(d, "v2")
while True:
    try:
        a, b = rd("v105kb1", "v105k"), rd("v108kb1", "v108k")
        if a and b and b[0][-1] >= 22 and a[0][-1] >= 22: break
    except Exception: pass
    time.sleep(90)
ta, ca = a; tb, cb = b; T = np.arange(float(tb[0]) + 0.1, 22.0, 0.5)
for k in sorted(x for x in cb if x.endswith(":DVR")):
    x = np.interp(T, ta, ca[k]); y = np.interp(T, tb, cb[k]); d = float(np.max(np.abs(x - y)))
    if d > 1e-4: print(f"{k}: max diff {d:.5f}; change over t {T[0]:.1f}-22: v105 {x[-1] - x[0]:+.5f}, v108 {y[-1] - y[0]:+.5f}")
print("checked to t 22")
