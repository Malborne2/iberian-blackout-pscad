r"""Tighter lower PSS limit on the Moroccan unit (RUNLOG S34 sec 225). Code only: no new storage, node or branch.
usage: python iberia_eq/pscad/patch_psslim.py --pscx <case>\v2.pscx --ll 0.03 [--kmin 50]
Why: the unit's PSS (gain 60, washout 10 s, needed for the 0.45 Hz mode) follows the frequency decline to its -0.1 limit and cuts the Moroccan voltage by 10 %. The limiter of SyncUnit (hardlimit +-0.1) becomes v2:hlimpss, the same
component whose lower limit is -LM when the unit's PSSK exceeds --kmin (only the Moroccan unit: the others have 0 or 20). The small-signal damping is untouched."""
import argparse, copy, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--ll", type=float, required=True); ap.add_argument("--kmin", type=float, default=50.0); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); defs = root.find("definitions"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
sch = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0].find("schematic"); lab = [(int(u.get("x")), int(u.get("y"))) for u in sch.findall("User") if u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "PS3"]
m = [u for u in sch.findall("User") if u.get("defn") in ("master:hardlimit", "v2:hlimpss") and (int(u.get("x")) - 36, int(u.get("y"))) in lab]
if len(m) != 1: sys.exit(f"{len(m)} PSS limiters found")
if not [d for d in defs if d.get("name") == "hlimpss"]:
    lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "hardlimit"][0])
    d.set("name", "hlimpss"); d.set("id", "1200000904"); d.set("crc", "0"); d.set("group", ""); cat = d.find("form/category")
    for n, desc, ct in (("LM", "Lower limit magnitude above KM", "Constant"), ("KM", "Gain above which LM acts", "Constant"), ("KP", "PSS gain of this unit", "Variable")):
        cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="0" max="1E+308" unit="" group="" helpmode="Append"' + (' intent="Input" dim="1"' if ct == "Variable" else "")
                                 + ' animate="false"><value>0.1</value><cond type="Enable">true</cond><help /></parameter>'))
    s = [x for x in d.iter("segment") if x.get("name") == "Fortran"][0]; old = "        $O = LIMIT($LL, $UL, $I)\n"
    if s.text.count(old) != 1: sys.exit("master:hardlimit script not as expected")
    s.text = s.text.replace(old, "        $O = LIMIT(MERGE(-$LM, $LL, $KP .GT. $KM), $UL, $I)\n"); defs.append(d)
u = m[0]; u.set("defn", "v2:hlimpss"); u.set("name", "v2:hlimpss"); q = pv(u); pl = u.find("paramlist")
for k, v in (("LM", f"{a.ll:g}"), ("KM", f"{a.kmin:g}"), ("KP", "PSSK")):
    if k in q: q[k].set("value", v)
    else: ET.SubElement(pl, "param", name=k, value=v)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"PSS lower limit -{a.ll:g} on units with PSSK > {a.kmin:g}; written {a.pscx}")
