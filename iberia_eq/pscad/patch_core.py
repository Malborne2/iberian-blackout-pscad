r"""Transformer-core saturation on the zone load buses (RUNLOG S34 sec 194). Values and code only: no new storage, node or branch.

usage: python iberia_eq/pscad/patch_core.py --pscx <case>\v2.pscx --es 95 --pt 40.7 --knee 1.17 --xair 0.2 [--vr 1.0] [--off] [--dry]

Why: the post-r 81 overshoot (480-505 kV at 48 Hz) puts the flux V/f at 1.25-1.31 pu, past the knee of every power transformer.
The network equivalent has no magnetising branches at all, so nothing absorbs there. The report plateau (456-461 kV at 48-48.5 Hz)
is a flux of 1.18-1.20 pu, i.e. the knee. Sources: SOURCES.md sec 20.
Law: flux = VF / (vr x F/50) with the load's own filtered voltage VF_<bus> (meter 20 ms + real pole 20 ms, as the load law) and the
bus meter's frequency F_<bus> (limited to 45-55 Hz). Below the knee nothing changes. Above it the core draws the fundamental of
  i(th) = (flux sin th - knee) / Xair   ->   I1 = 2 flux / (pi Xair) (pi/2 - a - sin(2a)/2),  a = asin(knee / flux)   [pu of the rating]
Form: the zone load's inductive branch (v2:varrlc0, RLC = 1) gets the core inductance in parallel: 1/L = 1/L_load + 1/L_core,
  L_core = VF kV^2 / (2 pi F S I1). The cores are on the transmission side: LFDD does not shed them (L_load carries the shedding).
Rating: --es GVA over the Spanish and --pt GVA over the Portuguese load buses, pro rata to load P (from the R branch's X0). Morocco: 0.
Same branch, same STOR / STOF layout: an r 76 snapshot of the unpatched case stays valid (checked by --check-map against v2.map).
"""
import argparse, math, re, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--es", type=float, default=95.0); ap.add_argument("--pt", type=float, default=40.7)
ap.add_argument("--knee", type=float, default=1.17); ap.add_argument("--xair", type=float, default=0.2); ap.add_argument("--vr", type=float, default=1.0)
ap.add_argument("--off", action="store_true", help="all ratings 0: the case must reproduce the unpatched run"); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot()
d = [x for x in root.iter("Definition") if x.get("name") == "varrlc0"][0]
NEW = (("CS", "Core saturation: transformer rating on this bus [MVA], 0 = off", "Constant", "0.0"), ("CK", "Core knee flux [pu]", "Constant", "1.17"),
       ("CX", "Core air-core reactance [pu of rating]", "Constant", "0.2"), ("CR", "Rated voltage [pu of 400 kV]", "Constant", "1.0"),
       ("CV", "Filtered bus voltage [pu]", "Variable", "1.0"), ("CF", "Bus frequency [Hz]", "Variable", "50.0"))
cat = d.find("form/category"); have = {p.get("name") for p in d.iter("parameter")}
if "CS" not in have:
    for n, desc, ct, v in NEW:
        cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="0" max="1E+308" unit="" group="" helpmode="Append"'
                                 + (' intent="Input" dim="1"' if ct == "Variable" else "") + f' animate="false"><value>{v}</value><cond type="Enable">(RLC==1)</cond><help /></parameter>'))
    seg = [s for s in d.iter("segment") if s.get("name") == "Dsdyn"][0]; t = seg.text
    head = "      CALL COMPONENT_ID(ICALL_NO,$#Component)\n"; lold = "{~ MERGE($X0,$L,$L .LE. 0.0), $E)}"
    if t.count(head) != 1 or t.count(lold) != 4: sys.exit(f"varrlc0 Dsdyn text not as expected ({t.count(head)}, {t.count(lold)})")
    # TCL: inductance handed to the branch [H]; TCF: flux [pu]; TCA: knee angle; TCI: fundamental core current [pu of rating]
    calc = """#IF RLC==1
 #LOCAL REAL TCL
 #LOCAL REAL TCF
 #LOCAL REAL TCA
 #LOCAL REAL TCI
      TCL = MERGE($X0,$L,$L .LE. 0.0)
      IF ($CS .GT. 0.0) THEN
        TCF = $CV*50.0/($CR*MIN(55.0,MAX(45.0,$CF)))
        IF (TCF .GT. $CK) THEN
          TCA = ASIN($CK/TCF)
          TCI = 2.0*TCF/(PI_*$CX)*(PI_/2.0 - TCA - SIN(2.0*TCA)/2.0)
          IF (TCI .GT. 1.0E-6) THEN
            TCL = 1.0/(1.0/TCL + TWO_PI*MIN(55.0,MAX(45.0,$CF))*$CS*TCI/($CV*400.0**2))
          ENDIF
        ENDIF
      ENDIF
#ENDIF
"""
    t = t.replace(head, head + calc).replace(lold, "{~ TCL, $E)}"); seg.text = t
sch = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
us = [u for u in sch.findall("User") if u.get("defn") == "v2:varrlc0"]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
labs = {pv(u)["Name"].get("value") for u in sch.findall("User") if u.get("defn") == "master:datalabel"}
bus = lambda sig: re.sub(r"^[RL]Load_", "", sig)
P = {bus(pv(u)["R"].get("value")): 400.0 ** 2 / float(pv(u)["X0"].get("value")) for u in us if pv(u)["RLC"].get("value") == "0" and pv(u)["R"].get("value").startswith("RLoad_")}
P.pop("MA", None); ptot = {c: sum(v for b, v in P.items() if b.startswith("PT") == (c == "PT")) for c in ("ES", "PT")}
VM = {"CATm": "CAT", "CATs": "CAT", "CAR": "WAN"}                 # load buses without their own meter
n = 0
for u in us:
    q = pv(u); L = q["L"].get("value"); b = bus(L)
    s = 0.0
    if q["RLC"].get("value") == "1" and L.startswith("LLoad_") and b in P:
        c = "PT" if b.startswith("PT") else "ES"; s = 0.0 if a.off else (a.pt if c == "PT" else a.es) * 1000.0 * P[b] / ptot[c]
        m = VM.get(b, b)
        if not {f"VF_{m}", f"F_{m}"} <= labs: sys.exit(f"{b}: no VF_{m} / F_{m} label")
        vals = dict(CS=f"{s:.1f}", CK=f"{a.knee:g}", CX=f"{a.xair:g}", CR=f"{a.vr:g}", CV=f"VF_{m}", CF=f"F_{m}"); n += 1
        print(f"  {b:5s} load {P[b]:6.0f} MW  cores {s:8.1f} MVA  ({vals['CV']}, {vals['CF']})")
    else: vals = dict(CS="0.0", CK=f"{a.knee:g}", CX=f"{a.xair:g}", CR=f"{a.vr:g}", CV="1.0", CF="50.0")
    pl = u.find("paramlist")
    for k, v in vals.items():
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
if n < 17: sys.exit(f"only {n} load buses patched")
print(f"core saturation on {n} load buses: ES {a.es:g} / PT {a.pt:g} GVA, knee {a.knee:g} pu, Xair {a.xair:g} pu, rated {a.vr * 400:g} kV{' (OFF)' if a.off else ''}")
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
