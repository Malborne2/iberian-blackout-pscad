import sys, numpy as np
sys.path.insert(0, r"C:\PSCAD_work\claude-mac\repo\iberia_eq\pscad")
from legacy_out import load
run = sys.argv[1]
t, c = load(r"C:\PSCAD_work\claude-main\v2_runs\\" + run, "v2"); r = t - 12.0
print([k for k in c if "CAT" in k or "VPU" in k or "VF_" in k or k in ("MHV","PFR")][:40])
v = np.sqrt(sum(c[f"V_CAT[{k}]"] ** 2 for k in (1, 2, 3)))
dt = t[1] - t[0]
vpu = v / 400.0
print("dt", dt, "Vpu at r76", np.interp(76, r, vpu))
# meter 20 ms + realpole 20 ms, then clamp 0.5..1.5
def lag(x, T):
    y = np.empty_like(x); y[0] = x[0]; a = dt / (T + dt)
    for i in range(1, len(x)): y[i] = y[i-1] + a * (x[i] - y[i-1])
    return y
vm = lag(lag(vpu, 0.02), 0.02); vf = np.clip(vm, 0.5, 1.5)
mhv = c["MHV"]
p = 1000 * vpu ** 2 / vf ** 2 * mhv
w = int(0.02 / dt)
sm = lambda a: np.convolve(a, np.ones(w) / w, mode="same")
p2 = 1000 * (vpu / np.interp(76.2, r, vpu)) ** 2
print("  r     Vpu   VF    P_model(V^2/VF^2)  P_V2law  PFR")
for x in np.arange(79.0, 84.01, 0.25):
    print(f"{x:6.2f} {np.interp(x, r, sm(vpu)):5.2f} {np.interp(x, r, vf):5.2f} {np.interp(x, r, sm(p)):8.0f} {np.interp(x, r, sm(p2)):8.0f} {np.interp(x, r, sm(c['PFR'])):8.0f}")
k = (r > 79) & (r < 83.9)
print("P_model min / mean over r79-83.9:", sm(p)[k].min().round(), sm(p)[k].mean().round(), " fraction of time Vpu<0.5:", (vm[k] < 0.5).mean().round(2))
