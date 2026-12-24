r"""Part II measure P6a: the France HVDC link (Baixas - Santa Llogaia, VSC) absorbs reactive power when the Catalan voltage rises
(RUNLOG S36 sec 32). Values and code only (as patch_core.py / patch_auto_shunt.py): the r 76 snapshots stay valid.

usage: python iberia_eq/pscad/patch_hvdc_q.py --pscx <case>\v2.pscx --mvar 1200 [--bus CATm] [--pre v68gw4b] [--margin 2] [--width 4] [--dry]
Law: s = min(1, max(0, (VF - HV1) / (HV2 - HV1))) on the terminal zone's filtered voltage (VF_CAT, the load branch's CV); absorbed
  Q = s x HQ x VF^2 as an inductance in parallel with the CAT load's inductive branch (LLoad_CATm): 1/L += s w0 HQ / 400^2.
  Santa Llogaia lies in the CAT zone (Girona); the model's HVDC itself is a voltage-dependent load at CAT (RHVDC_to_FR, P only), so the
  converter's reactive range is added on the same zone bus. HQ = --mvar (the campaign's size; a VSC link of 2 x 1,000 MW has roughly
  +-0.3 pu, i.e. ~600 Mvar per side; larger sizes are what-if).
Dormant before r 76: HV1 = the zone's own 40 ms max before r 76 in the B2 record (--pre) + --margin kV, HV2 = HV1 + --width kV.
No delay (new storage voids the snapshot). Delivered Mvar from the record: auto_shunt_mvar.py --hvdc.
"""
import argparse, os, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mvar", type=float, required=True)
ap.add_argument("--bus", default="CATm"); ap.add_argument("--pre", default="v68gw4b"); ap.add_argument("--margin", type=float, default=2.0)
ap.add_argument("--width", type=float, default=4.0); ap.add_argument("--delay", type=float, default=0.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
if a.delay: sys.exit("patch_hvdc_q: a time delay needs new storage (voids the r 76 snapshot): build it in a cold chain")
tree = ET.parse(a.pscx); root = tree.getroot()
d = [x for x in root.iter("Definition") if x.get("name") == "varrlc0"][0]
have = {p.get("name") for p in d.iter("parameter")}
if "CS" not in have: sys.exit("patch_core.py must be applied first (no CS parameter in varrlc0)")
if "HQ" in have: sys.exit("already patched (HQ parameter exists)")
cat = d.find("form/category")
for n, desc, v in (("HQ", "HVDC reactive absorption on this bus [Mvar at 400 kV], 0 = off", "0.0"), ("HV1", "HVDC Q start voltage [pu]", "1.1"),
                   ("HV2", "HVDC Q full voltage [pu]", "1.11")):
    cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="Constant" min="0" max="1E+308" unit="" group="" helpmode="Append"'
                             f' animate="false"><value>{v}</value><cond type="Enable">(RLC==1)</cond><help /></parameter>'))
seg = [s for s in d.iter("segment") if s.get("name") == "Dsdyn"][0]; t = seg.text
core_end = t.find("      ENDIF\n#ENDIF\n", t.find("TCL = 1.0/(1.0/TCL"))   # anchored on the core block (patch_hvdc_p adds an RLC==0 block that ends the same way)
if core_end < 0 or "TCL = 1.0/(1.0/TCL" not in t: sys.exit("varrlc0 Dsdyn: patch_core block not found")
calc = """      IF ($HQ .GT. 0.0 .AND. $CV .GT. $HV1) THEN
        TCL = 1.0/(1.0/TCL + MIN(1.0,($CV-$HV1)/($HV2-$HV1))*TWO_PI*50.0*$HQ/(400.0**2))
      ENDIF
"""
i = core_end + len("      ENDIF\n"); seg.text = t[:i] + calc + t[i:]
sch = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
us = [u for u in sch.findall("User") if u.get("defn") == "v2:varrlc0"]
tgt = [u for u in us if pv(u)["RLC"].get("value") == "1" and pv(u)["L"].get("value") == f"LLoad_{a.bus}"]
if len(tgt) != 1: sys.exit(f"{len(tgt)} inductive load branches LLoad_{a.bus}")
cv = pv(tgt[0])["CV"].get("value")
if not cv.startswith("VF_"): sys.exit(f"LLoad_{a.bus}: no filtered voltage (CV {cv})")
m = cv[3:]
if a.pre:
    import numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
    t_, c_ = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), a.pre), "v2"); r_ = t_ - 12; k_ = max(1, int(0.04 / (t_[1] - t_[0])))
    v_ = np.convolve(np.sqrt(sum(c_[f"V_{m}[{i}]"] ** 2 for i in (1, 2, 3))), np.ones(k_) / k_, "same")[k_:-k_]; vmax = float(v_[r_[k_:-k_] < 76.0].max())
    v1 = (vmax + a.margin) / 400.0
else: vmax = float("nan"); v1 = 1.1
v2 = v1 + a.width / 400.0
for u in us:
    q = pv(u); pl = u.find("paramlist"); on = u is tgt[0]
    for k, v in (("HQ", f"{a.mvar:.2f}" if on else "0.0"), ("HV1", f"{v1:.5f}"), ("HV2", f"{v2:.5f}")):
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
print(f"HVDC reactive absorption {a.mvar:g} Mvar on LLoad_{a.bus} ({cv}: pre-r 76 max {vmax:.1f} kV, {v1 * 400:.1f} -> {v2 * 400:.1f} kV)")
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
