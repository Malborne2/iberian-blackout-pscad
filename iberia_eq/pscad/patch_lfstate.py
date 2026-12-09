r"""Move every SyncUnit / PumpUnit start state (V0, Ph0) from one load flow to another (RUNLOG S34 sec 14, agent claude-main).

usage: python iberia_eq/pscad/patch_lfstate.py --pscx C:\PSCAD_work\<case>\v2.pscx --old catsplit_lf.json --new catsplit_lf_ls25.json [--dry]
Why: stage A holds each unit as a source at its load-flow angle until the 5 s release. A load moved between buses
(patch_catload.py) with the old angles leaves the network flows to the units next to the change: v30a (S34 sec 14) ran E3 CAT
(535 MW) at -0.96 pu and failed run_v2's pre-release balance (DVR +0.25). The new state comes from catsplit_lf.py --catls f.
Match: a unit's Ph0 equals its bus angle in --old (2e-6 rad, patch_catsplit.py rule); V0 keeps any offset it had over the old
bus voltage (V0_new = V0 + vm_new - vm_old). Units without a match (the CE equivalents behind their own source line) are kept.
"""
import argparse, json, math, os
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--old", required=True); ap.add_argument("--new", required=True)
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
O, N = (json.load(open(os.path.join(HERE, f), encoding="utf-8")) for f in (a.old, a.new))
tree = ET.parse(a.pscx); root = tree.getroot(); n_set = 0
for u in root.iter("User"):
    if u.get("defn") not in ("v2:SyncUnit", "v2:PumpUnit"): continue
    p = {q.get("name"): q for q in u.iter("param")}; ph, v0 = float(p["Ph0"].get("value")), float(p["V0"].get("value"))
    c = [b for b, s in O.items() if abs(math.radians(s["va"]) - ph) < 2e-6]
    tag = f"{u.get('defn')[3:]} P0 {p['P0'].get('value')}"
    if len(c) != 1: print(f"{tag}: Ph0 {ph:.6f} no unique bus ({c}), kept"); continue
    b = c[0]; vn = v0 + N[b]["vm"] - O[b]["vm"]; an = math.radians(N[b]["va"])
    p["V0"].set("value", f"{vn:.5f}"); p["Ph0"].set("value", f"{an:.6f}"); n_set += 1
    print(f"{tag}: {b} V0 {v0:.5f} -> {vn:.5f}, Ph0 {ph:.6f} -> {an:.6f} ({math.degrees(an - ph):+.2f} deg)")
print(f"{n_set} units moved from {a.old} to {a.new}")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
