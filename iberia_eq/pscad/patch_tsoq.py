r"""Pre-event level trim: change of the fixed shunt susceptance at zone buses (RUNLOG S34 sec 212).
usage: python iberia_eq/pscad/patch_tsoq.py --pscx <case>\v2.pscx --dq WAN=-65,MAD=45      (Mvar at 400 kV / 50 Hz, + = more capacitive)
Why: v49 runs +2.4 kV high at Carmona from r 1 to r 55, a constant offset. The zones' reactive balance contains a fitted slack (Qdso, 7.5 Gvar; sec 160), so a trim of
< 1 % of it is calibration [fit]. It is put on CSH_<zone> (fixed C, not shed by LFDD) so that the shedding behaviour stays as built. No new part or node."""
import argparse, math, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dq", required=True); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); P = {}
for u in root.iter("User"):
    if u.get("defn") == "master:varrlc":
        q = {p.get("name"): p for p in u.iter("param")}
        if q["Name"].get("value", "").startswith("CSH_"): P[q["Name"].get("value")[4:]] = q["C"]
for kv in a.dq.split(","):
    z, dq = kv.split("="); c0 = float(P[z].get("value")) if z in P else sys.exit(f"no CSH_{z}"); c1 = c0 + float(dq) * 1e6 / (2 * math.pi * 50 * 400e3 ** 2) * 1e6
    if c1 <= 0: sys.exit(f"CSH_{z}: {c0} uF cannot take {dq} Mvar")
    P[z].set("value", f"{c1:.6g}"); print(f"CSH_{z}: {c0:g} -> {c1:.6g} uF ({float(dq):+g} Mvar)")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
