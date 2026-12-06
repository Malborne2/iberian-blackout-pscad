r"""Does the RES filter capacitor explain the high PSCAD settle voltages? (S30 sec 28)

usage: python iberia_eq\pscad\cal_cf_test.py [--tag v3a_settle] [--kcf 0.0587]
Hypothesis: RES_Plant sets IQREF = Kpf * IDREF on the inverter current (inside the module, IQREF_FF), so the
Rf-Cf filter (Cf = 0.001167 * S uF per phase at 400 kV -> Q = 0.0587 pu of S at 1 pu V) injects Q the load flow
does not have. Test: add a capacitive shunt of kcf * S per plant at its bus in the accepted pandapower state, rerun
the load flow, and compare its voltage rise with PSCAD - LF of the settle (cal_pre.py numbers, read here from the run).
"""
import argparse, os, re, sys, copy
import numpy as np
import pandapower as pp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu

ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="v3a_settle"); ap.add_argument("--kcf", type=float, default=0.0587)
ap.add_argument("--blog", default=os.path.join(HERE, "build_v3r_a.out")); a = ap.parse_args()
net = pp.from_pickle(os.path.join(HERE, "..", "cal_s29", "base_vk3_net.p")); key = lambda b: b.replace("-", "_").replace(" ", "_")
V0 = {key(n): 400 * v for n, v in zip(net.bus.name, net.res_bus.vm_pu)}
CF = {}
for ln in open(a.blog, errors="replace"):
    m = re.match(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)", ln.strip())
    if m: CF[m.group(2)] = CF.get(m.group(2), 0.0) + a.kcf * float(m.group(4))
n2 = copy.deepcopy(net); bid = dict(zip(n2.bus.name, n2.bus.index))
for b, q in CF.items(): pp.create_shunt(n2, bid[b], q_mvar=-q, p_mw=0.0, name=f"Cf {b}")
pp.runpp(n2, init="results", max_iteration=50)
# PSCAD loads are exponential (build_v2 ALPHA 0.8, BETA 4.1 on the zone loads named "Load ..."): fixed-point iteration
P0, Q0, VL = n2.load.p_mw.copy(), n2.load.q_mvar.copy(), net.res_bus.vm_pu
ex = n2.load["name"].str.startswith("Load ")
for it in range(30):
    vr = n2.res_bus.vm_pu.loc[n2.load.bus].values / VL.loc[n2.load.bus].values
    n2.load.loc[ex, "p_mw"] = (P0 * vr ** 0.8)[ex]; n2.load.loc[ex, "q_mvar"] = (Q0 * vr ** 4.1)[ex]
    pp.runpp(n2, init="results", max_iteration=50)
V1 = {key(n): 400 * v for n, v in zip(n2.bus.name, n2.res_bus.vm_pu)}
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag), "v2"); VP = {}
for ch in c:
    m = re.match(r"V_(.+)\[1\]$", ch)
    if m and m.group(1) in V0:
        r = pmu(t, *(c[f"V_{m.group(1)}[{j}]"] for j in (1, 2, 3))); s = (r["t"] >= 24) & (r["t"] <= 28); VP[m.group(1)] = r["V"][s].mean()
print(f"filter Q added: {sum(CF.values()):.0f} Mvar on {len(CF)} buses (kcf {a.kcf}); France ext_grid Q {net.res_ext_grid.q_mvar.iloc[0]:+.0f} -> {n2.res_ext_grid.q_mvar.iloc[0]:+.0f} Mvar")
print("bus        LF+Cf - LF   PSCAD - LF  [kV]")
d1, d2 = [], []
for b in sorted(VP):
    print(f"  {b:12s} {V1[b] - V0[b]:+6.2f}     {VP[b] - V0[b]:+6.2f}"); d1.append(V1[b] - V0[b]); d2.append(VP[b] - V0[b])
d1, d2 = np.array(d1), np.array(d2)
print(f"mean {d1.mean():+.2f} vs {d2.mean():+.2f} kV; correlation {np.corrcoef(d1, d2)[0, 1]:.2f}; rms of the difference {np.sqrt(np.mean((d1 - d2) ** 2)):.2f} kV")
