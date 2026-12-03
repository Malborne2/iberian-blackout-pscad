r"""Static slip-centre estimate of the Iberia - CE swing (S31 sec 106): bus voltages when the Iberian EMFs stand 180 deg
from the CE EMF, for the Catalonia-split network and lever variants.

usage: python iberia_eq\pscad\slip_centre_lf.py [--xd 0.3] [--var "name:key=scale,key=scale" ...]
keys: xiw (CE source X behind FR, base 14 ohm), catfr (CAT-FR tie X), nfr (FR-N tie X), aracs (ARA-CAT-S X), ccs (CAT-CAT-S X),
      csval (CAT-S-VAL X). Each variant scales those reactances (R alike).
Model: pandapower state of catsplit_lf.py (cal_s29/base_vk3_net.p + the split, reduce_fullnet.py --open --cat-split 1.5).
Synchronous units (net.gen, the embedded E1-E3 sgen) = EMF behind --xd pu on their rating (sn_mva; embedded P / 0.9);
RES sgen dropped (current-limited converters, little current in the dip); loads = constant admittance from the load flow;
France = ext_grid EMF behind X_IW (14 ohm, SOURCES sec 15). V(delta) = superposition of the CE and Iberian EMF parts.
Report reference ([FR] Fig 3-10, p.132): CAT (Can Jardi) follows Iberia; the minimum belongs at N / FR (Hernani swings).
"""
import argparse, copy, csv, os
import numpy as np, pandapower as pp
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--xd", type=float, default=0.3); ap.add_argument("--xiw", type=float, default=14.0)
ap.add_argument("--var", nargs="*", default=[]); ap.add_argument("--delta", type=float, default=180.0); a = ap.parse_args()
X = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(os.path.join(IEQ, "corridor_x_fit_open_cs.csv"), encoding="utf-8"))}

def split_net():                                                # as catsplit_lf.py
    net = pp.from_pickle(os.path.join(IEQ, "cal_s29", "base_vk3_net.p")); BI = {n: i for i, n in zip(net.bus.index, net.bus.name)}
    cs = pp.create_bus(net, vn_kv=400.0, name="CAT-S")
    for i, t in net.trafo.iterrows():
        if t["name"] in ("T G2 Cat nuclear A", "T G3 Cat nuclear B"): net.trafo.at[i, "hv_bus"] = cs
    def setx(i, x):
        ln = net.line.loc[i]; k = x / (ln.x_ohm_per_km * ln.length_km / ln.parallel)
        net.line.at[i, "x_ohm_per_km"] *= k; net.line.at[i, "r_ohm_per_km"] *= k
    for i, ln in net.line.iterrows():
        fa, fb = net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]
        if {fa, fb} == {"ARA", "CAT"}: net.line.at[i, "to_bus" if fb == "CAT" else "from_bus"] = cs; setx(i, X[("ARA", "CAT-S")]); net.line.at[i, "name"] = "ARA-CAT-S"; ara = i
        if {fa, fb} == {"CAT", "VAL"}: net.line.at[i, "from_bus" if fa == "CAT" else "to_bus"] = cs; setx(i, X[("CAT-S", "VAL")]); net.line.at[i, "name"] = "CAT-S-VAL"
    r_x = net.line.at[ara, "r_ohm_per_km"] / net.line.at[ara, "x_ohm_per_km"]
    for nm, fb, tb in (("CAT-CAT-S", BI["CAT"], cs), ("ARA-CAT", BI["ARA"], BI["CAT"])):
        x = X[tuple(sorted((net.bus.name[fb], net.bus.name[tb])))]
        pp.create_line_from_parameters(net, fb, tb, length_km=1.0, r_ohm_per_km=r_x * x, x_ohm_per_km=x, c_nf_per_km=0.0, max_i_ka=10.0, name=nm)
    return net

LINE = {"catfr": "CAT-FR", "nfr": "FR-N", "aracs": "ARA-CAT-S", "ccs": "CAT-CAT-S", "csval": "CAT-S-VAL"}
def run(name, sc):
    net = split_net()
    for k, s in sc.items():
        if k in LINE:
            i = net.line.index[net.line.name == LINE[k]][0]; net.line.at[i, "x_ohm_per_km"] *= s; net.line.at[i, "r_ohm_per_km"] *= s
    pp.runpp(net); Y = net._ppc["internal"]["Ybus"].toarray(); L = net._pd2ppc_lookups["bus"]; sb = net.sn_mva
    V = net.res_bus.vm_pu.values * np.exp(1j * np.radians(net.res_bus.va_degree.values)); V = dict(zip(net.res_bus.index, V))
    Ya = Y.copy(); inj_ce = np.zeros(len(Y), complex); inj_ib = np.zeros(len(Y), complex)
    for i, ld in net.load.iterrows():
        b = ld.bus; Ya[L[b], L[b]] += (ld.p_mw - 1j * ld.q_mvar) / sb / abs(V[b]) ** 2
    def emf(b, p, q, sn, iberia=True):
        y = 1 / (1j * a.xd * sb / sn); I = np.conj((p + 1j * q) / sb / V[b]); E = V[b] + I / y
        Ya[L[b], L[b]] += y; (inj_ib if iberia else inj_ce)[L[b]] += y * E
    for i, g in net.gen.iterrows(): emf(g.bus, net.res_gen.p_mw[i], net.res_gen.q_mvar[i], g.sn_mva)
    for i, g in net.sgen.iterrows():
        if str(g["name"]).startswith("E"): emf(g.bus, net.res_sgen.p_mw[i], net.res_sgen.q_mvar[i], g.p_mw / 0.9)
    for i, e in net.ext_grid.iterrows():
        b = e.bus; zb = net.bus.vn_kv[b] ** 2 / sb; y = 1 / (1j * a.xiw * sc.get("xiw", 1.0) / zb)
        I = np.conj((net.res_ext_grid.p_mw[i] + 1j * net.res_ext_grid.q_mvar[i]) / sb / V[b]); Ya[L[b], L[b]] += y; inj_ce[L[b]] += y * (V[b] + I / y)
    Z = np.linalg.inv(Ya); out = {"share": {}}
    # coupling share: of a unit's EMF transfer admittance (Kron-reduced to the EMF sources), the part that goes to CE
    src = [(f"{g['name']}", L[g.bus], 1 / (1j * a.xd * sb / g.sn_mva)) for _, g in net.gen.iterrows()] + \
          [(f"{g['name']}", L[g.bus], 1 / (1j * a.xd * sb / (g.p_mw / 0.9))) for _, g in net.sgen.iterrows() if str(g["name"]).startswith("E")]
    e = net.ext_grid.iloc[0]; src.append(("CE", L[e.bus], 1 / (1j * a.xiw * sc.get("xiw", 1.0) / (net.bus.vn_kv[e.bus] ** 2 / sb))))
    # transfer admittance between EMFs k, m (behind y_k, y_m): y_k y_m Z[bk, bm]
    for n, bk, yk in src[:-1]:
        t = {m: abs(yk * ym * Z[bk, bm]) for m, bm, ym in src if m != n}; out["share"][n] = t["CE"] / sum(t.values())
    # sec 106: first-instant pickup of a power loss spread over the southern buses, per unit of each EMF's rating (|y_k Z[b_k, d]| / y_k = |Z[b_k, d]|
    # scaled by y_k / rating; y_k ~ rating / xd, so the per-rating pickup is |Z[b_k, d]| up to a common factor), relative to the source mean
    d = [L[i] for i, n in zip(net.bus.index, net.bus.name) if n in ("WAN", "BAD", "SCE", "GRA")]
    pk = {n: abs(Z[bk, d].sum()) for n, bk, yk in src}; mu = np.mean([v for k, v in pk.items() if k != "CE"]); out["pick"] = {k: v / mu for k, v in pk.items()}
    for d in (0.0, a.delta):
        Vd = Z @ (inj_ce + inj_ib * np.exp(1j * np.radians(d)))
        out[d] = {n: abs(Vd[L[i]]) * net.bus.vn_kv[i] for i, n in zip(net.bus.index, net.bus.name) if net.bus.vn_kv[i] >= 300}
    return out

base = run("base", {})
sel = ["FR", "CAT", "CAT-S", "N", "ARA", "VAL", "MAD", "CYL", "NW", "PT-N"]
print(f"xd {a.xd} pu, delta {a.delta:g} deg; 400 kV bus voltages (kV): delta 0 (check) / delta {a.delta:g}")
print(f"{'variant':28s} " + " ".join(f"{b:>7s}" for b in sel))
print(f"{'base (d=0)':28s} " + " ".join(f"{base[0.0][b]:7.0f}" for b in sel))
for nm, o in [("base", base)] + [(v.split(":")[0], run(v, {k: float(s) for k, s in (x.split("=") for x in v.split(":")[1].split(","))})) for v in a.var]:
    print(f"{nm:28s} " + " ".join(f"{o[a.delta][b]:7.0f}" for b in sel))
    print(f"{'':28s} south-loss pickup / mean: " + ", ".join(f"{k.split(' ')[0]}{'-' + k.split(' ')[-1] if k.startswith('E') else ''} {v:.2f}" for k, v in o["pick"].items()))
    print(f"{'':28s} CE share of coupling: " + ", ".join(f"{k.split(' ')[0]}{'-' + k.split(' ')[-1] if k.startswith('E') else ''} {v:.2f}" for k, v in o["share"].items()))
print("PSCAD v18g2c at the r 81.4-81.5 trough (slip_centre.py): FR 103, CAT 15, CAT-S 22, N 237, ARA 199, VAL 305, MAD 329")
