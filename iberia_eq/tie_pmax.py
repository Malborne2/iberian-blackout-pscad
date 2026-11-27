r"""Static transfer limit Iberia -> France of the v2 equivalent (S30 sec 27).

usage: python iberia_eq\tie_pmax.py [--xsrc 20 10 5 0] [--step 100]
The PSCAD case puts France behind a source impedance (source3 Z1 20 ohm, 85 deg; build_v2.py) that the load flow
does not have (FR is the pandapower slack). This adds that impedance as a series element to a new slack bus FR_S and
raises an Iberian surplus (all Iberian loads scaled down in proportion), then a deficit (scaled up), until the load
flow fails. It prints the largest export and import reached (tie = lines CAT-FR + FR-N).
References (SOURCES sec 13): AC peak import 4,609 MW at 12:33:19.620 (the 90 deg stability angle), then a 5,587 MW
export swing; [FR] p.132: 5,440 MW export during the loss of synchronism. The real tie's limit was ~4.6-5.6 GW.
Bound only: generator Q limits are not modelled (PV buses hold voltage), and the dynamic limit seen from the machines
adds their transient reactances, so the PSCAD case slips lower (tst_f3: about 3.4 GW).
"""
import argparse, copy, os
import numpy as np, pandapower as pp

ap = argparse.ArgumentParser(); ap.add_argument("--xsrc", type=float, nargs="*", default=[20, 10, 5, 0])
ap.add_argument("--step", type=float, default=100.0); a = ap.parse_args()
SIGNS = ((+1, "export"), (-1, "import"))   # +1: Iberian loads scaled down (surplus), -1: scaled up (deficit)
base = pp.from_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cal_s29", "base_vk3_net.p"))
FR = int(base.bus.index[base.bus.name == "FR"][0])
TIE = [i for i in base.line.index if FR in (base.line.from_bus[i], base.line.to_bus[i])]
NONIB = {"FR"} | {n for n in base.bus.name if "Morocco" in n or n.startswith("MA")}

def export(net):
    """MW flowing from Iberia into bus FR over the tie lines."""
    s = 0.0
    for i in TIE:
        s += -net.res_line.p_from_mw[i] if net.line.from_bus[i] == FR else -net.res_line.p_to_mw[i]
    return s

for xs in a.xsrc:
    net = copy.deepcopy(base); eg = net.ext_grid.index[0]; vm = net.ext_grid.vm_pu[eg]
    if xs > 0:
        b2 = pp.create_bus(net, vn_kv=400.0, name="FR_S")
        zb = 400.0 ** 2 / 100.0                                       # ohm base for sn_mva 100
        pp.create_impedance(net, FR, b2, rft_pu=xs * np.cos(np.radians(85)) / zb, xft_pu=xs * np.sin(np.radians(85)) / zb, sn_mva=100.0)
        net.ext_grid.at[eg, "bus"] = b2
    ib = [i for i in net.load.index if net.bus.name[net.load.bus[i]] not in NONIB]
    p0 = net.load.p_mw[ib].copy(); P0 = p0.sum(); out = []
    for sg, word in SIGNS:
        best = None; d = 0.0
        while d < P0:
            net.load.loc[ib, "p_mw"] = p0 * (1.0 - sg * d / P0)
            try: pp.runpp(net, init="results" if best else "auto", max_iteration=30)
            except Exception: break
            best = (d, export(net)); d += a.step
        net.load.loc[ib, "p_mw"] = p0
        out.append(f"max {word} {abs(best[1]):6.0f} MW (Iberian {'surplus' if sg > 0 else 'deficit'} {best[0]:5.0f} MW)")
    print(f"source X {xs:5.1f} ohm: " + "; ".join(out))
