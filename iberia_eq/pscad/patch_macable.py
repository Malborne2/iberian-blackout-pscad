r"""Takes the charging of the Strait cables (line L28 WAN - MA-B) out of the Spanish system when the Morocco tie opens (RUNLOG S34 sec 222). Code only: no new storage, node or branch.

usage: python iberia_eq/pscad/patch_macable.py --pscx <case>\v2.pscx [--c 13.8]
Why: the model breaker BRKMA sits at MA-B, behind the cable, so after the trip its charging (13.8 uF, ~690 Mvar at 400 kV) stayed on the Spanish side and lifted Carmona. [FR] p.180-181 (16a / 16b): the Moroccan end
opens first and a direct transfer trip opens Puerto de la Cruz 161 / 91 ms later: the cable leaves Spain.
Edit: the divider LLoad_WAN = LLoad_WANg / MZ_WAN becomes v2:divcab, OUT = 1 / (IN2 / IN1 + W x BL): a parallel inductive susceptance equal to the cable's charging, W = BRKMAi (0 to 1 during the 50 ms relay time just before
BRKMA opens). LLoad_CAR = 2.33333 x LLoad_WAN follows the same signal, so BL is divided by (1 + 1 / 2.33333): 70 % acts at WAN, 30 % at CAR. Approximation: compensated at 50 Hz, not switched."""
import argparse, copy, math, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--c", type=float, default=13.8); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); defs = root.find("definitions"); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic"); us = sch.findall("User")
pv = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}; at = lambda x, y: [pv(u).get("Name") for u in us if u.get("defn") == "master:datalabel" and (int(u.get("x")), int(u.get("y"))) == (x, y)]
L28 = [u for u in us if u.get("defn") == "master:pi_section" and pv(u)["Name"] == "L28"]
if len(L28) != 1 or abs(float(pv(L28[0])["Cp1"]) - a.c) > 1e-6: sys.exit("cable L28 not as expected")
tgt = [u for u in us if u.get("defn") == "master:div" and "LLoad_WANg" in at(int(u.get("x")) - 36, int(u.get("y"))) and "LLoad_WAN" in at(int(u.get("x")) + 36, int(u.get("y")))]
car = [u for u in us if u.get("defn") == "master:gain" and "LLoad_WAN" in at(int(u.get("x")) - 36, int(u.get("y")))]
if len(tgt) != 1 or len(car) != 1 or not any(pv(u).get("Name") == "BRKMAi" for u in us): sys.exit(f"{len(tgt)} dividers / {len(car)} followers of LLoad_WAN found, or no BRKMAi")
bl = (2 * math.pi * 50) ** 2 * a.c * 1e-6 / (1 + 1 / float(pv(car[0])["G"]))
lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "div"][0])
d.set("name", "divcab"); d.set("id", "1200000903"); d.set("crc", "0"); d.set("group", ""); cat = d.find("form/category")
for n, desc, ct in (("BL", "Added inverse inductance [1/H]", "Constant"), ("W", "Switch 0..1", "Variable")):
    cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="0" max="1E+308" unit="" group="" helpmode="Append"' + (' intent="Input" dim="1"' if ct == "Variable" else "")
                             + ' animate="false"><value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
for s in d.iter("segment"):
    if s.get("name") == "Fortran": s.text = "      $OUT = 1.0 / ($IN2 / $IN1 + $W * $BL)\n"
    elif s.get("name") in ("Dsdyn", "Dsout"): s.text = ""
defs.append(d); u = tgt[0]; u.set("defn", "v2:divcab"); u.set("name", "v2:divcab"); pl = u.find("paramlist")
for k, v in (("BL", f"{bl:.6g}"), ("W", "BRKMAi")): ET.SubElement(pl, "param", name=k, value=v)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"cable charging {a.c:g} uF ({2 * math.pi * 50 * a.c * 1e-6 * 160000:.0f} Mvar at 400 kV) leaves with BRKMA: BL {bl:.4f} 1/H on LLoad_WAN; written {a.pscx}")
