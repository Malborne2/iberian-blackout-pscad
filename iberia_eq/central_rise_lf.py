r"""Quasi-static check of the pre-event regional voltage rise (RUNLOG S34c sec 114, claude-main).
Applies the r 0 -> 76 drivers to the base LF (cal_grats/base_grats_net.p): RES (sgens with P > 0) reduced pro rata by 1.1 GW at
fixed power factor ([FR] Fig 3-7a ~1.1 GW lost by r 76) and Spanish load +317 MW constant P ([FR] p.122 event 1). Compares the
rise at MAD / VAL / BAD-TS / CAR / CAC / CYL with the central / northern synchronous units in voltage control (PV, as modelled)
or holding their reactive power (PQ, [FR] p.~30: conventional units absorbed less than required).
Report rises: La Cereal +23.7 (r 76), Olmedilla +15 (r 57), San Servan +13 (r 57), Carmona (WAN zone) ~+18 (r 76).
"""
import copy
import pandapower as pp
n0 = pp.from_pickle("cal_grats/base_grats_net.p"); N = dict(zip(n0.bus.index, n0.bus.name))
BUS = ("MAD", "VAL", "BAD-TS", "WAN", "CAC", "CYL")
def vk(n): return {b: n.res_bus.vm_pu[i] * n.bus.vn_kv[i] for i, b in N.items() if b in BUS}
def event(n):
    s = n.sgen[(n.sgen.p_mw > 0)]; k = 1 - 1100.0 / s.p_mw.sum()
    n.sgen.loc[s.index, "p_mw"] *= k; n.sgen.loc[s.index, "q_mvar"] *= k
    n.load["p_mw"] *= 1 + 317.0 / n.load.p_mw.sum()
    pp.runpp(n); return n
pp.runpp(n0); v0 = vk(n0)
def case(lab, pq):
    n = copy.deepcopy(n0)
    for i, g in n.gen.iterrows():
        if any(u in g["name"] for u in pq):                     # PV -> PQ at its base-case Q
            pp.create_sgen(n, g.bus, p_mw=g.p_mw, q_mvar=n0.res_gen.q_mvar[i], name=g["name"] + "_pq"); n.gen.at[i, "in_service"] = False
    n = event(n); v = vk(n)
    print(f"{lab:34s} " + "  ".join(f"{b} {v[b] - v0[b]:+5.1f}" for b in BUS))
case("all PV (as modelled)", [])
case("PQ: G4 G5 G7", ["G4 ", "G5 ", "G7 "])
case("PQ: G4 G5 G7 M1 M2", ["G4 ", "G5 ", "G7 ", "M1 ", "M2 "])
case("PQ: G1 G4 G5 G7 M1 M2 G8", ["G1 ", "G4 ", "G5 ", "G7 ", "M1 ", "M2 ", "G8 "])
case("PQ: all Spanish units + pumps", ["G1 ", "G2 ", "G3 ", "G4 ", "G5 ", "G6 ", "G7 ", "M1 ", "M2 "])
