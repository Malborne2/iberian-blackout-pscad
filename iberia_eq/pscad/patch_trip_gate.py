r"""The six bridge gates follow the combined trip (relay OR forced), not the relay alone (S36 sec 64, found by the paper session).
In RES_Plant the gates are g_k = h_k * EN with EN = 1 - TRIP1 (relay only); a forced trip (FORCE2) enters only TRIPSUM -> TRIP, so a forced plant
kept its gates on. The old plants survived because STGSH takes both current references to zero; a grid-forming plant (GFREL = 1: IDREF / IQREF
from gfmctl) or a P1 plant (Qmode 1: IQREF from the droop) does not. Fix: the six multiplier inputs read STGU1 (= 1 - TRIP, already computed
before the gates) instead of EN. A rename of six datalabels: no new storage, node or component, no loop (TRIP comes before the gates).
usage: python iberia_eq\pscad\patch_trip_gate.py --pscx <case>\v2.pscx [--defn RES_Plant] [--dry]   (exactly six labels or it stops)
"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--defn", default="RES_Plant", help="comma list of definitions to patch")
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
for dn in a.defn.split(","):
    d = [x for x in root.iter("Definition") if x.get("name") == dn]
    if not d: sys.exit(f"patch_trip_gate: no definition {dn}")
    sch = d[0].find("schematic"); xy = lambda u: (int(u.get("x")), int(u.get("y")))
    mults = {xy(u) for u in sch.findall("User") if u.get("defn") == "master:mult"}
    labs = [u for u in sch.findall("User") if u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "EN" and (xy(u)[0], xy(u)[1] - 36) in mults]
    if not labs and [u for u in sch.findall("User") if u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "STGU1" and (xy(u)[0], xy(u)[1] - 36) in mults]:
        print(f"{dn}: already patched"); continue
    if len(labs) != 6: sys.exit(f"patch_trip_gate: {dn}: {len(labs)} EN labels under a multiplier (expected 6)")
    if not [u for u in sch.findall("User") if u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "STGU1"]: sys.exit(f"{dn}: no STGU1 signal")
    for u in labs: pv(u)["Name"].set("value", "STGU1")
    print(f"{dn}: gate inputs EN -> STGU1 at {sorted(xy(u) for u in labs)}")
if not a.dry: tree.write(a.pscx, encoding="utf-8", xml_declaration=True); print("written", a.pscx)
