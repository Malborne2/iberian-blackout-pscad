r"""Starting voltage of synchronous units (RUNLOG S34 sec 213): the pre-event 400 kV level of a zone.
usage: python iberia_eq/pscad/patch_v0.py --pscx <case>\v2.pscx --dv 621:-0.006,1035:-0.006      (P0:change of V0 [pu]; P0 must be unique)
Why: every unit starts as a voltage source at V0; its flux, and the Q-hold target sampled at t 11.5 s, follow from that. A shunt trim (patch_tsoq) is therefore taken up
by the units at start-up and leaves the level unchanged (v50a / v51a: Carmona +0.3 / -0.2 kV instead of -2.6 / -3.6). Cold stage only."""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dv", required=True); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); U = {}
for u in root.iter("User"):
    if (u.get("defn") or "").endswith(":SyncUnit"): q = {p.get("name"): p for p in u.iter("param")}; U.setdefault(float(q["P0"].get("value")), []).append(q)
for kv in a.dv.split(","):
    p0, dv = (float(x) for x in kv.split(":")); l = U.get(p0, [])
    if len(l) != 1: sys.exit(f"P0 {p0:g}: {len(l)} units")
    v = float(l[0]["V0"].get("value")); l[0]["V0"].set("value", f"{v + dv:.5f}"); print(f"P0 {p0:g}: V0 {v:.5f} -> {v + dv:.5f} pu ({dv * 400:+.1f} kV)")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
