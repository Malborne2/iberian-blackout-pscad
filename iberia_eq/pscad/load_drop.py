r"""Zone-load power of a run, per bus, by the built load law at the recorded bus voltage (RUNLOG S34 sec 2, agent claude-main).

usage: python iberia_eq\pscad\load_drop.py <run> [--at 79.5 80 80.5 80.75 81 81.25 81.5] [--ref 79.0] [--lv 0.7]
Law (build_v2 exp_branch, slip_centre_op.state lf2): P = P0 (V / v0)^2 (VF / v0)^-1.2 x M (VF = 20 ms filter of V clamped 0.5-1.5,
M = M_ES x PVF_CAT|MAD for Spain, M_PT for Portugal: UFLS and rooftop-PV factors from the record), P0 = pandapower load (cal_s29
base_vk3_net.p) less the netted RES of zones without a RES_Plant. V = 1-cycle PMU magnitude (pmu.py) filtered 20 ms.
Prints per bus the load MW and the change since --ref; splits the change into 'voltage' (M held at its --ref value) and 'UFLS / PV'
(the rest); 'lowV' = the part on buses below --lv pu. Answers: how much of the model's load drop in the slip comes from which buses
and from voltage vs shedding.
"""
import argparse, os, sys
import numpy as np
import pandapower as pp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", nargs="+", type=float, default=[79.5, 80.0, 80.5, 80.75, 81.0, 81.25, 81.5])
ap.add_argument("--ref", type=float, default=79.0); ap.add_argument("--lv", type=float, default=0.7); A = ap.parse_args()
net = pp.from_pickle(os.path.join(IEQ, "cal_s29", "base_vk3_net.p"))
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12.0
PZ = {"ARA", "BAD", "CAC", "CAT", "CYL", "GRA", "SCE", "VAL", "WAN", "SE", "PT-S", "MAD", "N", "NW", "PT-N"}   # (net_res: below)
# RES / DSP of zones without a RES_Plant are netted into the load (slip_centre_op.state lf2); the run's RES_Plant buses:
plant_buses = set()
for k in c:
    if k.startswith("RES_Plant") and k.endswith(":VD"): pass
net_res = {}
mapf = None
try:                                                    # same rule as slip_centre_op: zones listed in its lf2 line
    import re
    txt = open(os.path.join(HERE, "slip_centre_op.py"), encoding="utf-8").read()
except Exception: txt = ""
NETTED = {"MAD": 1237, "NW": 461, "N": 48, "CAT": 513, "PT-N": 1788}   # lf2 print on v26c4tc / v18 builds (S34 sec 2)
loads = []
for i, ld in net.load.iterrows():
    if not ld["name"].startswith("Load "): continue
    b = net.bus.name[ld.bus]; z = ld["name"].split()[-1]
    loads.append((b, ld.p_mw - (NETTED.get(z, 0.0) if z == b or z in NETTED else 0.0), net.res_bus.vm_pu[ld.bus]))
NB = lambda b: b.replace("-", "_")
V = {}
for b in {x[0] for x in loads}:
    k = f"V_{NB(b)}[1]"
    if k not in c: continue
    q = pmu(t, c[f"V_{NB(b)}[1]"], c[f"V_{NB(b)}[2]"], c[f"V_{NB(b)}[3]"], cycles=1)
    tt = q["t"] - 12.0; v = q["V"] / 400.0; dt_ = np.median(np.diff(tt)); a_ = min(1.0, dt_ / 0.02); vf = np.empty_like(v); vf[0] = v[0]
    for j in range(1, len(v)): vf[j] = vf[j - 1] + a_ * (v[j] - vf[j - 1])
    V[b] = (tt, v, vf)
ch = lambda n, x: float(np.interp(x, r, c[n])) if n in c else 1.0
def mult(b, x): return ch("M_PT", x) if b.startswith("PT") else 1.0 if b.startswith("MA") else ch("M_ES", x) * ch("PVF_CAT" if b == "CAT" else "PVF_MAD", x)
def P(b, p0, v0, x, mref=None):
    tt, v, vf = V[b]; vv = float(np.interp(x, tt, v)); ff = min(1.5, max(0.5, float(np.interp(x, tt, vf))))
    return p0 * (vv / v0) ** 2 * (ff / v0) ** -1.2 * (mult(b, x) if mref is None else mref), vv
rows = [(b, p0, v0) for b, p0, v0 in loads if b in V]
ref = {b: P(b, p0, v0, A.ref)[0] for b, p0, v0 in rows}; mref = {b: mult(b, A.ref) for b, _, _ in rows}
print(f"{A.run}: zone loads by the built law at the recorded PMU voltage; change since r {A.ref} [MW]; lowV = buses < {A.lv} pu")
print("   r    | " + " ".join(f"{b:>6s}" for b, _, _ in rows) + " |  total  voltage  UFLS/PV   lowV | sum at r")
for x in A.at:
    d = {}; dv = 0.0; lowv = 0.0; tot = 0.0
    for b, p0, v0 in rows:
        p, vv = P(b, p0, v0, x); pv_, _ = P(b, p0, v0, x, mref[b]); d[b] = p - ref[b]; dv += pv_ - ref[b]; tot += p
        if vv < A.lv: lowv += p - ref[b]
    print(f"  {x:6.2f} | " + " ".join(f"{d[b]:6.0f}" for b, _, _ in rows) + f" | {sum(d.values()):6.0f}  {dv:7.0f}  {sum(d.values()) - dv:7.0f} {lowv:6.0f} | {tot:6.0f}")
