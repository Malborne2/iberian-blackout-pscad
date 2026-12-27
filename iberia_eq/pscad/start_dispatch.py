"""Offline start dispatch of a v2 build: every unit held at its load-flow voltage and angle (as PSCAD does until the release at t 5 s),
network and RES orders as built. Gives the power each unit then takes over as Pmec. Validated against stage-B records (RUNLOG sec 48).
usage: python iberia_eq/pscad/start_dispatch.py <case folder> [--rec <stage-B record>] [--fresh] [--res 0.9] [--line L_CEW=24.0 ...] [--net catsplit_net_ls25.p]
--res: order of all plants [pu] (default: as built, upramp Y2). --line: reactance in ohm (R/X kept). --fresh: new load flow with the design
powers P0 on this network instead of the old angles (the units' angles then follow the network)."""
import argparse, copy, math, os, re, sys, warnings, xml.etree.ElementTree as ET
import numpy as np, pandapower as pp
warnings.filterwarnings("ignore"); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("case"); ap.add_argument("--rec"); ap.add_argument("--fresh", action="store_true"); ap.add_argument("--res", type=float)
ap.add_argument("--line", nargs="*", default=[]); ap.add_argument("--net", default="catsplit_net_ls25.p"); a = ap.parse_args()
BUS = {"RT_4": "NW", "RT_10": "NW", "RT_11": "N", "RT_12": "CYL", "RT_5": "CYL", "RT_2": "CAT-S", "RT_3": "CAT-S", "BRKE3": "CAT", "RT_1": "CAC", "RT_7": "VAL", "RT_16": "VAL", "RT_14": "BAD", "RT_13": "SCE", "RT_15": "WAN", "RT_6": "GRA", "RT_8": "PT-N", "RT_9": "MA"}
B = a.case + "/v2.gf81_x86/"; s = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); calls = lambda n: [[v.strip() for v in x.split(",")] for x in re.findall(rf"CALL {n}\((.*?)\)\s*\n", s, flags=re.S)]
U = {x[0]: x for x in calls("SyncUnitDyn")}
X = {}
for u in ET.parse(a.case + "/v2.pscx").getroot().iter("User"):
    if (u.get("defn") or "").endswith("pi_section"): p = {q.get("name"): q.get("value") for q in u.iter("param")}; X[p["Name"]] = 2 * math.pi * 50 * float(p["Lp1"].split()[0])
X.update({k: float(v) for k, v in (z.split("=") for z in a.line)})
net = pp.from_pickle(os.path.join(H, a.net)); nm = net.bus.name; ix = {n: i for i, n in nm.items()}
def setx(name, x):
    i = net.line.index[net.line.name == name][0]; l = net.line.loc[i]; k = x * l.parallel / (l.x_ohm_per_km * l.length_km); net.line.loc[i, ["x_ohm_per_km", "r_ohm_per_km"]] *= k
for tag, name in (("L11", "CAT-FR"), ("L17", "FR-N")): setx(name, X[tag]) if tag in X else sys.exit(f"{tag} not found in case: {sorted(X)}")
if a.res is None:
    y2 = [float(p["Y2"]) for p in ({q.get("name"): (q.get("value") or "").split()[0] if q.get("value") else "" for q in u.iter("param")} for u in ET.parse(a.case + "/v2.pscx").getroot().iter("User") if u.get("defn") == "master:upramp") if p.get("X1") == "0.3"]
    f = float(np.mean(y2)) / 0.9
else: f = a.res / 0.9
g = net.sgen.name.str.startswith("RES") & ~net.sgen.bus.map(nm).isin(["MAD", "NW", "N", "CAT", "PT-N"])   # RES at these buses is netted into the loads, never scaled
f = 1 - (1 - f) * 20590 / net.sgen.p_mw[g].sum(); net.sgen.loc[g, ["p_mw", "q_mvar"]] *= f; RES = net.sgen.p_mw[g].sum()
net.sgen.drop(net.sgen.index[net.sgen.name == "HVDC from ES"], inplace=True)      # the PSCAD case has no HVDC infeed on the French side
net.ext_grid.drop(net.ext_grid.index, inplace=True)
for tag, x in (("RT_17", X["L_CEW"]), ("RT_18", X["L_CEE"])):
    b = pp.create_bus(net, vn_kv=400.0, name=tag); u = U[tag]
    pp.create_line_from_parameters(net, ix["FR"] if tag == "RT_17" else cew, b, 1.0, x * 0.01, x, 0.0, 10.0, name=tag)
    cew = b if tag == "RT_17" else cew
    pp.create_ext_grid(net, b, vm_pu=float(u[8]), va_degree=math.degrees(float(u[9])), name=tag)
if not a.fresh:                              # units pinned at the angles of the load flow the case was built from
    n0 = pp.from_pickle(os.path.join(H, a.net)); pp.runpp(n0); e = net.sgen.index[net.sgen.name.str.match(r"E\d ")]
    pin = {net.sgen.bus[i] for i in e} | set(net.gen.bus)
    net.sgen.drop(e, inplace=True); net.gen.drop(net.gen.index, inplace=True)
    for b in pin: pp.create_ext_grid(net, b, vm_pu=n0.res_bus.vm_pu[b], va_degree=n0.res_bus.va_degree[b], name=nm[b])
pp.runpp(net, calculate_voltage_angles=True, init="dc", max_iteration=50); P = {}
own = lambda b: next((nm[t.hv_bus] for _, t in net.trafo.iterrows() if t.lv_bus == b), net.bus.name[b])
E = {(net.ext_grid.name[i]): net.res_ext_grid.p_mw[i] for i in net.ext_grid.index}
for i in net.ext_grid.index:
    if not str(net.ext_grid.name[i]).startswith("PS-"): P[own(net.ext_grid.bus[i])] = P.get(own(net.ext_grid.bus[i]), 0) + net.res_ext_grid.p_mw[i]
des = {}; rec = {}
for k, u in U.items(): des[BUS.get(k, k)] = des.get(BUS.get(k, k), 0) + float(u[6])
if a.rec:
    t, c = load(a.rec, "v2"); r = t - 12; m = (r > 0) & (r < 1); od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(SyncUnit\(\d+\)):', open(B + "v2.map", encoding="latin-1").read())))
    for o, x in zip(od, calls("SyncUnitDyn")): rec[BUS.get(x[0], x[0])] = rec.get(BUS.get(x[0], x[0]), 0) + float((c[o + ":TMECH"][m] - c[o + ":DPGOV"][m]).mean()) * float(x[1])
iFR = {n: net.res_line.p_from_mw[net.line.index[net.line.name == n][0]] for n in ("CAT-FR", "FR-N")}
print(f"RES {RES:.0f} MW, X CAT-FR {X['L11']:.1f} FR-N {X['L17']:.1f} L_CEW {X['L_CEW']:.1f} | export to France {iFR['CAT-FR'] - iFR['FR-N']:.0f} MW" + (f" (record {c['PFR'][m].mean():.0f})" if a.rec else ""))
print("bus      design  offline  record")
for b in sorted(des, key=lambda q: -abs(P.get(q, 0) - des[q])): print(f"{b:8s} {des[b]:6.0f} {P.get(b, float('nan')):8.0f} {rec.get(b, float('nan')):7.0f}")
if a.fresh: print("fresh: Iberian units at design power by construction; new bus angles [deg]:", {nm[b]: round(net.res_bus.va_degree[b], 2) for b in nm.index if nm[b] in BUS.values() or nm[b] == "FR"})
ib = [b for b in des if not b.startswith("RT_1") and b != "MA"]; print(f"Iberia   {sum(des[b] for b in ib):6.0f} {sum(P.get(b, 0) for b in ib):8.0f} {sum(rec.get(b, 0) for b in ib):7.0f}")
