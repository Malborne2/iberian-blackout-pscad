r"""Low-voltage segment of the zone-load P law (RUNLOG S33 sec 33, agent claude-mac). Signal blocks only: 0 electrical nodes.

usage: python iberia_eq/pscad/patch_loadlv.py --pscx C:\PSCAD_work\<root>\<case>\v2.pscx --vb 0.7 --al 0 [--vz 0.3] [--dry]
Today (build_v2 exp_branch): R = base * VF^(2 - alpha), alpha = 0.8 ([FR] Table 4-23 load model #2), VF = realpole(VPU, 20 ms)
clamped 0.5-1.5, so P = P0 V^0.8 above 0.5 pu and constant impedance (P ~ V^2) below. The report fits that law on slow
0.95-1.1 pu data only; in the slip (V_CAT 0.3-0.5 pu for cycles) the composite-load literature (WECC CMLD, NERC 2016) has motors
and regulated / electronic loads that do not fall like an impedance.
Patch, per Spanish/Portuguese zone load R branch (x_power_y y = 1.2 fed by VF_<b>; the HVDC branch y = 2.0 is left alone):
  Y = VFL^(2 - alpha) * VFB^(2 - aL) / vb^(2 - aL)
  VFL = realpole(VPU, 20 ms) clamped [vb, 1.5]; VFB = realpole(VPU, 20 ms) clamped [vz, vb]
so P = P0 V^alpha for V >= vb (unchanged), P = P0 vb^alpha (V / vb)^aL for vz <= V < vb, constant impedance below vz
(constant power down to 0 V is numerically and physically unsound: PSS/E PQBRAK-type floor). aL = 2: today's law when vb = 0.5.
Dormant before r 80 when every bus stays above vb (all > 0.9 pu, S33 sec 33). The gain's input label XRLoad_<b> is renamed
YRLoad_<b>; the old x_power_y stays (unused output). Needs a new cold stage A (structure change); check stage A + B1 against v25r.
"""
import argparse, copy, os
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--vb", type=float, required=True)
ap.add_argument("--al", type=float, required=True); ap.add_argument("--vz", type=float, default=0.3); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
if not (0.5 <= a.vb <= 1.0 and 0.0 < a.vz < a.vb): raise SystemExit("need 0.5 <= vb <= 1.0 and 0 < vz < vb")
tree = ET.parse(a.pscx); root = tree.getroot()
main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
val = lambda u, k: pv(u)[k].get("value") if k in pv(u) else None
lab = [u for u in us if u.get("defn") == "master:datalabel"]
if any(val(u, "Name", ).startswith("YRLoad_") for u in lab): raise SystemExit("already patched (YRLoad_ labels exist)")
at = {}
for u in lab: at.setdefault((int(u.get("x")), int(u.get("y"))), []).append(u)
T = lambda df, f=lambda u: True: [u for u in us if u.get("defn") == df and f(u)][0]
lT, rpT, xpT, muT, gT = (T(d) for d in ("master:datalabel", "master:realpole", "master:x_power_y", "master:mult", "master:gain"))
# load R branches: x_power_y y = 1.2000 whose IN label is VF_<b> and OUT label XRLoad_<b>; the gain whose IN label is XRLoad_<b>
loads = []
for u in us:
    if u.get("defn") != "master:x_power_y" or abs(float(val(u, "y")) - 1.2) > 1e-6: continue
    x, y = int(u.get("x")), int(u.get("y"))
    li = [val(d, "Name") for d in at.get((x - 36, y), [])]; lo = [val(d, "Name") for d in at.get((x + 36, y), [])]
    vin = [n for n in li if n.startswith("VF_")]; xo = [n for n in lo if n.startswith("XR")]
    if len(vin) != 1 or len(xo) != 1: raise SystemExit(f"x_power_y at {x},{y}: labels {li} / {lo} not the load pattern: check by hand")
    b = vin[0][3:]; sig = xo[0]
    gi = [g for g in us if g.get("defn") == "master:gain" and any(val(d, "Name") == sig for d in at.get((int(g.get("x")) - 36, int(g.get("y"))), []))]
    if len(gi) != 1: raise SystemExit(f"{sig}: {len(gi)} gains take it as input (expected 1)")
    gl = [d for d in at[(int(gi[0].get("x")) - 36, int(gi[0].get("y")))] if val(d, "Name") == sig][0]
    loads.append((b, sig, gl))
print(f"{len(loads)} load R branches: {[b for b, _, _ in loads]}")
if len(loads) != 16: raise SystemExit("expected 16 zone-load R branches (S30 sec 7 / build log): check by hand")
# empty rectangle (patch_dsoshed2.py method)
occ = set()
def mark(x, y, m=3):
    for dx in range(-m, m + 1):
        for dy in range(-m, m + 1): occ.add((x + dx, y + dy))
for u in sch.iter():
    if u.get("x") is None or u.get("y") is None: continue
    bx, by = int(u.get("x")) // G, int(u.get("y")) // G; mark(bx, by)
    vs = [(bx + int(v.get("x")) // G, by + int(v.get("y")) // G) for v in u.iter("vertex")]
    for (ax, ay), (cx, cy) in zip(vs, vs[1:]):
        n_ = max(abs(cx - ax), abs(cy - ay), 1)
        for t in range(n_ + 1): mark(round(ax + t / n_ * (cx - ax)), round(ay + t / n_ * (cy - ay)), 1)
XS = [int(u.get("x")) // G for u in us]; YS = [int(u.get("y")) // G for u in us]
RW, RH, NC = 26, 7, 2; NR = -(-len(loads) // NC); BW, BH = (RW + 4) * NC + 4, RH * NR + 6
free = lambda x, y: all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit(f"no free {BW} x {BH} rectangle: place by hand")
x00, y00 = spot; nid = [1_560_000_000]
def put(tmpl, gx, gy, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(gx * G)); e.set("y", str(gy * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
ex = 2.0 - a.al; k = 1.0 / a.vb ** ex
print(f"vb {a.vb} aL {a.al} vz {a.vz}: Y = VFL^1.2 * VFB^{ex:g} * {k:.6g}; free rectangle at grid ({x00}, {y00})")
for j, (b, sig, gl) in enumerate(loads):
    x0 = x00 + 4 + (RW + 4) * (j // NR); y = y00 + 4 + RH * (j % NR)
    put(lT, x0, y, Name=f"VPU_{b}"); put(rpT, x0 + 2, y, T="0.02", G="1.0", Max="1.5", Min=f"{a.vb:g}", YO="0.0", Limit="1"); put(lT, x0 + 4, y, Name=f"VFL_{b}")
    put(lT, x0 + 6, y, Name=f"VFL_{b}"); put(xpT, x0 + 8, y, y="1.2000"); put(lT, x0 + 10, y, Name=f"LVA_{b}")
    put(lT, x0, y + 3, Name=f"VPU_{b}"); put(rpT, x0 + 2, y + 3, T="0.02", G="1.0", Max=f"{a.vb:g}", Min=f"{a.vz:g}", YO="0.0", Limit="1"); put(lT, x0 + 4, y + 3, Name=f"VFB_{b}")
    put(lT, x0 + 6, y + 3, Name=f"VFB_{b}"); put(xpT, x0 + 8, y + 3, y=f"{ex:.4f}"); put(lT, x0 + 10, y + 3, Name=f"LVB_{b}")
    put(lT, x0 + 12, y, Name=f"LVA_{b}"); put(muT, x0 + 14, y); put(lT, x0 + 14, y + 2, Name=f"LVB_{b}"); put(lT, x0 + 16, y, Name=f"LVC_{b}")
    put(lT, x0 + 18, y, Name=f"LVC_{b}"); put(gT, x0 + 20, y, G=f"{k:.8g}"); put(lT, x0 + 22, y, Name=f"YRLoad_{b}")
    pv(gl)["Name"].set("value", f"YRLoad_{b}")
    print(f"  {b:6s} {sig} -> YRLoad_{b}")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
