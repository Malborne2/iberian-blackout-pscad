r"""Move a share of the Catalan zone load from bus CAT to CAT-S (RUNLOG S34 sec 10, agent claude-main). Signal blocks + 2 branches.

usage: python iberia_eq/pscad/patch_catload.py --pscx C:\PSCAD_work\<case>\v2.pscx --f 0.25 [--dry]
Why: the Catalonia split (S31 sec 104 / 116, patch_catsplit.py, reduce_fullnet --cat-split 1.5) put every Catalan substation west of
1.5 E (Asco, Vandellos, Tarragona / Lleida area) into CAT-S but left all Catalan load on CAT, the border-side bus 30.4 ohm from the
French hub. Offline (fullnet_swing key catls, S34 sec 8) a share 0.25 moves the slip-phase plateau onto the report. Value [inf]:
Lleida + Tarragona ~1/4 of Catalan demand, to be sourced.
Patch (same law as the offline key: the CAT admittance is split; the CAT-S part sees the CAT-S voltage):
  - the CAT load branches VLoad_CAT (R: RLoad_CAT, L: LLoad_CAT) are driven by RLoad_CATm = RLoad_CAT / (1 - f) and LLoad_CATm;
  - a copy of each branch, Name VLoad_CATs, driven by RLoad_CATs = RLoad_CAT / f, sits on node B_CAT_S (node label on port A,
    port B grounded as the original); X0 start values scaled the same way.
No new electrical node (branches to ground on an existing node). Needs a new cold stage A.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--f", type=float, required=True); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
if not 0.0 < a.f < 1.0: raise SystemExit("need 0 < f < 1")
tree = ET.parse(a.pscx); root = tree.getroot()
sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
val = lambda u, k: pv(u)[k].get("value") if k in pv(u) else None
if any((val(u, "Name") or "") == "VLoad_CATs" for u in us): raise SystemExit("already patched (VLoad_CATs exists)")
br = [u for u in us if u.get("defn", "").endswith("varrlc0") and val(u, "Name") == "VLoad_CAT"]
if len(br) != 2: raise SystemExit(f"{len(br)} VLoad_CAT branches (expected R and L)")
gnd = {(int(u.get("x")), int(u.get("y"))): u for u in us if u.get("defn") == "master:ground"}
T = lambda df: [u for u in us if u.get("defn") == df][0]
lT, gT, nT = T("master:datalabel"), T("master:gain"), T("master:nodelabel")
occ = set()                                                     # free rectangle (patch_loadlv.py method)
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
XS = [int(u.get("x")) // G for u in us]; YS = [int(u.get("y")) // G for u in us]; BW, BH = 30, 20
free = lambda x, y: all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit("no free rectangle")
x0, y0 = spot; nid = [1_580_000_000]
def put(tmpl, gx, gy, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(gx * G)); e.set("y", str(gy * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
for j, b in enumerate(br):
    field = "R" if val(b, "RLC") == "0" else "L"; sig = val(b, field); x0v = float(val(b, "X0")); y = y0 + 4 + 8 * j
    put(lT, x0 + 4, y, Name=sig); put(gT, x0 + 6, y, G=f"{1.0 / (1.0 - a.f):.8g}"); put(lT, x0 + 8, y, Name=sig + "m")
    put(lT, x0 + 4, y + 3, Name=sig); put(gT, x0 + 6, y + 3, G=f"{1.0 / a.f:.8g}"); put(lT, x0 + 8, y + 3, Name=sig + "s")
    pv(b)[field].set("value", sig + "m"); pv(b)["X0"].set("value", f"{x0v / (1.0 - a.f):.6g}")
    bx, by = int(b.get("x")), int(b.get("y")); g0 = gnd.get((bx + 36, by))
    if g0 is None: raise SystemExit(f"{sig}: no ground at port B of the original branch")
    c = copy.deepcopy(b); nid[0] += 1; c.set("id", str(nid[0])); cx, cy = (x0 + 16) * G, (y0 + 4 + 8 * j) * G; c.set("x", str(cx)); c.set("y", str(cy))
    pv(c)["Name"].set("value", "VLoad_CATs"); pv(c)[field].set("value", sig + "s"); pv(c)["X0"].set("value", f"{x0v / a.f:.6g}"); sch.append(c)
    gc = copy.deepcopy(g0); nid[0] += 1; gc.set("id", str(nid[0])); gc.set("x", str(cx + 36)); gc.set("y", str(cy)); sch.append(gc)
    put(nT, cx // G, cy // G, Name="B_CAT_S")
    print(f"  {sig}: CAT branch -> {sig}m (/ {1 - a.f:g}), new CAT-S branch {sig}s (/ {a.f:g}) at ({cx}, {cy}); X0 {x0v:g} -> {x0v / (1 - a.f):.6g} / {x0v / a.f:.6g}")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
