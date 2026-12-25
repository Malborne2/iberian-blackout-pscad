r"""Part II P8B: small (rooftop) PV rides through (S36 sec 76; paper spec docs/PART2_SPECS_UNTESTED.md; [FR] p. 289 and p. 460).
The rooftop-PV latch of the 13 Spanish load buses (patch_pvfig480): PVs (0..1) grows with the voltage above PVr; lost power PVm = 0.00939374 x PVs
of the bus load. Here only the 13 PVm gains change: G = (1 - share) x 0.00939374 (share 1.0 -> 0, no rooftop PV lost). PV band (G 13.3333, PVo 0),
DSG driver compensation, load driver and Portugal unchanged. Values only (gain.G), so snapshots stay valid; dormant at r 0 (PVF 1.0000 in v76kb1).
usage: python iberia_eq\pscad\patch_pvm.py --pscx <case>\v2.pscx --share 1.0 [--dry]
"""
import argparse, sys
import xml.etree.ElementTree as ET
PVM = 0.00939374
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--share", type=float, required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
if not 0.0 <= a.share <= 1.0: sys.exit("patch_pvm: share must be in 0..1")
tree = ET.parse(a.pscx); root = tree.getroot(); m = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")), int(u.get("y")))
labs = {xy(u): pv(u)["Name"].get("value") for u in m.findall("User") if u.get("defn") == "master:datalabel"}
g = [u for u in m.findall("User") if u.get("defn") == "master:gain" and abs(float(pv(u)["G"].get("value")) - PVM) < 1e-9]
buses = []
for u in g:                                                         # input label PVs_<bus> sits 126 units left of the gain, same row
    x, y = xy(u); lab = labs.get((x - 126, y), "")
    if not lab.startswith("PVs_"): sys.exit(f"patch_pvm: gain at ({x}, {y}) has no PVs_ input label")
    buses.append(lab[4:])
if len(g) != 13: sys.exit(f"patch_pvm: expected 13 PVm gains (G {PVM}), found {len(g)}")
new = (1.0 - a.share) * PVM
for u in g: pv(u)["G"].set("value", f"{new:.8f}")
print(f"PVm gains {PVM} -> {new:.8f} (share {a.share:g}) on {len(g)} buses: {', '.join(sorted(buses))}")
if not a.dry: tree.write(a.pscx, encoding="utf-8", xml_declaration=True); print("written", a.pscx)
