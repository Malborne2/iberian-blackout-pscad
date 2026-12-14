r"""Load P voltage exponent alpha of the zone loads, value patch (RUNLOG S34c sec 58, agent claude-main). Signal blocks only: 0 nodes.

usage: python iberia_eq/pscad/patch_alpha.py --pscx <case>\v2.pscx --alpha 0.3 [--old 0.8] [--dry]
build_v2 exp_branch: R = G * VF^(2 - alpha) (x_power_y y = 2 - alpha, output label XR<load>, then a gain), alpha 0.8 = [FR] Table
4-23 load model #2 (equal residential / commercial / industrial mix). This sets y = 2 - alpha_new and G x vlf^(alpha_new - alpha_old),
so P at the base load-flow voltage (cal_s29/base_vk3_net.p, the voltages build_v2 normalised with) is unchanged (same method as patch_v8's Q exponent). Values only: valid from a snapshot restart,
but it changes the pre-event drift, so apply it from r 0 (stage B1), never mid-run (owner rule).
Why (fullnet_swing, S34c sec 58): alpha 0.3 puts the Iberia-CE slip and the export swing on the report (f<49 80.58 vs 80.62;
export peak 3,419 MW @ 80.58 vs 3,416 @ 80.54): less load relief in the slip dip. [inf] for sub-second dips power-electronic
(constant-power) load lowers the effective exponent below the slow-fitted 0.8; [FR] Table 4-23 industrial 0.18.
"""
import argparse, os, sys
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--alpha", type=float, required=True)
ap.add_argument("--old", type=float, default=0.8); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
LAB = {}
for u in us:
    if u.get("defn") == "master:datalabel": LAB.setdefault(xy(u), []).append(pv(u)["Name"].get("value"))
import pandapower as pp                                          # build_v2 normalised every load gain with the BASE load-flow voltages
_nb = pp.from_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cal_s29", "base_vk3_net.p")); pp.runpp(_nb)
VLF = dict(zip(_nb.bus.name, _nb.res_bus.vm_pu)); yold = f"{2 - a.old:.4f}"; n = 0
for u in [u for u in us if u.get("defn") == "master:x_power_y" and pv(u)["y"].get("value") == yold]:
    out = [s for s in LAB.get((xy(u)[0] + 2, xy(u)[1]), []) if s and s.startswith("XR")]
    if len(out) != 1: continue
    sig = out[0][1:]; bus = sig[len("RLoad_"):].replace("_", "-"); bus = bus if bus in VLF else bus.replace("-", "_")
    if bus not in VLF: raise SystemExit(f"no load-flow V for {sig} ({bus})")
    gains = [g for g in us if g.get("defn") == "master:gain" and out[0] in LAB.get((xy(g)[0] - 2, xy(g)[1]), [])]
    if len(gains) != 1: raise SystemExit(f"{len(gains)} gains read {out[0]}")
    pv(u)["y"].set("value", f"{2 - a.alpha:.4f}"); gq = pv(gains[0])["G"]; g0 = float(gq.get("value")); gq.set("value", f"{g0 * VLF[bus] ** (a.alpha - a.old):.6g}"); n += 1
print(f"load P exponent {a.old:g} -> {a.alpha:g} on {n} branches (gain x vlf^{a.alpha - a.old:+.2f})")
if n == 0:                                                       # S34c sec 67: an emergent stage copies the forced path's already
    ynew = f"{2 - a.alpha:.4f}"                                  # patched case; the same alpha there is not an error
    done = [u for u in us if u.get("defn") == "master:x_power_y" and pv(u)["y"].get("value") == ynew
            and any(s and s.startswith("XR") for s in LAB.get((xy(u)[0] + 2, xy(u)[1]), []))]
    if done: print(f"already at alpha {a.alpha:g} on {len(done)} branches: nothing to do"); sys.exit(0)
    sys.exit("no load P branches found (y = %s, label XR...)" % yold)
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
