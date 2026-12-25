r"""Part II measure P6b: the France HVDC link reverses its power when the Iberian frequency falls (RUNLOG S36 sec 32).
Values and code only (as patch_core.py): no new storage, node or branch, so the r 76 snapshots stay valid.

usage: python iberia_eq/pscad/patch_hvdc_p.py --pscx <case>\v2.pscx --mw 2000 [--f1 49.85] [--f2 49.70] [--bus CATm] [--dry]
Law: s = min(1, max(0, (f1 - F) / (f1 - f2))) with the CAT bus meter frequency F_CAT.
  The HVDC export (RHVDC_to_FR, a voltage-dependent load at CAT, 1,000 MW in Pmode 1, [CA] p.54) falls to (1 - s) of its value, and the
  import side is the CAT load branch with its conductance lowered by s x MW / (VF x 400 kV)^2 (constant power at the filtered voltage):
  at s = 1 the link carries --mw from France into Spain instead of the export (net change +1,000 MW + --mw for Iberia).
  The CAT load (CATm, ~3.2 GW) is the floor: the conductance stays >= 1 % of its value.
Dormant before r 76: the Iberian frequency stays above 49.93 Hz before r 76 (v68gw4b, Granada nadir 49.932), f1 49.85 Hz.
No ramp limit / delay (new storage would void the snapshot): the converter follows the frequency within the 40 ms voltage filter.
"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mw", type=float, required=True)
ap.add_argument("--f1", type=float, default=49.85); ap.add_argument("--f2", type=float, default=49.70); ap.add_argument("--bus", default="CATm")
ap.add_argument("--switch", default="", help="S36 sec 69: signal (e.g. DS_CAT, a latched zone timer): when 1 the export stops and the import is a fixed conductance of --mw at 400 kV (no voltage / frequency feedback; P6bT)")
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
if not a.f1 > a.f2: sys.exit("f1 must exceed f2")
tree = ET.parse(a.pscx); root = tree.getroot()
d = [x for x in root.iter("Definition") if x.get("name") == "varrlc0"][0]
have = {p.get("name") for p in d.iter("parameter")}
if "PH" in have: sys.exit("already patched (PH parameter exists)")
cat = d.find("form/category")
for n, desc, ct, v in (("PH", "HVDC import on this load branch [MW], 0 = off", "Constant", "0.0"), ("PX", "1 = this branch is the HVDC export (scaled by 1 - s)", "Constant", "0.0"),
                       ("PF1", "HVDC reversal start frequency [Hz]", "Constant", "49.85"), ("PF2", "HVDC reversal full frequency [Hz]", "Constant", "49.70"),
                       ("PV", "Filtered bus voltage for the import [pu]", "Variable", "1.0"), ("PFQ", "Bus frequency for the reversal [Hz]", "Variable", "50.0")):
    cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="0" max="1E+308" unit="" group="" helpmode="Append"'
                             + (' intent="Input" dim="1"' if ct == "Variable" else "") + f' animate="false"><value>{v}</value><cond type="Enable">(RLC==0)</cond><help /></parameter>'))
seg = [s for s in d.iter("segment") if s.get("name") == "Dsdyn"][0]; t = seg.text
head = "      CALL COMPONENT_ID(ICALL_NO,$#Component)\n"; rold = "{~ MERGE($X0,$R,$R .LE. 0.0), $E)}"
if t.count(head) != 1 or t.count(rold) != 4: sys.exit(f"varrlc0 Dsdyn text not as expected ({t.count(head)}, {t.count(rold)})")
calc = """#IF RLC==0
 #LOCAL REAL TCR
 #LOCAL REAL TCS
      TCR = MERGE($X0,$R,$R .LE. 0.0)
      IF (($PH .GT. 0.0 .OR. $PX .GT. 0.5) .AND. $PFQ .LT. $PF1) THEN
        TCS = MIN(1.0,($PF1-$PFQ)/($PF1-$PF2))
        IF ($PX .GT. 0.5) THEN
          TCR = TCR/MAX(0.001,1.0-TCS)
        ELSE
          TCR = 1.0/MAX(0.01/TCR, 1.0/TCR - TCS*$PH/(MAX(0.5,$PV)*400.0)**2)
        ENDIF
      ENDIF
#ENDIF
"""
if a.switch: calc = """#IF RLC==0
 #LOCAL REAL TCR
      TCR = MERGE($X0,$R,$R .LE. 0.0)
      IF (($PH .GT. 0.0 .OR. $PX .GT. 0.5) .AND. $PFQ .GT. 0.5) THEN
        IF ($PX .GT. 0.5) THEN
          TCR = TCR/0.001
        ELSE
          TCR = 1.0/MAX(0.01/TCR, 1.0/TCR - $PH/(400.0**2))
        ENDIF
      ENDIF
#ENDIF
"""                                                               # sec 69: switched reversal, fixed conductance (no loop)
seg.text = t.replace(head, head + calc).replace(rold, "{~ TCR, $E)}")
sch = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
labs = {pv(u)["Name"].get("value") for u in sch.findall("User") if u.get("defn") == "master:datalabel"}
if not {"VF_CAT", "F_CAT"} <= labs: sys.exit("no VF_CAT / F_CAT label")
if a.switch and a.switch not in labs: sys.exit(f"no {a.switch} label (base D builds have DS_<zone>)")
us = [u for u in sch.findall("User") if u.get("defn") == "v2:varrlc0"]
imp = [u for u in us if pv(u)["RLC"].get("value") == "0" and pv(u)["R"].get("value") == f"RLoad_{a.bus}"]
exp = [u for u in us if pv(u)["RLC"].get("value") == "0" and "HVDC" in pv(u)["R"].get("value")]
if len(imp) != 1 or len(exp) != 1: sys.exit(f"import branch {len(imp)}, HVDC export branch {len(exp)} (expected 1 / 1): {[pv(u)['R'].get('value') for u in exp]}")
for u in us:
    q = pv(u); pl = u.find("paramlist")
    vals = dict(PH=f"{a.mw:.1f}" if u is imp[0] else "0.0", PX="1.0" if u is exp[0] else "0.0", PF1=f"{a.f1:g}", PF2=f"{a.f2:g}",
                PV="VF_CAT" if (u is imp[0] or u is exp[0]) else "1.0", PFQ=(a.switch or "F_CAT") if (u is imp[0] or u is exp[0]) else ("0.0" if a.switch else "50.0"))
    for k, v in vals.items():
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
print(f"HVDC reversal: export {pv(exp[0])['R'].get('value')} x (1 - s), import {a.mw:g} MW on RLoad_{a.bus}, s from {a.f1:g} to {a.f2:g} Hz (F_CAT)")
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
