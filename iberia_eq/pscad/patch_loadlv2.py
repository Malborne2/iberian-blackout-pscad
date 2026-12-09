r"""Low-voltage segment of the zone-load P law, stateless form (RUNLOG S34 sec 1, agent claude-main). Signal blocks only: 0 nodes.

usage: python iberia_eq/pscad/patch_loadlv2.py --pscx <case>\v2.pscx --vb 0.5 --al 2 [--vz 0.3] [--dry]     (patch a fresh case)
       python iberia_eq/pscad/patch_loadlv2.py --pscx <case>\v2.pscx --vb 0.7 --al 1 --reset                 (change vb / aL / vz
                                                                                                              of a patched case)
Same law as patch_loadlv.py (S33 sec 33): P = P0 V^0.8 for V >= vb, P0 vb^0.8 (V / vb)^aL for vz <= V < vb, constant impedance
below vz; vb 0.5 aL 2 = today's law. Difference: patch_loadlv put vb into the limits of two stateful 20 ms filters (realpole Min
/ Max, YO 0), so a variant had a different cold start (v28L1-L3 stage B1 differ from L0 before any dip: Granada 44.4 / 39.9 /
49.1 vs 51.6 s, S34 sec 1) and could not share a snapshot. Here, per load:
  VLU = realpole(VPU, 20 ms) clamped [VZMIN 0.3, 1.5]          (one filter, the same in every variant)
  VFL = hardlimit(VLU, vb, 1.5)  -> ^1.2 -> LVA                (stateless)
  VFB = hardlimit(VLU, vz, vb)   -> ^(2 - aL) -> LVB           (stateless)
  YRLoad = LVA * LVB / vb^(2 - aL)                              (feeds the zone-load gain, input label renamed as patch_loadlv)
so vb / vz / aL sit only in stateless blocks: a variant restarted from the snapshot of another variant is identical to it until a
bus filter falls below vb (no mid-run switch, no state mismatch). --reset rewrites those values in place (located by the labels
VFL_ / VFB_ / LVB_ / YRLoad_ next to each block).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18; VZMIN = 0.3
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--vb", type=float, required=True)
ap.add_argument("--al", type=float, required=True); ap.add_argument("--vz", type=float, default=0.3)
ap.add_argument("--reset", action="store_true"); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
if not (0.5 <= a.vb <= 1.0 and VZMIN <= a.vz < a.vb): raise SystemExit(f"need 0.5 <= vb <= 1.0 and {VZMIN} <= vz < vb")
tree = ET.parse(a.pscx); root = tree.getroot()
main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
val = lambda u, k: pv(u)[k].get("value") if k in pv(u) else None
lab = [u for u in us if u.get("defn") == "master:datalabel"]
at = {}
for u in lab: at.setdefault((int(u.get("x")), int(u.get("y"))), []).append(u)
ex = 2.0 - a.al; k = 1.0 / a.vb ** ex
patched = sorted({val(u, "Name")[7:] for u in lab if (val(u, "Name") or "").startswith("YRLoad_")})

if a.reset:
    if not patched: raise SystemExit("not patched (no YRLoad_ labels)")
    byxy = {(int(u.get("x")), int(u.get("y"))): u for u in us if u.get("defn") != "master:datalabel"}
    def block_before(name, defn):                          # the block whose output label (2 grid right of it) is <name>
        ls = [u for u in lab if val(u, "Name") == name and (int(u.get("x")) - 2 * G, int(u.get("y"))) in byxy
              and byxy[(int(u.get("x")) - 2 * G, int(u.get("y")))].get("defn") == defn]
        if len(ls) != 1: raise SystemExit(f"{name}: {len(ls)} {defn} blocks found before it")
        return byxy[(int(ls[0].get("x")) - 2 * G, int(ls[0].get("y")))]
    for b in patched:
        pv(block_before(f"VFL_{b}", "master:hardlimit"))["LL"].set("value", f"{a.vb:g}")
        hb = pv(block_before(f"VFB_{b}", "master:hardlimit")); hb["UL"].set("value", f"{a.vb:g}"); hb["LL"].set("value", f"{a.vz:g}")
        pv(block_before(f"LVB_{b}", "master:x_power_y"))["y"].set("value", f"{ex:.4f}")
        pv(block_before(f"YRLoad_{b}", "master:gain"))["G"].set("value", f"{k:.8g}")
    print(f"reset {len(patched)} loads: vb {a.vb} aL {a.al} vz {a.vz} (exponent {ex:g}, gain {k:.6g})")
    if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
    raise SystemExit(0)

if patched: raise SystemExit("already patched (YRLoad_ labels exist): use --reset")
T = lambda df: [u for u in us if u.get("defn") == df][0]
lT, rpT, xpT, muT, gT, hlT = (T(d) for d in ("master:datalabel", "master:realpole", "master:x_power_y", "master:mult", "master:gain",
                                            "master:hardlimit"))
loads = []                                                 # load R branches: x_power_y y = 1.2 between VF_<b> and XR<..>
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
occ = set()                                                # empty rectangle (patch_loadlv.py method)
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
RW, RH, NC = 30, 7, 2; NR = -(-len(loads) // NC); BW, BH = (RW + 4) * NC + 4, RH * NR + 6
free = lambda x, y: all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit(f"no free {BW} x {BH} rectangle: place by hand")
x00, y00 = spot; nid = [1_570_000_000]
def put(tmpl, gx, gy, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(gx * G)); e.set("y", str(gy * G)); q = pv(e)
    for kk, v in kv.items(): q[kk].set("value", str(v))
    sch.append(e); return e
print(f"vb {a.vb} aL {a.al} vz {a.vz}: Y = hl(VLU,vb,1.5)^1.2 * hl(VLU,vz,vb)^{ex:g} * {k:.6g}; free rectangle at grid ({x00}, {y00})")
for j, (b, sig, gl) in enumerate(loads):
    x0 = x00 + 4 + (RW + 4) * (j // NR); y = y00 + 4 + RH * (j % NR)
    put(lT, x0, y, Name=f"VPU_{b}"); put(rpT, x0 + 2, y, T="0.02", G="1.0", Max="1.5", Min=f"{VZMIN:g}", YO="0.0", Limit="1")
    put(lT, x0 + 4, y, Name=f"VLU_{b}")
    put(lT, x0 + 6, y, Name=f"VLU_{b}"); put(hlT, x0 + 8, y, UL="1.5", LL=f"{a.vb:g}", Limit="0"); put(lT, x0 + 10, y, Name=f"VFL_{b}")
    put(lT, x0 + 12, y, Name=f"VFL_{b}"); put(xpT, x0 + 14, y, y="1.2000"); put(lT, x0 + 16, y, Name=f"LVA_{b}")
    put(lT, x0 + 6, y + 3, Name=f"VLU_{b}"); put(hlT, x0 + 8, y + 3, UL=f"{a.vb:g}", LL=f"{a.vz:g}", Limit="0"); put(lT, x0 + 10, y + 3, Name=f"VFB_{b}")
    put(lT, x0 + 12, y + 3, Name=f"VFB_{b}"); put(xpT, x0 + 14, y + 3, y=f"{ex:.4f}"); put(lT, x0 + 16, y + 3, Name=f"LVB_{b}")
    put(lT, x0 + 18, y, Name=f"LVA_{b}"); put(muT, x0 + 20, y); put(lT, x0 + 20, y + 2, Name=f"LVB_{b}"); put(lT, x0 + 22, y, Name=f"LVC_{b}")
    put(lT, x0 + 24, y, Name=f"LVC_{b}"); put(gT, x0 + 26, y, G=f"{k:.8g}"); put(lT, x0 + 28, y, Name=f"YRLoad_{b}")
    pv(gl)["Name"].set("value", f"YRLoad_{b}")
    print(f"  {b:6s} {sig} -> YRLoad_{b}")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
