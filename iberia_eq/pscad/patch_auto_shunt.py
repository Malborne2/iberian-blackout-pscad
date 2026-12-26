r"""Part II measure P2: automatic (voltage-controlled) shunt reactors on the Spanish / Portuguese zone load buses (RUNLOG S36 sec 31).
Values and code only: no new storage, node or branch (same pattern as patch_core.py), so the r 76 snapshots of the best chain stay valid.

usage: python iberia_eq/pscad/patch_auto_shunt.py --pscx <case>\v2.pscx --mvar 2000 [--v1 1.085] [--v2 1.095] [--south] [--dry]
Law, per load bus: s = min(1, max(0, (VF - v1) / (v2 - v1))) with the bus's filtered voltage VF_<bus> (the cores' input, 40 ms);
  reactor admittance s x Qr / (400 kV)^2 at 50 Hz in parallel with the load's inductive branch (and the cores): 1/L += s w0 Qr / 400^2.
  Qr = the bus's share of --mvar (Mvar at 400 kV, pro rata to load P, as patch_core), Spain + Portugal; Morocco 0. --south: only the
  southern zones (WAN, CAR, SE, GRA, BAD, CAC, SCE, PT_S).
Dormant before r 76: by default (--pre v68gw4b) each bus starts at its own 40 ms maximum before r 76 in the B2 record + 2 kV and is full
  4 kV higher (SCE 443 kV, BAD / GRA ~436 kV before r 76 in v68gw4b: a fixed 434 kV would act in B2). --pre '' uses --v1 / --v2.
No time delay or latch: both need new storage, which would void the snapshot (a delayed variant needs a cold chain).
Delivered Mvar per bus = s(VF) x Qr x (VF)^2: recomputed offline from the recorded zone voltages (auto_shunt_mvar.py).
Needs patch_core.py first (the inductance TCL it hands to the branch); make_stagec applies core before pat.
"""
import argparse, re, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mvar", type=float, required=True)
ap.add_argument("--v1", type=float, default=1.085); ap.add_argument("--v2", type=float, default=1.095); ap.add_argument("--south", action="store_true"); ap.add_argument("--only", default="", help="comma list of buses that carry all of --mvar (e.g. GRA: one reactor, Part II P2r)"); ap.add_argument("--ramp", default="", help="S36 sec 69: T0:T1 absolute times; the reactors come in linearly between them (code only; P10)")
ap.add_argument("--pre", default="v68gw4b", help="B2 record: per-bus start = its own 40 ms max before r 76 + --margin kV (dormant before r 76 by construction); '' = fixed --v1 / --v2")
ap.add_argument("--margin", type=float, default=2.0); ap.add_argument("--width", type=float, default=4.0)
ap.add_argument("--delay", type=float, default=0.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
if a.delay: sys.exit("patch_auto_shunt: a time delay needs new storage (voids the r 76 snapshot): build it in a cold chain")
if not a.v2 > a.v1: sys.exit("v2 must exceed v1")
tree = ET.parse(a.pscx); root = tree.getroot()
d = [x for x in root.iter("Definition") if x.get("name") == "varrlc0"][0]
have = {p.get("name") for p in d.iter("parameter")}
if "CS" not in have: sys.exit("patch_core.py must be applied first (no CS parameter in varrlc0)")
if "AR" in have: sys.exit("already patched (AR parameter exists)")
cat = d.find("form/category")
for n, desc, v in (("AR", "Automatic reactor rating on this bus [Mvar at 400 kV], 0 = off", "0.0"), ("AV1", "Reactor start voltage [pu]", "1.085"),
                   ("AV2", "Reactor full voltage [pu]", "1.095")) + ((("AT0", "Ramp start time [s]", "0.0"), ("AT1", "Ramp end time [s]", "0.0")) if a.ramp else ()):
    cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="Constant" min="0" max="1E+308" unit="" group="" helpmode="Append"'
                             f' animate="false"><value>{v}</value><cond type="Enable">(RLC==1)</cond><help /></parameter>'))
seg = [s for s in d.iter("segment") if s.get("name") == "Dsdyn"][0]; t = seg.text; anchor = "#ENDIF\n"
core_end = t.find("      ENDIF\n#ENDIF\n", t.find("TCL = 1.0/(1.0/TCL"))   # anchored on the core block (patch_hvdc_p adds an RLC==0 block that ends the same way)
if core_end < 0 or "TCL = 1.0/(1.0/TCL" not in t: sys.exit("varrlc0 Dsdyn: patch_core block not found")
calc = """      IF ($AR .GT. 0.0 .AND. $CV .GT. $AV1) THEN
        TCL = 1.0/(1.0/TCL + MIN(1.0,($CV-$AV1)/($AV2-$AV1))*TWO_PI*50.0*$AR/(400.0**2))
      ENDIF
"""
if a.ramp: calc = calc.replace("MIN(1.0,($CV-$AV1)/($AV2-$AV1))*", "MIN(1.0,($CV-$AV1)/($AV2-$AV1))*MIN(1.0,MAX(0.0,(TIME-$AT0)/($AT1-$AT0)))*")   # sec 69
i = core_end + len("      ENDIF\n"); seg.text = t[:i] + calc + t[i:]
sch = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
us = [u for u in sch.findall("User") if u.get("defn") == "v2:varrlc0"]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
bus = lambda sig: re.sub(r"^[RL]Load_", "", sig)
P = {bus(pv(u)["R"].get("value")): 400.0 ** 2 / float(pv(u)["X0"].get("value")) for u in us if pv(u)["RLC"].get("value") == "0" and pv(u)["R"].get("value").startswith("RLoad_")}
P.pop("MA", None)
SOUTH = {"WAN", "CAR", "SE", "GRA", "BAD", "CAC", "SCE", "PT_S"}
if a.south: P = {b: v for b, v in P.items() if b in SOUTH}
if a.only:
    want = set(a.only.split(",")); miss = want - set(P)
    if miss: sys.exit(f"--only: no load bus {sorted(miss)}")
    P = {b: v for b, v in P.items() if b in want}
ptot = sum(P.values()); n = 0; tot = 0.0
VMAX = {}
if a.pre:                                                         # per-bus thresholds from the record's own levels before r 76
    import os, numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
    t_, c_ = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), a.pre), "v2"); r_ = t_ - 12; k_ = max(1, int(0.04 / (t_[1] - t_[0])))
    for key in {k.split("[")[0][2:] for k in c_ if k.startswith("V_") and k.endswith("[1]")}:
        v_ = np.convolve(np.sqrt(sum(c_[f"V_{key}[{i}]"] ** 2 for i in (1, 2, 3))), np.ones(k_) / k_, "same")[k_:-k_]; VMAX[key] = float(v_[r_[k_:-k_] < 76.0].max())
for u in us:
    q = pv(u); L = q["L"].get("value"); b = bus(L); r_ = 0.0
    if q["RLC"].get("value") == "1" and L.startswith("LLoad_") and b in P:
        if q["CV"].get("value") in ("1.0", "1"): sys.exit(f"{b}: no filtered voltage on the branch (CV)")
        m_ = q["CV"].get("value")[3:]; v1 = (VMAX[m_] + a.margin) / 400.0 if a.pre else a.v1; v2 = v1 + a.width / 400.0 if a.pre else a.v2
        r_ = a.mvar * P[b] / ptot; n += 1; tot += r_; print(f"  {b:5s} load {P[b]:6.0f} MW  reactor {r_:7.1f} Mvar  ({q['CV'].get('value')}: {v1 * 400:.1f} -> {v2 * 400:.1f} kV)")
    else: v1, v2 = a.v1, a.v2
    pl = u.find("paramlist")
    for k, v in (("AR", f"{r_:.2f}"), ("AV1", f"{v1:.5f}"), ("AV2", f"{v2:.5f}")) + ((("AT0", a.ramp.split(":")[0]), ("AT1", a.ramp.split(":")[1])) if a.ramp else ()):
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
if n < (len(P) if a.only else 6 if a.south else 15): sys.exit(f"only {n} load buses patched")
print(f"automatic reactors on {n} load buses: {tot:.0f} Mvar, " + (f"per bus from {a.pre} + {a.margin:g} kV, width {a.width:g} kV" if a.pre else f"{a.v1:g} -> {a.v2:g} pu") + (" (south)" if a.south else ""))
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
