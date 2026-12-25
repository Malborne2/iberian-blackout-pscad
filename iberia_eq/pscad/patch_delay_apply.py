r"""Stage-C part of the delayed Part II measures (RUNLOG S36 sec 33): sets the timers built by patch_delay_shunt.py and switches reactors in.
Values and code only: valid on the r 76 snapshot of a chain built with build_rt --delayshunt.

usage: python iberia_eq/pscad/patch_delay_apply.py --pscx <case>\v2.pscx --mvar 2000 --delay 1 [--bus CATm] [--pre <B2 record>] [--margin 2] [--dry]
  DT := --delay [s]; DV_<zone> := (zone's own 40 ms max before r 76 in --pre + --margin kV) / 400 kV (dormant before r 76 by construction).
  varrlc0 gets DR (rating on this branch, Mvar at 400 kV) and DSW (the zone's switch DS_<zone>); code after the patch_core block:
    IF (DR > 0 and DSW > 0.5) 1/L += w0 DR / 400^2   (a switched reactor: fully in once the zone has spent --delay s above its threshold; latched)
  --bus CATm: the whole rating on the CAT load branch only (P6aBd1, HVDC reactive power with a delay); default: all 17 load buses pro rata
  to load (P2Bd1 / P2Bd2); --south: the southern buses only, pro rata (P2sBd1K).
Needs patch_core.py first (make_stagec applies core before pat) and DT / DS_<zone> labels from patch_delay_shunt.py in the build.
"""
import argparse, os, re, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mvar", type=float, required=True); ap.add_argument("--delay", type=float, required=True)
ap.add_argument("--bus", default=""); ap.add_argument("--pre", required=True, help="the chain's own B2 record (run name)"); ap.add_argument("--margin", type=float, default=2.0)
ap.add_argument("--south", action="store_true", help="S36 sec 68: only the southern load buses (WAN CAR SE GRA BAD CAC SCE PT_S), same set as patch_auto_shunt --south")
ap.add_argument("--dv", default="", help="S36 sec 69: ZONE:pu,.. set these zone thresholds directly (CAT:0 = the timer runs from the restart; P6aT / P6bT)")
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot()
sch = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
consts = {pv(u)["Name"].get("value"): u for u in sch.findall("User") if u.get("defn") == "master:const"}
if "DT" not in consts: sys.exit("no DT const: the build lacks patch_delay_shunt.py (build_rt --delayshunt)")
d = [x for x in root.iter("Definition") if x.get("name") == "varrlc0"][0]; have = {p.get("name") for p in d.iter("parameter")}
if "CS" not in have: sys.exit("patch_core.py must be applied first")
if "DR" in have: sys.exit("already patched (DR parameter exists)")
cat = d.find("form/category")
for n, desc, ct, v in (("DR", "Delayed reactor rating on this bus [Mvar at 400 kV], 0 = off", "Constant", "0.0"), ("DSW", "Zone delay switch DS_zone", "Variable", "0.0")):
    cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="0" max="1E+308" unit="" group="" helpmode="Append"'
                             + (' intent="Input" dim="1"' if ct == "Variable" else "") + f' animate="false"><value>{v}</value><cond type="Enable">(RLC==1)</cond><help /></parameter>'))
seg = [s for s in d.iter("segment") if s.get("name") == "Dsdyn"][0]; t = seg.text
core_end = t.find("      ENDIF\n#ENDIF\n", t.find("TCL = 1.0/(1.0/TCL"))
if core_end < 0: sys.exit("varrlc0 Dsdyn: patch_core block not found")
calc = """      IF ($DR .GT. 0.0 .AND. $DSW .GT. 0.5) THEN
        TCL = 1.0/(1.0/TCL + TWO_PI*50.0*$DR/(400.0**2))
      ENDIF
"""
i = core_end + len("      ENDIF\n"); seg.text = t[:i] + calc + t[i:]
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
t_, c_ = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), a.pre), "v2"); r_ = t_ - 12; k_ = max(1, int(0.04 / (t_[1] - t_[0])))
zones = sorted(k[3:] for k in consts if k.startswith("DV_"))
for z in zones:
    v_ = np.convolve(np.sqrt(sum(c_[f"V_{z}[{i}]"] ** 2 for i in (1, 2, 3))), np.ones(k_) / k_, "same")[k_:-k_]; vmax = float(v_[r_[k_:-k_] < 76.0].max())
    pv(consts[f"DV_{z}"])["Value"].set("value", f"{(vmax + a.margin) / 400.0:.5f}"); print(f"  DV_{z} {vmax + a.margin:.1f} kV")
pv(consts["DT"])["Value"].set("value", f"{a.delay:g}")
for zv in [x for x in a.dv.split(",") if x]:                      # sec 69: direct thresholds (after the --pre values)
    z_, v_ = zv.split(":"); pv(consts[f"DV_{z_}"])["Value"].set("value", f"{float(v_):.5f}"); print(f"  DV_{z_} set to {float(v_):g} pu (--dv)")
us = [u for u in sch.findall("User") if u.get("defn") == "v2:varrlc0"]; bus = lambda s_: re.sub(r"^[RL]Load_", "", s_)
VM = {"CATm": "CAT", "CATs": "CAT", "CAR": "WAN"}
P = {bus(pv(u)["R"].get("value")): 400.0 ** 2 / float(pv(u)["X0"].get("value")) for u in us if pv(u)["RLC"].get("value") == "0" and pv(u)["R"].get("value").startswith("RLoad_")}
P.pop("MA", None)
if a.bus: P = {a.bus: P[a.bus]}
if a.south: P = {b: v for b, v in P.items() if b in {"WAN", "CAR", "SE", "GRA", "BAD", "CAC", "SCE", "PT_S"}}
ptot = sum(P.values()); n = 0
for u in us:
    q = pv(u); L = q["L"].get("value"); b = bus(L); on = q["RLC"].get("value") == "1" and L.startswith("LLoad_") and b in P
    z = VM.get(b, b); r = a.mvar * P[b] / ptot if on else 0.0; n += on
    if on and f"DV_{z}" not in consts: sys.exit(f"{b}: no timer for zone {z}")
    pl = u.find("paramlist")
    for k, v in (("DR", f"{r:.2f}"), ("DSW", f"DS_{z}" if on else "0.0")):
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
print(f"delayed reactors: {a.mvar:g} Mvar on {n} load branch(es), delay {a.delay:g} s, thresholds from {a.pre} + {a.margin:g} kV")
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
