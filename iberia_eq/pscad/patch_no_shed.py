r"""Part II C1B: load shedding (LFDD) blocked (S36 sec 73). Values only: the under-frequency compare of each LFDD load stage gets X = 0 Hz, so it
never picks up; no storage, node or component changes, so the r 76 snapshots stay valid. Dormant before r 76 anyway (f > 49.93 Hz).
Stages (build_v2.py ufstage, labels S<country><j>b; the threshold compare sits 36 units right of the stage's S<country><j>f label): Spain ES0-ES5 (49.0 ... 48.0 Hz) and Portugal PT0-PT5
(49.0 ... 48.0 Hz) are the LFDD load stages. Kept as they are: ES6 (pumps 49.3 Hz), PT6 (industry 49.2 Hz), PT7 / PT8 (DSO generation lost on frequency).
usage: python iberia_eq\pscad\patch_no_shed.py --pscx <case>\v2.pscx --on 1 [--dry]   (--on 0: no change)
"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--on", type=float, default=1.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
if a.on < 0.5: print("patch_no_shed: --on 0, no change"); sys.exit(0)
tree = ET.parse(a.pscx); root = tree.getroot(); m = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")), int(u.get("y")))
labs = {pv(u)["Name"].get("value"): xy(u) for u in m.findall("User") if u.get("defn") == "master:datalabel"}
cmps = {xy(u): u for u in m.findall("User") if u.get("defn") == "master:compare"}
want = {**{f"SES{j}b": t for j, t in enumerate((49.0, 48.8, 48.6, 48.4, 48.2, 48.0))}, **{f"SPT{j}b": t for j, t in enumerate((49.0, 48.8, 48.6, 48.4, 48.2, 48.0))}}
n = 0
for lab, thr in want.items():
    if lab not in labs: sys.exit(f"patch_no_shed: no label {lab}")
    fl = lab[:-1] + "f"                                            # the stage's sumjct output label; its compare sits 36 units to the right (rows wrap)
    if fl not in labs: sys.exit(f"patch_no_shed: no label {fl}")
    x, y = labs[fl]; u = cmps.get((x + 36, y))
    if u is None or abs(float(pv(u)["X"].get("value")) - thr) > 1e-6: sys.exit(f"patch_no_shed: {lab}: compare at ({x + 36}, {y}) not found or X != {thr}")
    pv(u)["X"].set("value", "0.0"); n += 1; print(f"  {lab}: {thr} Hz -> 0 (blocked)")
print(f"LFDD blocked: {n} load stages (ES0-5, PT0-5); pumps, industry and DSO generation stages unchanged")
if not a.dry: tree.write(a.pscx, encoding="utf-8", xml_declaration=True); print("written", a.pscx)
