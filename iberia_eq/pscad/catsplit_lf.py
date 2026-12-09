r"""Load flow of the Catalonia split (S31 sec 104): CAT -> CAT (north: Barcelona, Vic, France tie, load) + CAT-S (Asco,
Vandellos: nuclear G2 / G3, the ARA and VAL corridors).

usage: python iberia_eq\pscad\catsplit_lf.py [--fit iberia_eq\corridor_x_fit_open_cs.csv]
Base: iberia_eq\cal_s29\base_vk3_net.p (the state build_v2 starts from). Changes: bus CAT-S; T G2 / T G3 high side -> CAT-S;
ARA-CAT -> ARA-CAT-S and CAT-VAL -> CAT-S-VAL with the reduced reactances (reduce_fullnet.py --open --cat-split 1.5);
new CAT-CAT-S and ARA-CAT lines (same R/X ratio, no charging: CAT internal charging stays in the CAT shunt).
Prints bus V / angle before and after, the angle change of every bus, and the corridor flows: the PSCAD patch
(patch_catsplit.py) moves G2 / G3 Ph0 by the CAT-S - CAT angle.
"""
import argparse, csv, os, copy, json
import pandapower as pp
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--fit", default=os.path.join(IEQ, "corridor_x_fit_open_cs.csv"))
ap.add_argument("--catls", type=float, default=0.0, help="S34 sec 14: share of the CAT bus load moved to CAT-S (patch_catload.py --f; offline key catls)")
ap.add_argument("--net-out", help="S34 sec 19: also save the solved pandapower net (pickle, in iberia_eq/pscad) for the RMS twin (case_v2 net_path)")
ap.add_argument("--out", default="catsplit_lf.json", help="sec 116: output file name (in iberia_eq/pscad); default the reference state"); a = ap.parse_args()
X = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(a.fit, encoding="utf-8"))}
net0 = pp.from_pickle(os.path.join(IEQ, "cal_s29", "base_vk3_net.p")); pp.runpp(net0)
net = copy.deepcopy(net0); BI = {n: i for i, n in zip(net.bus.index, net.bus.name)}
cs = pp.create_bus(net, vn_kv=400.0, name="CAT-S")
for i, t in net.trafo.iterrows():
    if t["name"] in ("T G2 Cat nuclear A", "T G3 Cat nuclear B"): net.trafo.at[i, "hv_bus"] = cs
def setx(i, x):
    ln = net.line.loc[i]; k = x / (ln.x_ohm_per_km * ln.length_km / ln.parallel)
    net.line.at[i, "x_ohm_per_km"] *= k; net.line.at[i, "r_ohm_per_km"] *= k
for i, ln in net.line.iterrows():
    fa, fb = net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]
    if {fa, fb} == {"ARA", "CAT"}: net.line.at[i, "to_bus" if fb == "CAT" else "from_bus"] = cs; setx(i, X[("ARA", "CAT-S")]); ara = i
    if {fa, fb} == {"CAT", "VAL"}: net.line.at[i, "from_bus" if fa == "CAT" else "to_bus"] = cs; setx(i, X[("CAT-S", "VAL")])
r_x = net.line.at[ara, "r_ohm_per_km"] / net.line.at[ara, "x_ohm_per_km"]
for nm, fb, tb in (("CAT-CAT-S", BI["CAT"], cs), ("ARA-CAT", BI["ARA"], BI["CAT"])):
    x = X[tuple(sorted((net.bus.name[fb], net.bus.name[tb])))]
    pp.create_line_from_parameters(net, fb, tb, length_km=1.0, r_ohm_per_km=r_x * x, x_ohm_per_km=x, c_nf_per_km=0.0, max_i_ka=10.0, name=nm)
if a.catls:                                                     # S34 sec 14: same P / Q share of every CAT load on CAT-S
    for i, ld in net.load[(net.load.bus == BI["CAT"]) & (net.load.name == "Load CAT")].iterrows():   # the zone load only (VLoad_CAT); not HVDC / pump
        pp.create_load(net, cs, p_mw=ld.p_mw * a.catls, q_mvar=ld.q_mvar * a.catls, name=f"{ld['name']} CAT-S")
        print(f"load {ld['name']}: {ld.p_mw:.0f} MW / {ld.q_mvar:.0f} Mvar, {a.catls:g} of it moved to CAT-S")
        net.load.at[i, "p_mw"] *= 1 - a.catls; net.load.at[i, "q_mvar"] *= 1 - a.catls
pp.runpp(net)
out = {}
print(f"{'bus':22s} {'V0':>7s} {'ang0':>7s} {'V':>7s} {'ang':>7s} {'dang':>6s}")
for i, n in zip(net.bus.index, net.bus.name):
    v, an = net.res_bus.vm_pu[i], net.res_bus.va_degree[i]
    v0, a0 = (net0.res_bus.vm_pu[i], net0.res_bus.va_degree[i]) if i in net0.bus.index else (float("nan"), float("nan"))
    out[n] = dict(vm=v, va=an); print(f"{n:22s} {v0:7.4f} {a0:7.2f} {v:7.4f} {an:7.2f} {an - a0 if a0 == a0 else 0:6.2f}")
for i, ln in net.line.iterrows():
    fa, fb = net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]
    if "CAT" in fa + fb: print(f"line {ln['name']:10s} {fa}->{fb}: X {ln.x_ohm_per_km * ln.length_km / ln.parallel:6.1f} ohm, P {net.res_line.p_from_mw[i]:7.0f} MW, Q {net.res_line.q_from_mvar[i]:6.0f} Mvar")
json.dump(out, open(os.path.join(HERE, a.out), "w"), indent=1); print(f"written {a.out}")
if a.net_out: pp.to_pickle(net, os.path.join(HERE, a.net_out)); print(f"written {a.net_out}")
