r"""Part II measure P4b (added case): STATCOMs absorbing reactive power on the Spanish / Portuguese zone load buses (RUNLOG S36 sec 32).
Built from patch_auto_shunt.py (P2) with its own parameters SQ / SV1 / SV2, so both can be combined; a STATCOM is current-limited, so the
absorbed Q scales with VF (Q = s x SQ x VF), a reactor with VF^2. Rating = --mvar at 1 pu, pro rata to load as P2.
Values and code only: no new storage, node or branch (same pattern as patch_core.py), so the r 76 snapshots of the best chain stay valid.

usage: python iberia_eq/pscad/patch_statcom.py --pscx <case>\v2.pscx --mvar 2000 [--v1 1.085] [--v2 1.095] [--south] [--dry]
       or (planned e-STATCOMs, S36 sec 141): --layout CAR:150+CYL:150+SCE:300 --v1-from v76kb1[@1] --width 8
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
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mvar", type=float, default=0.0)
ap.add_argument("--layout", default="", help="rating per bus, BUS:MVAR+BUS:MVAR (other buses 0), instead of --mvar pro rata to load")
ap.add_argument("--v1-from", default="", help="with --layout: RUN[@r]; each bus starts at its own 40 ms voltage, mean over r-0.5..r (default r 1); full --width kV higher")
ap.add_argument("--v1", type=float, default=1.085); ap.add_argument("--v2", type=float, default=1.095); ap.add_argument("--south", action="store_true")
ap.add_argument("--pre", default="v68gw4b", help="B2 record: per-bus start = its own 40 ms max before r 76 + --margin kV (dormant before r 76 by construction); '' = fixed --v1 / --v2")
ap.add_argument("--margin", type=float, default=2.0); ap.add_argument("--width", type=float, default=4.0)
ap.add_argument("--delay", type=float, default=0.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
ALIAS = {"CAR": "WAN"}   # S36 sec 141: Carmona was split off WAN and has no filter of its own; its device reads VF_WAN, start = WAN's voltage (paper option A)
LAY = {x.split(":")[0]: float(x.split(":")[1]) for x in a.layout.split("+") if x}
if bool(LAY) == (a.mvar > 0): sys.exit("give --mvar or --layout, one of them")
if bool(a.v1_from) != bool(LAY): sys.exit("--layout and --v1-from go together")
if LAY: a.pre = ""
if a.delay: sys.exit("patch_statcom: a time delay needs new storage (voids the r 76 snapshot): build it in a cold chain")
if not a.v2 > a.v1: sys.exit("v2 must exceed v1")
tree = ET.parse(a.pscx); root = tree.getroot()
d = [x for x in root.iter("Definition") if x.get("name") == "varrlc0"][0]
have = {p.get("name") for p in d.iter("parameter")}
if "CS" not in have: sys.exit("patch_core.py must be applied first (no CS parameter in varrlc0)")
if "SQ" in have: sys.exit("already patched (SQ parameter exists)")
cat = d.find("form/category")
for n, desc, v in (("SQ", "STATCOM rating on this bus [Mvar at 1 pu], 0 = off", "0.0"), ("SV1", "STATCOM start voltage [pu]", "1.085"),
                   ("SV2", "STATCOM full voltage [pu]", "1.095")):
    cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="Constant" min="0" max="1E+308" unit="" group="" helpmode="Append"'
                             f' animate="false"><value>{v}</value><cond type="Enable">(RLC==1)</cond><help /></parameter>'))
seg = [s for s in d.iter("segment") if s.get("name") == "Dsdyn"][0]; t = seg.text; anchor = "#ENDIF\n"
core_end = t.find("      ENDIF\n#ENDIF\n", t.find("TCL = 1.0/(1.0/TCL"))   # anchored on the core block (patch_hvdc_p adds an RLC==0 block that ends the same way)
if core_end < 0 or "TCL = 1.0/(1.0/TCL" not in t: sys.exit("varrlc0 Dsdyn: patch_core block not found")
calc = """      IF ($SQ .GT. 0.0 .AND. $CV .GT. $SV1) THEN
        TCL = 1.0/(1.0/TCL + MIN(1.0,($CV-$SV1)/($SV2-$SV1))*TWO_PI*50.0*$SQ/(MAX(0.5,$CV)*400.0**2))
      ENDIF
"""
i = core_end + len("      ENDIF\n"); seg.text = t[:i] + calc + t[i:]
sch = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
us = [u for u in sch.findall("User") if u.get("defn") == "v2:varrlc0"]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
bus = lambda sig: re.sub(r"^[RL]Load_", "", sig)
P = {bus(pv(u)["R"].get("value")): 400.0 ** 2 / float(pv(u)["X0"].get("value")) for u in us if pv(u)["RLC"].get("value") == "0" and pv(u)["R"].get("value").startswith("RLoad_")}
P.pop("MA", None)
SOUTH = {"WAN", "CAR", "SE", "GRA", "BAD", "CAC", "SCE", "PT_S"}
if a.south: P = {b: v for b, v in P.items() if b in SOUTH}
ptot = sum(P.values()); n = 0; tot = 0.0
if set(LAY) - set(P): sys.exit(f"--layout names buses without a load branch: {sorted(set(LAY) - set(P))}")
V1 = {}
if LAY:
    import os, numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
    run_, r1_ = (a.v1_from.split("@") + ["1"])[:2]; r1_ = float(r1_)
    t_, c_ = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), run_), "v2"); k_ = max(1, int(0.04 / (t_[1] - t_[0]))); w_ = (t_ - 12 > r1_ - 0.5) & (t_ - 12 <= r1_)
    for key in LAY: m2_ = ALIAS.get(key, key); V1[key] = float(np.convolve(np.sqrt(sum(c_[f"V_{m2_}[{i}]"] ** 2 for i in (1, 2, 3))), np.ones(k_) / k_, "same")[w_].mean())
VMAX = {}
if a.pre:                                                         # per-bus thresholds from the record's own levels before r 76
    import os, numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
    t_, c_ = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), a.pre), "v2"); r_ = t_ - 12; k_ = max(1, int(0.04 / (t_[1] - t_[0])))
    for key in {k.split("[")[0][2:] for k in c_ if k.startswith("V_") and k.endswith("[1]")}:
        v_ = np.convolve(np.sqrt(sum(c_[f"V_{key}[{i}]"] ** 2 for i in (1, 2, 3))), np.ones(k_) / k_, "same")[k_:-k_]; VMAX[key] = float(v_[r_[k_:-k_] < 76.0].max())
for u in us:
    q = pv(u); L = q["L"].get("value"); b = bus(L); r_ = 0.0
    if LAY and q["RLC"].get("value") == "1" and L.startswith("LLoad_") and b in LAY:
        m_ = ALIAS.get(b, b)
        if q["CV"].get("value") != f"VF_{m_}": sys.exit(f"{b}: the branch reads {q['CV'].get('value')}, not VF_{m_}")
        v1 = V1[b] / 400.0; v2 = v1 + a.width / 400.0; r_ = LAY[b]; n += 1; tot += r_; print(f"  {b:5s} STATCOM {r_:7.1f} Mvar  (VF_{m_}: {v1 * 400:.2f} -> {v2 * 400:.2f} kV)")
    elif not LAY and q["RLC"].get("value") == "1" and L.startswith("LLoad_") and b in P:
        if q["CV"].get("value") in ("1.0", "1"): sys.exit(f"{b}: no filtered voltage on the branch (CV)")
        m_ = q["CV"].get("value")[3:]; v1 = (VMAX[m_] + a.margin) / 400.0 if a.pre else a.v1; v2 = v1 + a.width / 400.0 if a.pre else a.v2
        r_ = a.mvar * P[b] / ptot; n += 1; tot += r_; print(f"  {b:5s} load {P[b]:6.0f} MW  STATCOM {r_:7.1f} Mvar  ({q['CV'].get('value')}: {v1 * 400:.1f} -> {v2 * 400:.1f} kV)")
    else: v1, v2 = a.v1, a.v2
    pl = u.find("paramlist")
    for k, v in (("SQ", f"{r_:.2f}"), ("SV1", f"{v1:.5f}"), ("SV2", f"{v2:.5f}")):
        if k in q: q[k].set("value", v)
        else: ET.SubElement(pl, "param", name=k, value=v)
if (n != len(LAY)) if LAY else (n < (6 if a.south else 15)): sys.exit(f"only {n} load buses patched")
print(f"STATCOMs on {n} load buses: {tot:.0f} Mvar, " + (f"rating per bus, start at the {a.v1_from} voltage, width {a.width:g} kV" if LAY else f"per bus from {a.pre} + {a.margin:g} kV, width {a.width:g} kV" if a.pre else f"{a.v1:g} -> {a.v2:g} pu") + (" (south)" if a.south else ""))
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
