r"""Change the France source impedance of a built v2 case, value only (S30 sec 27). Project must not be loaded.

usage: python iberia_eq\pscad\set_frz.py --pscx <v2.pscx> --z 7 [--phi 85]
build_v2.py places France as source3 (Type 4, Z1 20 ohm at 85 deg) with the EMF E = V_FR + sqrt(3) Z I_lf, rotated by
--fr-dang. To keep the same pre-event tie flow with another Z, the EMF is moved along the same current:
E_new = V_FR + (Z_new / Z_old) (E_old - V_FR), V_FR = the load-flow voltage of bus FR (cal_s29/base_vk3_net.p).
The map is unchanged (values only), so a snapshot of the old case can start it; the small flow mismatch settles in a
warm restart (P10.4). Prints the old and new source values.
"""
import argparse, os, re
import numpy as np, pandapower as pp

ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--z", type=float, required=True)
ap.add_argument("--phi", type=float, default=85.0); a = ap.parse_args()
net = pp.from_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cal_s29", "base_vk3_net.p"))
fr = net.bus.index[net.bus.name == "FR"][0]
Vf = 400.0 * net.res_bus.vm_pu[fr] * np.exp(1j * np.radians(net.res_bus.va_degree[fr]))
t = open(a.pscx, encoding="utf-8").read(); done = []
def num(s): return float(re.match(r"\s*([-+0-9.eE]+)", s).group(1))
def edit(m):
    blk = m.group(0)
    P = dict(re.findall(r'<param name="([^"]+)" value="([^"]*)"', blk))
    if "Z1" not in P or "Es" not in P or P.get("Imp") not in ("IMPEDANCE", "1"): return blk   # v2 has one source3: France
    z0 = num(P["Z1"]) * np.exp(1j * np.radians(num(P["Phi1"])))
    E0 = num(P["Es"]) * np.exp(1j * np.radians(num(P["Ph"])))
    z1 = a.z * np.exp(1j * np.radians(a.phi)); E1 = Vf + (z1 / z0) * (E0 - Vf)
    new = {"Z1": f"{a.z:g} [ohm]", "Phi1": f"{a.phi:g} [deg]", "Es": f"{abs(E1):.3f} [kV]", "Vm": f"{abs(E1):.3f} [kV]",
           "Ph": f"{np.degrees(np.angle(E1)):.4f} [deg]"}
    for k, v in new.items(): blk = re.sub(rf'(<param name="{k}" value=")[^"]*(")', rf"\g<1>{v}\g<2>", blk)
    done.append(f"Z {abs(z0):g} -> {a.z:g} ohm; E {abs(E0):.3f} kV {np.degrees(np.angle(E0)):+.4f} deg -> "
                f"{abs(E1):.3f} kV {np.degrees(np.angle(E1)):+.4f} deg (V_FR lf {abs(Vf):.2f} kV {np.degrees(np.angle(Vf)):+.3f} deg)")
    return blk
t = re.sub(r'<User [^>]*defn="master:source3".*?</User>', edit, t, flags=re.S)
if len(done) != 1: raise SystemExit(f"set_frz: expected 1 France source3, changed {len(done)}")
open(a.pscx, "w", encoding="utf-8").write(t); print(f"{a.pscx}: " + done[0])
