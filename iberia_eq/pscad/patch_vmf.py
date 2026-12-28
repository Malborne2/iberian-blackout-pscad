"""Overvoltage stages 2 and 3 of every RES plant read the filtered relay voltage VMF, as stage 1 does, instead of the unfiltered VDF (RUNLOG sec 55, agent claude-paper).
usage: python iberia_eq/pscad/patch_vmf.py --pscx <case .pscx> [--dry]
Why: the 1 ms ripple (about +-0.006 pu) resets the stage-2 timer and picks up stage 3 early (sec 50, 53). VMF = first-order lag of the measured voltage, time constant Trel per plant.
Two labels at the inputs of the compares on Vt2 and Vt3 change from VDF to VMF. No component, node or signal is added; VMF is computed in every step, so it also acts after a restart. Set Trel of the area plants to 0.04 s."""
import argparse, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); d = next(x for x in root.iter("Definition") if x.get("name") == "RES_Plant"); us = list(d.iter("User")); par = lambda u, n: next((q for q in u.iter("param") if q.get("name") == n), None)
cmp = {par(u, "X").get("value"): (int(u.get("x")), int(u.get("y"))) for u in us if u.get("defn") in ("master:compare", "v2:cmphys") and par(u, "X").get("value") in ("Vt2", "Vt3")}; assert len(cmp) == 2, cmp
n = 0
for k, (x, y) in cmp.items():
    l = [u for u in us if u.get("defn") == "master:datalabel" and (int(u.get("x")), int(u.get("y"))) == (x - 36, y)]; assert len(l) == 1 and par(l[0], "Name").get("value") == "VDF", f"{k}: input label {[par(u, 'Name').get('value') for u in l]}"
    par(l[0], "Name").set("value", "VMF"); n += 1
print(f"{n} relay inputs VDF -> VMF (stages 2 and 3)")
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
