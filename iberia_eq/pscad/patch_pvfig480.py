r"""Rooftop-PV overvoltage band from [FR] Fig 4-80 plus the matching driver compensation (RUNLOG S36, claude-main). Values only: no
new part, node or storage (the gains / consts / upramps exist; their values act after a restore).
usage: python iberia_eq/pscad/patch_pvfig480.py --pscx <case>\v2.pscx --g 13.3333 --pvo 0 --pvm 0.00939374 --dsg "v1,...,v14"
Why: the band of build_v2 (9..21 kV above the held reference, 3.15 % of the load at s = 1, about 66 MW/kV) trips ~146 MW by r 57 and
+105 MW within 1 s of the Granada trip (pv_latch.py on v67kb1 + v67kgb). [FR] Fig 4-80: +77 MW over r 0-57 and only ~+30-40 MW more by
r 70 (about 7 MW/kV). The band 0..30 kV, 200 MW in all, gives 67 / +21 / +31 MW. The load the smaller band no longer trips before
r 52.5 goes back into the 14 four-second segments of the fitted pre-event driver (patch_drvshape.py, DSG upramps), so the r 0-55 net
load path is kept. pv_latch.py --alt 0:30:200 with PV_PLAN=1 prints the arguments.
Matches: gain G 33.3333 (13, PVa_*), const Value 0.75 (13, PVo_*), gain G 0.0315405 (13, PVm_*), upramps X2 - X1 = 4 or 64 -> 64.5 (14).
"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--g", type=float, required=True); ap.add_argument("--pvo", type=float, required=True)
ap.add_argument("--pvm", type=float, required=True); ap.add_argument("--dsg", required=True); ap.add_argument("--old", default="33.3333:0.75:0.0315405"); a = ap.parse_args()
og, oo, om = a.old.split(":"); inc = [float(x) for x in a.dsg.split(",")]
if len(inc) != 14: sys.exit(f"--dsg needs 14 values, got {len(inc)}")
tree = ET.parse(a.pscx); root = tree.getroot(); hit = {"g": [], "o": [], "m": [], "d": []}
for u in root.iter("User"):
    d = u.get("defn"); q = {p.get("name"): p for p in u.iter("param")}
    if d == "master:gain" and q["G"].get("value") == og: hit["g"].append(q["G"])
    elif d == "master:gain" and q["G"].get("value") == om: hit["m"].append(q["G"])
    elif d == "master:const" and q["Value"].get("value") == oo: hit["o"].append(q["Value"])
    elif d == "master:upramp":
        x1, x2 = float(q["X1"].get("value")), float(q["X2"].get("value"))
        if 12 <= x1 <= 64 and (abs(x2 - x1 - 4) < 1e-9 or (x1 == 64 and x2 == 64.5)): hit["d"].append((x1, q["Y2"]))
n = {k: len(v) for k, v in hit.items()}
if n != {"g": 13, "o": 13, "m": 13, "d": 14}: sys.exit(f"unexpected matches {n} (expected 13 / 13 / 13 / 14)")
for p in hit["g"]: p.set("value", f"{a.g:.6g}")
for p in hit["o"]: p.set("value", f"{a.pvo:.6g}")
for p in hit["m"]: p.set("value", f"{a.pvm:.6g}")
for (x1, p), dv in zip(sorted(hit["d"], key=lambda z: z[0]), inc):
    y = float(p.get("value")) + dv
    if y < 0: sys.exit(f"DSG segment at {x1} would be negative ({y})")
    p.set("value", f"{y:.6f}")
tree.write(a.pscx, encoding="utf-8"); print(f"PV band G {a.g:g}, PVo {a.pvo:g}, PVm {a.pvm:g} on 13 buses; DSG {sum(inc):+.6f} over 14 segments; written {a.pscx}")
