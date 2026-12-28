"""Slow voltage rise before the cascade with changed line reactances (RUNLOG sec 56, agent claude-paper). Same drivers as rise_droop_lf.py: southern RES -1.1 GW at fixed power factor, load +317 MW, times --k.
usage: rise_es.py <case> <es>   prints the rise per zone with units on constant voltage behind a droop D (sec 133: V = V0 - D (Q - Q0) / 100 MVA)."""
import sys, runpy, os, io, contextlib, copy, numpy as np, pandapower as pp
case, es = sys.argv[1], float(sys.argv[2]); H = os.path.dirname(os.path.abspath(__file__)); sys.argv = ["lf_trim.py", case, "--es", str(es)]
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(os.path.join(H, "lf_trim.py"))
net, UN = g["net"], g["UN"]; nm = net.bus.name; ix = {n: i for i, n in nm.items()}
q0 = {net.gen.name[i]: net.res_gen.q_mvar[i] for i in net.gen.index}; v0 = net.res_bus.vm_pu.copy(); p0 = net.gen.p_mw.copy()
for i in list(net.gen.index):
    b = net.gen.name[i]
    if b not in UN: pp.create_sgen(net, net.gen.bus[i], p_mw=0, q_mvar=q0[b], name="trim " + b); net.gen.drop(i, inplace=True)
S = net.sgen.name.str.startswith("RES") & net.sgen.bus.map(nm).isin(["WAN", "BAD", "CAC", "SCE", "GRA", "SE", "VAL", "ARA", "CYL", "PT-S", "BAD-TS", "WAN-TS"]); k = .75
f = 1 - 1100 * k / net.sgen.p_mw[S].sum(); net.sgen.loc[S, ["p_mw", "q_mvar"]] *= f; net.load.p_mw *= 1 + 317 * k / net.load.p_mw.sum()
# voltage response of the loads and of the shunts: linearised around the start state inside the fixed point (P ~ V^1.2, Q ~ V^6, trims ~ V^2)
pl, ql, qs = net.load.p_mw.copy(), net.load.q_mvar.copy(), net.sgen.q_mvar.copy(); T = net.sgen.name.str.startswith("trim "); lb, sb = net.load.bus, net.sgen.bus
pp.runpp(net, calculate_voltage_angles=True, init="dc", max_iteration=60); print("es", es, "solved after the drivers with units at start voltage")
for D in (0.003, 0.006, 0.01):
    n = copy.deepcopy(net); vs = n.gen.vm_pu.copy()
    for it in range(120):
        r = (n.res_bus.vm_pu / v0); n.load.p_mw = pl * r[lb].values ** 1.2; n.load.q_mvar = ql * r[lb].values ** 6; n.sgen.loc[T, "q_mvar"] = (qs * r[sb].values ** 2)[T]
        pp.runpp(n, calculate_voltage_angles=True, init="results", max_iteration=60); t = np.array([vs[i] - D * (n.res_gen.q_mvar[i] - q0[n.gen.name[i]]) / 100 for i in n.gen.index]); d = t - n.gen.vm_pu; n.gen.vm_pu += 0.1 * d
        if abs(d).max() < 1e-4: break
    print(f"es {es} D {D}: rise [kV]", " ".join(f"{b} {400 * (n.res_bus.vm_pu[ix[b]] - v0[ix[b]]):+.1f}" for b in ("MAD", "VAL", "WAN", "BAD", "GRA", "SCE", "CAC", "CYL", "CAT", "PT-S")), "it", it)
