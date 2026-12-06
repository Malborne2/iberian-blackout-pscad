r"""Distribution shunts leave with the shed load (RUNLOG S32 sec 6, agent claude-mac).

usage: python iberia_eq/pscad/patch_dsoshed.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--frac 1.0] [--dry]
Why: build_v2.py lumps every pandapower shunt of a bus (zone line charging Cint, reactors Reac and the fitted distribution
shunt Qdso) into one fixed master:varrlc CSH_<bus>. The LFDD factor (M_ES / M_PT) scales only the load R / L branches, so
after shedding 31 % of the Spanish load the distribution capacitance (Qdso, net -6.0 Gvar in Spain, -1.5 Gvar in Portugal)
stays connected. Feeders disconnected by LFDD take their cable charging with them [inf, physical]. Offline at the recorded
cmA3 states (slip_centre_op.py --lf2 --xd 0.6, keys frsep=1 dsoshed=1): 400 kV -20 ... -35 kV at r 81.7-82.3.
Edit (Main canvas, all CSH_<bus>):  C = hardlimit( C_fix + C_dso x M , 0.05 C_tot , 10 C_tot )
  C_dso = -Qdso_bus / (w 400^2) [uF] from cal_s29/base_vk3_net.p (x --frac), C_fix = C_tot - C_dso (C_tot = the built value),
  M = M_ES (Spanish buses) / M_PT (PT_N, PT_S). With M = 1 (no shedding) C = C_tot exactly: the case is unchanged until LFDD
  acts, so a cold chain on the patched case must reproduce its unpatched twin to the digit up to the first LFDD step.
New components: a new cold stage A is needed (build_rt.py). Records CSHs_CAT and CSHs_MAD (pgb).
"""
import argparse, copy, math, os
import xml.etree.ElementTree as ET
import pandapower as pp
G = 18; W = 2 * math.pi * 50
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--frac", type=float, default=1.0)
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
net = pp.from_pickle(os.path.join(IEQ, "cal_s29", "base_vk3_net.p"))
QD = {net.bus.name[sh.bus]: sh.q_mvar for _, sh in net.shunt.iterrows() if sh["name"].startswith("Qdso")}   # Mvar at 1 pu, + absorbing
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
labs = [u for u in us if u.get("defn") == "master:datalabel"]
if any(pv(l)["Name"].get("value", "").startswith("CSHs_") for l in labs): raise SystemExit("already patched (CSHs_ labels exist)")
csh = [u for u in us if u.get("defn") == "master:varrlc" and pv(u)["Name"].get("value", "").startswith("CSH_")]
gT = [u for u in us if u.get("defn") == "master:gain"][0]; cT = [u for u in us if u.get("defn") == "master:const"][0]
sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]
hlT = [u for u in us if u.get("defn") == "master:hardlimit"][0]; pgT = [u for u in us if u.get("defn") == "master:pgb"][0]; lT = labs[0]
for nm, t in (("gain", gT), ("const", cT), ("hardlimit", hlT)):
    print(f"template {nm}: params {sorted(pv(t))}")
# Placement (S32 sec 6, first v21da build failed): blocks below the content push the later chain patches (patch_oos / drs /
# drvshape, placed at ymax + 12) past the canvas bottom, where they overlap. So the blocks go into an EMPTY rectangle inside
# the current extents (components and wire vertices / segments count as occupied, 3-cell margin), 3 columns x 5 rows.
occ = set()
def mark(x, y, m=3):
    for dx in range(-m, m + 1):
        for dy in range(-m, m + 1): occ.add((x + dx, y + dy))
for u in sch.iter():
    if u.get("x") is None or u.get("y") is None: continue
    bx, by = int(u.get("x")) // G, int(u.get("y")) // G; mark(bx, by)
    for v in u.iter("vertex"):                               # wires: vertices relative to the wire origin; mark the path
        pts = [(bx + int(v.get("x")) // G, by + int(v.get("y")) // G)]
        for px, py in pts: mark(px, py, 1)
    vs = [(bx + int(v.get("x")) // G, by + int(v.get("y")) // G) for v in u.iter("vertex")]
    for (ax, ay), (cx, cy) in zip(vs, vs[1:]):
        for t in range(max(abs(cx - ax), abs(cy - ay)) + 1):
            k = t / max(1, max(abs(cx - ax), abs(cy - ay))); mark(round(ax + k * (cx - ax)), round(ay + k * (cy - ay)), 1)
XS = [xy(u)[0] for u in us]; YS = [xy(u)[1] for u in us]
CW, RH, NC, NR = 40, 7, 3, 5                                  # cell width / row height (grid), 3 columns x 5 rows
BW, BH = CW * NC + 4, RH * NR + 6
def free(x, y): return all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit(f"no free {BW} x {BH} rectangle inside the canvas extents: place by hand")
x00, y00 = spot; nid = [1_510_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
print(f"{len(csh)} bus shunts CSH_*; free {BW} x {BH} rectangle at grid ({x00}, {y00}) inside x {min(XS)}-{max(XS)}, y {min(YS)}-{max(YS)}")
row = 0
for u in sorted(csh, key=lambda u: pv(u)["Name"].get("value")):
    sb = pv(u)["Name"].get("value")[4:]; bus = sb.replace("_", "-") if sb.startswith("PT") or sb in ("CAT_S",) else sb
    if pv(u)["RLC"].get("value") != "2": print(f"  {sb}: not a capacitor (RLC {pv(u)['RLC'].get('value')}): skipped"); continue
    try: ctot = float(pv(u)["C"].get("value"))
    except ValueError: raise SystemExit(f"{sb}: C is already a signal ({pv(u)['C'].get('value')})")
    if bus not in QD: print(f"  {sb}: no Qdso for bus {bus}: unchanged"); continue
    cd = -QD[bus] * 1e6 / (W * 400.0 ** 2) * a.frac; cf = ctot - cd; m = "M_PT" if sb.startswith("PT") else "M_ES"
    print(f"  {sb:5s} C_tot {ctot:8.4f} uF = C_fix {cf:8.4f} + C_dso {cd:8.4f} x {m}   (Qdso {QD[bus]:+7.1f} Mvar)")
    if ctot * 0.05 > cf + cd * 0.05: print(f"     note: at M = 0.05 the floor 0.05 C_tot binds")
    x0 = x00 + 4 + CW * (row // NR); y = y00 + 4 + RH * (row % NR); row += 1
    put(lT, x0 - 2, y, Name=m); put(gT, x0, y, G=f"{cd:.6g}"); put(lT, x0 + 2, y, Name=f"CSHd_{sb}")
    put(cT, x0 + 6, y + 2, Value=f"{cf:.6g}"); put(lT, x0 + 8, y + 2, Name=f"CSHf_{sb}")
    put(sjT, x0 + 14, y, D="1", F="1"); put(lT, x0 + 12, y, Name=f"CSHd_{sb}"); put(lT, x0 + 14, y + 2, Name=f"CSHf_{sb}"); put(lT, x0 + 16, y, Name=f"CSHx_{sb}")
    hl = {"UL": f"{10 * ctot:.6g}", "LL": f"{0.05 * ctot:.6g}"}
    put(hlT, x0 + 22, y, **{k: v for k, v in hl.items() if k in pv(hlT)}); put(lT, x0 + 20, y, Name=f"CSHx_{sb}"); put(lT, x0 + 24, y, Name=f"CSHs_{sb}")
    pv(u)["C"].set("value", f"CSHs_{sb}")
    if sb in ("CAT", "MAD"): put(pgT, x0 + 30, y - 2, Name=f"CSHs_{sb}"); put(lT, x0 + 30, y - 2, Name=f"CSHs_{sb}")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
