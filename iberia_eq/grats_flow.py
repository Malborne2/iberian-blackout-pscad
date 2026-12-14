r"""Why the GRA -> SE corridor (Huéneja -> Tabernas) carries too much in the pre-event base, and which area-preserving shifts
move it (RUNLOG S34c sec 63; agent claude-main / subagent).

usage: python iberia_eq/grats_flow.py [--net cal_grats/grats0_net.p] [--mw 100]

Reads a solved pp_v2 net (DUMP_NET of a GRATS=1 run; base_vk3_net.p works too, GRA-SE is then the corridor), prints
  1. the balance of SE, of the East area (VAL + SE + CAT) and the flows on every corridor touching them;
  2. the sensitivity of the corridor flow (GRA-TS -> SE, or GRA -> SE) to a 1-for-1 net-injection shift between two zones
     (inside one Fig 2-41 area, so area totals are unchanged), on the solved AC state, loads as solved (constant PQ):
     MW of shift per MW of corridor change, and the shift needed to reach Fig 2-4 (791 MW Huéneja -> Tabernas).
"""
import argparse, os, copy, warnings
import pandapower as pp
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--net", default=os.path.join("cal_grats", "grats0_net.p"))
ap.add_argument("--mw", type=float, default=100.0); ap.add_argument("--target", type=float, default=791.0)
a = ap.parse_args()
net = pp.from_pickle(os.path.join(HERE, a.net) if not os.path.isabs(a.net) else a.net); pp.runpp(net)
BN = dict(zip(net.bus.index, net.bus.name)); BI = {v: k for k, v in BN.items()}
TS = "GRA-TS" in BI
CF, CT = ("GRA-TS", "SE") if TS else ("GRA", "SE")


def flow(n, za, zb):
    s = 0.0
    for i, l in n.line.iterrows():
        f, t = BN[l.from_bus], BN[l.to_bus]
        if (f, t) == (za, zb): s += n.res_line.at[i, "p_from_mw"]
        elif (f, t) == (zb, za): s += n.res_line.at[i, "p_to_mw"]
    return s


def inj(n, z):
    """net injection at bus z (sgen + gen - load - shunt P), MW"""
    b = BI[z]
    return (n.res_sgen.p_mw[n.sgen.bus == b].sum() + n.res_gen.p_mw[n.gen.bus == b].sum() - n.res_load.p_mw[n.load.bus == b].sum())


print(f"corridor {CF}->{CT}: {flow(net, CF, CT):.0f} MW (Fig 2-4 Huéneja->Tabernas 791; Tabernas->Litoral 917)"
      + (f" | GRA->GRA-TS {flow(net, 'GRA', 'GRA-TS'):.0f} (Caparacena->Huéneja 428)" if TS else ""))
print("\n1. balances (MW, + = export)")
for z in ("SE", "VAL", "CAT", "GRA", "MAD"):
    b = BI[z]
    ld = net.res_load.p_mw[net.load.bus == b].sum(); sg = net.res_sgen.p_mw[net.sgen.bus == b].sum(); gn = net.res_gen.p_mw[net.gen.bus == b].sum()
    nb = [(BN[l.to_bus] if l.from_bus == b else BN[l.from_bus]) for _, l in net.line.iterrows() if b in (l.from_bus, l.to_bus)]
    # units behind step-up transformers
    tg = sum(net.res_trafo.p_hv_mw[i] for i, t in net.trafo.iterrows() if t.hv_bus == b) * -1
    print(f"  {z:4s} load {ld:6.0f}  RES+DSP+emb {sg:6.0f}  units {gn + tg:6.0f}  net {sg + gn + tg - ld:+6.0f} | "
          + "  ".join(f"->{o} {flow(net, z, o):+.0f}" for o in sorted(set(nb))))
E = ("VAL", "SE", "CAT")
print(f"  East area (VAL+SE+CAT) import over its corridors: " + "  ".join(
    f"{o}->{z} {flow(net, o, z):+.0f}" for z in E for o in ("MAD", "ARA", CF, "GRA", "FR") if abs(flow(net, o, z)) > 0.5))

print(f"\n2. sensitivity of {CF}->{CT} to a {a.mw:.0f} MW net-injection shift (from zone loses, to zone gains); MW needed for "
      f"{a.target:.0f}")
f0 = flow(net, CF, CT); need = a.target - f0
SHIFTS = [("GRA", z) for z in ("WAN", "SCE", "BAD", "CAC", "MAD")] + [("CAT", "SE"), ("CAT", "VAL"), ("VAL", "SE")] + \
         [("ARA", "CYL"), ("ARA", "N"), ("ARA", "NW")]
DSG = {n_.split()[-1]: i for i, n_ in zip(net.sgen.index, net.sgen.name) if n_.startswith("DSP ")}
for fz, tz in SHIFTS:
    n = copy.deepcopy(net)
    for z, d in ((fz, -a.mw), (tz, a.mw)):
        if z in DSG: n.sgen.at[DSG[z], "p_mw"] += d
        else: pp.create_sgen(n, BI[z], p_mw=d, q_mvar=0.0, name="probe")
    pp.runpp(n, init="results"); df = flow(n, CF, CT) - f0
    print(f"  {fz:>4s} -> {tz:<4s}: d flow {df:+6.1f} MW per {a.mw:.0f} MW  ({df / a.mw:+.3f})"
          + (f"  -> {need / (df / a.mw):+7.0f} MW of shift for {a.target:.0f}" if abs(df) > 0.5 else ""))
