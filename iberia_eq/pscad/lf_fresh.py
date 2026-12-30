"""New start load flow on the network as built (RUNLOG sec 55, agent claude-paper): every unit at its design power and at its old start voltage, new angles. Writes the json for patch_lfstate.py --new.
usage: python iberia_eq/pscad/lf_fresh.py <case folder> --out catsplit_lf_<name>.json [--res 0.9] [--net catsplit_net_ls25.p] [--old catsplit_lf_ls25.json]
Units sit at their 400 kV buses in PSCAD (step-up transformer inside the machine): one PV source per unit bus. The CE equivalents keep their voltage and angle and take the rest: the export to France is a result.
A second solution with the new angles held (as PSCAD does until the release at t 5 s) must give back the design powers."""
import argparse, json, math, os, re, warnings, xml.etree.ElementTree as ET
import numpy as np, pandapower as pp
warnings.filterwarnings("ignore"); H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("case"); ap.add_argument("--out"); ap.add_argument("--res", type=float); ap.add_argument("--load-k", type=float, default=1.0); ap.add_argument("--net", default="catsplit_net_ls25.p"); ap.add_argument("--old", default="catsplit_lf_ls25.json"); a = ap.parse_args()
us = [(u.get("defn") or "", {q.get("name"): (q.get("value") or "") for q in u.iter("param")}) for u in ET.parse(a.case + "/v2.pscx").getroot().iter("User")]; F = lambda s: float(s.split()[0])
old = json.load(open(os.path.join(H, a.old))); X = {p["Name"]: (2 * math.pi * 50 * F(p["Lp1"])) for d, p in us if d.endswith("pi_section")}
UN, CE = {}, []
for d, p in us:
    if d not in ("v2:SyncUnit", "v2:PumpUnit"): continue
    b = [k for k, s in old.items() if abs(math.radians(s["va"]) - F(p["Ph0"])) < 2e-6]
    if len(b) == 1: q = UN.setdefault(b[0], [0.0, F(p["V0"])]); q[0] += F(p["P0"])
    else: CE.append((F(p["P0"]), F(p["V0"]), math.degrees(F(p["Ph0"]))))
assert len(CE) == 2, f"{len(CE)} units without a bus"; CE.sort()
def scale_load(net, nm, k):
    """paper 2026-12-30 (v111): active load of the Spanish exp-load branches x k, as patch_loadk.py does in the case. Branch P = load - RES netted into it (build_v2.py)."""
    plant = {"BAD", "WAN"} | set(net.sgen.bus[net.sgen.name.str.match("RES ")].map(nm)) - {"MAD", "NW", "N", "CAT"}; tot = 0.0
    n0 = pp.from_pickle(os.path.join(H, a.net)); netted = {}
    for _, r in n0.sgen.iterrows():
        z = r["name"].split()[-1]
        if r["name"].startswith(("RES ", "DSP ")) and z not in plant: netted[z] = netted.get(z, 0.0) + r.p_mw
    for i, l in net.load.iterrows():
        z = l["name"].split()[-1]
        if not l["name"].startswith("Load ") or z.startswith(("PT", "MA-", "FR")) or z == "MA": continue
        d = (1 - k) * (l.p_mw - netted.get(z, 0.0)); net.load.at[i, "p_mw"] -= d; tot += d
    scale_load.removed = tot
def base():
    net = pp.from_pickle(os.path.join(H, a.net)); nm = net.bus.name; ix = {n: i for i, n in nm.items()}
    for tag, name in (("L11", "CAT-FR"), ("L17", "FR-N")): i = net.line.index[net.line.name == name][0]; l = net.line.loc[i]; net.line.loc[i, ["x_ohm_per_km", "r_ohm_per_km"]] *= X[tag] * l.parallel / (l.x_ohm_per_km * l.length_km)
    y2 = [F(p["Y2"]) for d, p in us if d == "master:upramp" and p.get("X1") == "0.3"]; f = (a.res or float(np.mean(y2))) / .9; g = net.sgen.name.str.startswith("RES") & ~net.sgen.bus.map(nm).isin(["MAD", "NW", "N", "CAT", "PT-N"])
    f = 1 - (1 - f) * 20590 / net.sgen.p_mw[g].sum(); net.sgen.loc[g, ["p_mw", "q_mvar"]] *= f
    net.sgen.drop(net.sgen.index[(net.sgen.name == "HVDC from ES") | net.sgen.name.str.match(r"E\d ")], inplace=True); net.gen.drop(net.gen.index, inplace=True); net.ext_grid.drop(net.ext_grid.index, inplace=True)
    if a.load_k != 1: scale_load(net, nm, a.load_k)
    fr = ix["FR"]
    for (p0, v, th), x, n in zip(CE, (X["L_CEW"], X["L_CEE"]), ("CEW", "CEE")): b = pp.create_bus(net, vn_kv=400.0, name=n); pp.create_line_from_parameters(net, fr, b, 1.0, x * .01, x, 0.0, 10.0, name=n); pp.create_ext_grid(net, b, vm_pu=v, va_degree=th, name=n); fr = b
    return net, nm, ix
def flow(net): f = {n: net.res_line.p_from_mw[net.line.index[net.line.name == n][0]] for n in ("CAT-FR", "FR-N")}; return f["CAT-FR"] - f["FR-N"]
net, nm, ix = base()
for b, (p, v) in UN.items(): pp.create_gen(net, ix[b], p_mw=p, vm_pu=v, name=b)
pp.runpp(net, calculate_voltage_angles=True, init="dc", max_iteration=60); A = {nm[i]: dict(vm=float(net.res_bus.vm_pu[i]), va=float(net.res_bus.va_degree[i])) for i in nm.index}; ex = flow(net); Q = dict(zip(net.gen.name, net.res_gen.q_mvar))
n2, _, ix2 = base()
for b, (p, v) in UN.items(): pp.create_ext_grid(n2, ix2[b], vm_pu=v, va_degree=A[b]["va"], name=b)
pp.runpp(n2, calculate_voltage_angles=True, init="dc", max_iteration=60); P2 = dict(zip(n2.ext_grid.name, n2.res_ext_grid.p_mw))
n3, _, ix3 = base()
for b, (p, v) in UN.items(): pp.create_ext_grid(n3, ix3[b], vm_pu=v, va_degree=old[b]["va"], name=b)
pp.runpp(n3, calculate_voltage_angles=True, init="dc", max_iteration=60); P3 = dict(zip(n3.ext_grid.name, n3.res_ext_grid.p_mw)); Q3 = dict(zip(n3.ext_grid.name, n3.res_ext_grid.q_mvar))
print(f"export to France: new angles {ex:.0f} (held {flow(n2):.0f}), old angles held {flow(n3):.0f} MW\nbus           design  new held  old held MW |  Q new  Q old Mvar | angle old -> new deg")
for b in sorted(UN, key=lambda k: -abs(P3[k] - UN[k][0])): print(f"{b:13s} {UN[b][0]:6.0f} {P2[b]:8.0f} {P3[b]:9.0f}    | {Q[b]:6.0f} {Q3[b]:6.0f}      | {old[b]['va']:7.2f} -> {A[b]['va']:7.2f}")
v = {b: 400 * (A[b]["vm"] - n3.res_bus.vm_pu[ix3[b]]) for b in old}; print("bus voltage new - old [kV], largest:", ", ".join(f"{b} {v[b]:+.2f}" for b in sorted(v, key=lambda k: -abs(v[k]))[:8]))
if a.load_k != 1: print(f"load factor {a.load_k:g}: {scale_load.removed:.1f} MW taken out; N bus voltage {400 * A['N']['vm']:.2f} kV")
if a.out: json.dump({b: A[b] for b in old}, open(os.path.join(H, a.out), "w", encoding="utf-8"), indent=1); print("written", a.out)
