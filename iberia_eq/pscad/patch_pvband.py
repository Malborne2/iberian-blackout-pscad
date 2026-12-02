r"""Shift the rooftop-PV trip band of a built case (S31 sec 84: events 1 / 2 split; twin --pv-dv and PSCAD track band are the same numbers, v6j12 +7..+19 kV).

usage: python iberia_eq\pscad\patch_pvband.py --pscx C:\PSCAD_work\<case>\v2.pscx --dv0 5 --dv1 17 
build_v2.py (--pv-ref track) carries per Spanish load bus: gain PVa = 1 / (v1 - v0) on V - Vref, const PVo = v0 / (v1 - v0),
fraction = clip(PVa - PVo, 0, 1) (v in pu of 400 kV). Sets the gain and the const of every bus for the new band.
The case must not be loaded in PSCAD. A value change: valid from a snapshot taken before r 0 (the band acts from t0).
"""
import argparse
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dv0", type=float, required=True)
ap.add_argument("--dv1", type=float, required=True); a = ap.parse_args()
G = 18
tree = ET.parse(a.pscx); root = tree.getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]
us = main.find("schematic").findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
LAB = {}
for l in (u for u in us if u.get("defn") == "master:datalabel"): LAB.setdefault(xy(l), []).append(pv(l)["Name"].get("value"))
def lab_near(u, pre):
    x, y = xy(u)
    return [n for dx in range(-3, 4) for dy in range(-1, 2) for n in LAB.get((x + dx, y + dy), []) if n.startswith(pre)]
v0, v1 = a.dv0 / 400, a.dv1 / 400; nc = ng = 0
for u in us:
    if u.get("defn") == "master:const" and lab_near(u, "PVo_"):
        p = pv(u)["Value"]; old = p.get("value"); p.set("value", f"{v0 / (v1 - v0):.6g}"); nc += 1
        print(f"const {lab_near(u, 'PVo_')[0]}: {old} -> {p.get('value')}")
    if u.get("defn") == "master:gain" and lab_near(u, "PVa_"):
        p = pv(u)["G"]; old = p.get("value"); p.set("value", f"{1.0 / (v1 - v0):.6g}"); ng += 1
        print(f"gain  {lab_near(u, 'PVa_')[0]}: {old} -> {p.get('value')}")
if nc == 0 or nc != ng: raise SystemExit(f"found {nc} consts / {ng} gains: not patched")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"band +{a.dv0:g}..+{a.dv1:g} kV on {nc} buses")
