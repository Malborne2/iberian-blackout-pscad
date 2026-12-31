"""Why Granada trips early in the G4a tests: GRA relay voltage and first RES share drops of test a (stopped at r 57.8) against
v112ge2b (same snapshot time). (claude-main 2026-12-31) usage: python diag_g4a.py"""
import glob, os, re
import xml.etree.ElementTree as ET
import numpy as np
import v112_run as v

def channels(work):
    bf = work + "/v2.gf81_x86"; root = ET.parse(bf + "/v2.infx").getroot(); names = []
    for a in root.iter("Analog"):
        nm = re.sub(r"^Main\(0\)[:\\\\]", "", a.get("name")); d = int(a.get("dim", "1"))
        names += [nm] if d == 1 else [f"{nm}[{k + 1}]" for k in range(d)]
    out, k = {}, 0
    for f in sorted(glob.glob(bf + "/v2_[0-9][0-9].out")):
        with open(f) as fh: fh.readline(); n = len(fh.readline().split()) - 1
        for c in range(n):
            if k < len(names): out[names[k]] = (f, c + 1)
            k += 1
    return out

ch = channels(v.W + "/v112rG4a_a")
def new(name):
    f, c = ch[name]; a = np.genfromtxt(f, skip_header=1, usecols=[0, c], invalid_raise=False); return a[:, 0] - 12, a[:, 1]
t, old = v.load(v.W + "/v2_runs/v112ge2b", "v2"); r = np.asarray(t) - 12
names = [n for n in ch if re.match(r"(V_GRA|V_BAD|V_SCE)\[1\]|T_R1_Granada$", n) or re.match(r"RES_Plant\(\d+\):(VDF|STGSH)$", n)]
for bus in ("GRA", "BAD", "SCE"):
    A = [new(f"V_{bus}[{k}]") for k in (1, 2, 3)]; rn = A[0][0]; vn = np.sqrt(sum(a[1] ** 2 for a in A))
    vo = np.sqrt(sum(np.asarray(old[f"V_{bus}[{k}]"], float)[:len(r)] ** 2 for k in (1, 2, 3)))
    for q in (55.05, 55.2, 55.5, 56.0, 56.4, 56.5):
        a = vn[(rn > q - .05) & (rn < q + .05)].mean(); b = vo[(r > q - .05) & (r < q + .05)].mean()
        print(f"{bus} r {q:5.2f}: test {a:.2f} ge2b {b:.2f} diff {a - b:+.2f}")
rn, f = new("T_R1_Granada"); i = np.flatnonzero(f > 0.5); print("Granada flag r", round(float(rn[i[0]]), 3) if i.size else None)
drops = []
for n in ch:
    if re.match(r"RES_Plant\(\d+\):STGSH$", n):
        rn, s = new(n); i = np.flatnonzero(np.diff(s) < -1e-3)
        if i.size: drops.append((round(float(rn[i[0] + 1]), 3), n.split(":")[0]))
print("first share drops:", sorted(drops)[:5])
qn, q = new("RES_Plant(0):VDF"); ro, d = v.lagged("v112ge2b", "v112ge2"); old0 = d["T_R1_Granada"]
for x in (55.05, 55.5, 56.0, 56.04, 56.2, 56.4, 56.54):
    print(f"Granada VDF r {x}: test {qn.size and q[np.argmin(abs(qn - x))]:.5f}, ge2b lagged {old0[np.argmin(abs(ro - x))]:.5f}")
for thr in (1.0235, 1.0300, 1.03098, 1.0342):
    i = np.flatnonzero((q >= thr) & (qn >= 55.0)); print(f"test VDF first above {thr}: r {qn[i[0]]:.3f}" if i.size else f"never above {thr}")
four = [n for n in ch if n.endswith(":VDF") and abs(new(n)[1][np.argmin(abs(new(n)[0] - 55.05))] - d["T_R2_Badajoz4a"][np.argmin(abs(ro - 55.05))]) < 0.02]
qn, q = new("RES_Plant(3):VDF") if "RES_Plant(3):VDF" in four else new(four[0])
for x in (55.05, 55.5, 56.0, 56.4): print(f"4a VDF r {x}: test {q[np.argmin(abs(qn - x))]:.5f}, ge2b lagged {d['T_R2_Badajoz4a'][np.argmin(abs(ro - x))]:.5f}", four)
print("like with like: both raw and both lagged 0.15 s")
from scipy.signal import lfilter
gr = [n for n in old if n.endswith(":VDF") and np.allclose(lfilter([.001/.151], [1, .001/.151 - 1], np.asarray(old[n], float)[:len(r)], zi=[float(old[n][0]) * (1 - .001/.151)])[0], old0)]
oraw = np.asarray(old[gr[0]], float)[:len(r)]
dt = float(np.median(np.diff(qg_t := new("RES_Plant(0):VDF")[0]))); al = dt / (0.15 + dt); raw = new("RES_Plant(0):VDF")[1]
lg = lfilter([al], [1, al - 1], raw, zi=[raw[0] * (1 - al)])[0]
for x in (55.05, 55.5, 56.0, 56.04, 56.2, 56.4, 56.54):
    i = np.argmin(abs(qg_t - x)); j = np.argmin(abs(r - x))
    print(f"r {x}: raw test {raw[i]:.5f} ge2b {oraw[j]:.5f} | lagged test {lg[i]:.5f} ge2b {old0[j]:.5f}")
over = np.flatnonzero((lg >= 1.03098) & (qg_t > 55.3)); print("lagged test first above Vt1 after 55.3: r", round(float(qg_t[over[0]]), 3) if over.size else None, "; dt", dt)
