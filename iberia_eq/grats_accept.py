r"""Side-by-side acceptance numbers of solved pp_v2 nets (DUMP_NET), for the GRA-TS revision (RUNLOG S34c sec 63).

usage: python iberia_eq/grats_accept.py cal_s29/base_vk3_net.p cal_grats/grats0_net.p cal_grats/base_grats_net.p

Per net: Fig 2-41 area totals of the injections the dispatch knobs move (RES + DSP sgens, MW) and of demand (loads 'Load *',
MW), zone hub voltages against the pp_v2 Fig 2-4 targets (VT), GRA-TS voltage, the Fig 2-4 corridor flows. Area totals must
be equal between nets (shifts are zero-sum per area).
"""
import os, sys, warnings
import pandapower as pp
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
VT = {"GRA": 412, "WAN": 413, "BAD": 412, "CAC": 406, "SCE": 417, "MAD": 405, "CYL": 405, "NW": 405, "N": 409,
      "ARA": 410, "CAT": 400, "VAL": 413, "SE": 408, "PT-N": 398, "PT-S": 401}          # pp_v2.py VT
VB = {"BAD": "BAD-TS", "WAN": "WAN-TS"}
AREA = {"SW": ["WAN", "GRA", "SCE", "BAD", "CAC", "MAD"], "E": ["VAL", "SE", "CAT"], "N": ["CYL", "NW", "N", "ARA"]}   # pp_v2 DGRP
ZB = {"BAD-TS": "BAD", "WAN-TS": "WAN", "GRA-TS": "GRA"}
FL = [("CAC", "MAD", 3227), ("BAD", "CAC", 1850), ("VAL", "ARA", 0), ("CAC", "CYL", 1200), ("GRA", "SE", 900), ("GRA", "GRA-TS", 428),
      ("GRA-TS", "SE", 791)]
rows = {}
for f in sys.argv[1:]:
    n = pp.from_pickle(f if os.path.isabs(f) else os.path.join(HERE, f)); pp.runpp(n)
    BN = dict(zip(n.bus.index, n.bus.name)); V = {BN[b]: 400 * v for b, v in n.res_bus.vm_pu.items()}
    def flow(za, zb):
        s = 0.0
        for i, l in n.line.iterrows():
            a_, b_ = BN[l.from_bus], BN[l.to_bus]
            if (a_, b_) == (za, zb): s += n.res_line.at[i, "p_from_mw"]
            elif (a_, b_) == (zb, za): s += n.res_line.at[i, "p_to_mw"]
        return s
    r = {}
    for A, zs in AREA.items():
        r[f"RES+DSP {A}"] = sum(n.res_sgen.p_mw[i] for i, nm in n.sgen.name.items() if nm.startswith(("RES", "DSP"))
                                and ZB.get(BN[n.sgen.bus[i]], BN[n.sgen.bus[i]]) in zs)
        r[f"demand {A}"] = sum(n.res_load.p_mw[i] for i, nm in n.load.name.items() if nm.startswith("Load ") and nm.split()[-1] in zs)
    for z, t in VT.items(): r[f"V {VB.get(z, z)} ({t})"] = V[VB.get(z, z)]
    r["max |V err| kV"] = max(abs(V[VB.get(z, z)] - t) for z, t in VT.items())
    r["V GRA-TS (403 / 400.2)"] = V.get("GRA-TS", float("nan"))
    for a_, b_, t in FL: r[f"{a_}->{b_} ({t})"] = flow(a_, b_) if a_ in V and b_ in V else float("nan")
    rows[os.path.basename(f)] = r
keys = list(next(iter(rows.values())))
print(f"{'':28s}" + "".join(f"{k[:22]:>24s}" for k in rows))
for k in keys:
    print(f"{k:28s}" + "".join(f"{rows[c].get(k, float('nan')):24.1f}" for c in rows))
