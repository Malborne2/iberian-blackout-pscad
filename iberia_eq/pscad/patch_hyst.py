r"""Overvoltage-relay hysteresis of the named RES plants (RUNLOG S34 sec 202). Code only: no new storage, node or branch.

usage: python iberia_eq/pscad/patch_hyst.py --pscx <case>\v2.pscx [--hy 0.05] [--tmin 0.45]
Why: [FR] p.157 (event 5a2): a picked-up overvoltage function resets only when the voltage falls below ~0.95 x pickup, so short excursions over the threshold
end in a trip after the full delay. The built relay (compare VMF > Vt1, then on-delay Tt1) reset at once.
Edit (RES_Plant definition): the stage-1 compare becomes v2:cmphys, a copy of master:compare whose level is X (1 - HY x its own last output). The last output is
already stored by PSCAD (STOF), so a snapshot of the unpatched case stays valid. Active only on single plants (Nsub < 1.5; zone aggregates stand for many relays)
with a delay Tt1 >= --tmin s; others keep the plain compare."""
import argparse, copy, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--hy", type=float, default=0.05); ap.add_argument("--tmin", type=float, default=0.45); ap.add_argument("--plain", default="", help="Sbase list of single plants without hysteresis ([FR] p.157: it depends on the relay model)"); ap.add_argument("--zone3", action="store_true", help="also stage 3 of the zone aggregates"); a = ap.parse_args()
lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); tree = ET.parse(a.pscx); root = tree.getroot(); defs = root.find("definitions")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
rp = [d for d in root.iter("Definition") if d.get("name") == "RES_Plant"][0].find("schematic")
tgt = [u for u in rp.findall("User") if u.get("defn") in ("master:compare", "v2:cmphys") and pv(u)["X"].get("value") == "Vt1"]
if len(tgt) != 1: sys.exit(f"{len(tgt)} stage-1 compares found")
if not [d for d in defs if d.get("name") == "cmphys"]:
    d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "compare"][0]); d.set("name", "cmphys"); d.set("id", "1200000902"); d.set("crc", "0"); d.set("group", "")
    cat = d.find("form/category")
    for n, desc, ct, v in (("HY", "Hysteresis (fraction of X)", "Constant", "0.0"), ("NS", "Active while below 1.5", "Variable", "1.0"), ("TD", "Delay behind this compare [s]", "Variable", "1.0"), ("TM", "Active from this delay [s]", "Constant", "0.45"), ("SB", "Plant rating [MVA]", "Variable", "0.0")):
        cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="0" max="1E+308" unit="" group="" helpmode="Append"' + (' intent="Input" dim="1"' if ct == "Variable" else "")
                                 + f' animate="false"><value>{v}</value><cond type="Enable">true</cond><help /></parameter>'))
    seg = [s for s in d.iter("segment") if s.get("name") == "Fortran"][0]; old = "      CALL EMTDC_X2COMP($INTR,0,$X,$I,$OL,0.0,$OH,\n"
    if seg.text.count(old) != 1: sys.exit("master:compare script not as expected")
    seg.text = seg.text.replace(old, " #LOCAL REAL XHY\n      XHY = $X\n      IF ($O .GT. 0.5 .AND. $NS .LT. 1.5 .AND. $TD .GE. $TM) XHY = $X*(1.0-$HY)\n" + "".join(f"      IF (ABS($SB-{float(q):.2f}) .LT. 0.01) XHY = $X\n" for q in a.plain.split(",") if q) + "      CALL EMTDC_X2COMP($INTR,0,XHY,$I,$OL,0.0,$OH,\n")
    defs.append(d)
def arm(u, ns, td):
    u.set("defn", "v2:cmphys"); u.set("name", "v2:cmphys"); pl = u.find("paramlist"); q = pv(u)
    for k, v in dict(HY=f"{a.hy:g}", NS=ns, TD=td, TM=f"{a.tmin:g}", SB="Sbase").items():
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
arm(tgt[0], "Nsub", "Tt1")
if a.zone3:                                                        # S34 sec 203: stage 3 exists only on the zone aggregates (Share3 = 0 on single plants)
    z3 = [u for u in rp.findall("User") if u.get("defn") in ("master:compare", "v2:cmphys") and pv(u)["X"].get("value") == "Vt3"]
    if len(z3) != 1: sys.exit(f"{len(z3)} stage-3 compares found")
    arm(z3[0], "1.0", "Tt3")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"relay hysteresis {a.hy:g} on stage 1 of single plants with Tt1 >= {a.tmin:g} s{' + zone stage 3' if a.zone3 else ''}; written {a.pscx}")
