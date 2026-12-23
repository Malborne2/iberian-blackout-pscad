r"""Re-enable the unnamed Table 3-1 losses (patch_v8 step 4, built x0 in the k6 builds) from report time r0 on (RUNLOG S34b sec 42).

usage: python iberia_eq/pscad/patch_unscale.py --pscx <case>\v2.pscx --uscale 1.5 --from 80.0 [--ps 12943] [--dry]
patch_v8 built one compare (TR > t0 + r) -> gain G -> UNw<j> per loss of its UNNAMED list and summed them into RF_S (group S factor);
build_rt --k6 builds them with uscale 0 (the zone aggregates stand in for them). This sets G = -uscale * MW / ps on the losses at
r >= --from (the earlier ones stay 0: the aggregates' stage 2 / 3 cover r 77.5-80). Values only: a stage-C restart stays valid.
Why ([FR] Table 3-1; offline fullnet_swing on v33k2exc, sec 41): the ~2.2 GW of r 80.0-81.5 losses are the deficit the island lacks.
"""
import argparse, os, re, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--uscale", type=float, default=1.5)
ap.add_argument("--from", dest="r0", type=float, default=80.0); ap.add_argument("--ps", type=float, default=12943.0)
ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--skip", default="", help="UN<j> indices kept at 0, e.g. 23 (S36 sec 13: UN23 = G7 CCGT trip, double count)"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
src = open(os.path.join(HERE, "patch_v8.py"), encoding="utf-8").read()
UNNAMED = eval(re.search(r"^UNNAMED = (\[.*?\])\n", src, flags=re.S | re.M).group(1))
UNNAMED = UNNAMED + eval(re.search(r"^LATE_ROWS = (\[.*?\])", src, flags=re.S | re.M).group(1))   # S34 sec 197: present only in --late-rows builds
tree = ET.parse(a.pscx); root = tree.getroot(); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
LAB = {}
for u in us:
    if u.get("defn") == "master:datalabel": LAB.setdefault(xy(u), []).append(pv(u)["Name"].get("value"))
n = mw_on = 0
for g in (u for u in us if u.get("defn") == "master:gain"):
    x, y = xy(g); ins = [s for s in LAB.get((x - 2, y), []) if re.fullmatch(r"UN\d+", s)]
    if not ins: continue
    j = int(ins[0][2:]); rr, mw = UNNAMED[j]
    if rr < a.r0: continue
    if str(j) in a.skip.split(","): pv(g)["G"].set("value", "0"); print(f"UN{j} ({mw} MW at r {rr}) kept at 0 (--skip)"); continue
    pv(g)["G"].set("value", f"{-a.uscale * mw / a.ps:.6g}"); n += 1; mw_on += mw
print(f"unnamed Table 3-1 losses at r >= {a.r0:g}: {n} gains set, {mw_on:.0f} MW x {a.uscale:g} / {a.ps:g} on RF_S")
if n == 0: sys.exit("no UN<j> gains found (case not built with patch_v8?)")
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
