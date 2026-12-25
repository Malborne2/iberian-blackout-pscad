r"""Total current limit of RES_Plant (Part II P1/P11, GFM_DESIGN.md sec 2). Code only: no new storage, node, branch or block.

usage: python iberia_eq/pscad/patch_ilim.py --pscx <case>\v2.pscx --itot 1.1      (0 = off: the plant behaves exactly as before)

Why: RES_Plant limits only the active-current reference (hardlimit +Imax/-1.1); the reactive reference is free, so a plant in
voltage control (Qmode 1/2) can exceed its rating. P1 (grid following) and P11 (grid forming) must have the same total limit.
How: the two error junctions of the inner current loop (IDREF - IDF, IQREF - IQF) become v2:sumilim, a copy of master:sumjct whose
reference is the whole vector (IDREF, IQREF) scaled to Itot when its magnitude exceeds Itot (no d or q priority):
    OUT = D * min(1, Itot / |(IDREF, IQREF)|) - F.
With Itot = 0 the code is the library sum  OUT = D - F  (same arithmetic, bit-identical). RES_Plant gets the Constant parameter Itot.
Limit of this simple form: the outer loops (power, voltage PI) do not see the limit (no anti-windup); fine for P1, not for P11.
"""
import argparse, copy, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--itot", type=float, required=True); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); defs = root.find("definitions"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
rp = [d for d in defs if d.get("name") == "RES_Plant"][0]; sch = rp.find("schematic")
lab = {(int(u.get("x")), int(u.get("y"))): pv(u)["Name"].get("value") for u in sch.findall("User") if u.get("defn") == "master:datalabel"}
J = {}
for u in sch.findall("User"):
    if u.get("defn") in ("master:sumjct", "v2:sumilim"):
        x, y = int(u.get("x")), int(u.get("y")); n = lab.get((x - 36, y))
        if n in ("IDREF", "IQREF") and lab.get((x, y + 36)) in ("IDF", "IQF"): J[n] = u
if sorted(J) != ["IDREF", "IQREF"]: sys.exit(f"inner-loop junctions not found: {sorted(J)}")
for old_ in [d for d in defs if d.get("name") == "sumilim"]: defs.remove(old_)   # always rebuild the definition (script / TP parameter may be older)
if True:
    lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "sumjct"][0])
    d.set("name", "sumilim"); d.set("id", "1200000910"); d.set("crc", "0"); d.set("group", ""); cat = d.find("form/category")
    for n, desc, ct in (("IT", "Total current limit [pu], 0 = off", "Constant"), ("XO", "The other current reference (signal)", "Variable"), ("TP", "Limit acts from this time [s] (0 = always; P1: Tp1)", "Constant")):
        cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append"'
                                 + (' intent="Input" dim="1"' if ct == "Variable" else "") + ' animate="false"><value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
    s = [x for x in d.iter("segment") if x.get("name") == "Fortran"][0]
    s.text = ("#IF DPath<10\n      $OUT = + $IND - $INF\n      IF ($IT .GT. 0.0 .AND. TIME .GE. $TP) THEN\n        IF (SQRT($IND*$IND + $XO*$XO) .GT. $IT) THEN\n"
              "          $OUT = $IND*$IT/SQRT($IND*$IND + $XO*$XO) - $INF\n        ENDIF\n      ENDIF\n#ENDIF")
    defs.append(d)
for n, u in J.items():
    q = pv(u)
    if not (q["D"].get("value") == "1" and q["F"].get("value") == "-1" and all(q[k].get("value") == "0" for k in "ABCEG")): sys.exit(f"junction {n} not D - F")
    u.set("defn", "v2:sumilim"); u.set("name", "v2:sumilim"); pl = u.find("paramlist")
    for k, v in (("IT", "Itot"), ("XO", "IQREF" if n == "IDREF" else "IDREF")):
        (q[k].set("value", v) if k in q else ET.SubElement(pl, "param", name=k, value=v))
cat = rp.find("form/category")
if not [p for p in rp.iter("parameter") if p.get("name") == "Itot"]:
    cat.append(ET.fromstring('<parameter type="Real" name="Itot" desc="Total current limit [pu], 0 = off (patch_ilim)" content_type="Constant" min="0" max="10" unit="" group="" '
                             'helpmode="Append" animate="false"><value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
[p for p in rp.iter("parameter") if p.get("name") == "Itot"][0].find("value").text = f"{a.itot:g}"
if not [u for u in sch.findall("User") if u.get("defn") == "master:import" and pv(u)["Name"].get("value") == "Itot"]:   # publish Itot inside the canvas (else: "Input parameter 'Itot' has no matching")
    xy = [(int(u.get("x")), int(u.get("y"))) for u in sch.findall("User")]
    if [q for q in xy if abs(q[0] - 1800) < 80 and abs(q[1] - 72) < 40]: sys.exit("place for the Itot import not free")
    v = copy.deepcopy([u for u in sch.findall("User") if u.get("defn") == "master:import"][0]); v.set("id", "1200000911"); v.set("x", "1800"); v.set("y", "72"); pv(v)["Name"].set("value", "Itot"); sch.append(v)
n = 0
for u in root.iter("User"):
    if u.get("defn", "").endswith(":RES_Plant"):
        q = pv(u); (q["Itot"].set("value", f"{a.itot:g}") if "Itot" in q else ET.SubElement(u.find("paramlist"), "param", name="Itot", value=f"{a.itot:g}")); n += 1
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"total current limit Itot = {a.itot:g} pu on {n} RES_Plant instances; written {a.pscx}")
