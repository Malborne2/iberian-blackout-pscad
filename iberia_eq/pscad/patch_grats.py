r"""Granada TS1 node GRA_TS (Huéneja [inf]) in the PSCAD v2 case (RUNLOG S34c sec 87; design S34c sec 59 / 63, SOURCES 17.2).

usage: python iberia_eq\pscad\patch_grats.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--dry]
Called by build_rt.py --grats right after make_replay (in place on the replay copy). Default builds never call it.
Changes (Main canvas, file edit, same technique as patch_catsplit.py):
  L19 GRA -> SE (54.2 ohm)  becomes GRA -> GRA_TS: far-end label B_SE -> B_GRA_TS, X -> --x1 (29.1 ohm; R, zero sequence scaled
                            alike), C -> Caparacena-Huéneja charging (--km1 72.85 km x 11 nF/km = 0.801 uF, 40 Mvar; Cz1 alike)
  new L19T GRA_TS - SE      copy of the old L19: X -> --x2 (39.1 ohm), C kept (Huéneja-Tabernas, 33 Mvar)
  CSH_GRA (GRA bus shunt)   C minus the Caparacena-Huéneja charging now in L19 (pp_v2 GRATS: 72.85 km out of 'Cint GRA',
                            -260 Mvar in cal_s29): total charging of the area unchanged
  R1_Granada (RES_Plant Sbase 394.44): busbar wire to its AC port removed, label B_GRA_TS on the port, measuring V_GRA_TS; its
                            relay (MeasSide 0) then reads the GRA_TS voltage. Its own data (Kpf etc.) unchanged.
  recorder V_GRA_TS         copy of the V_GRA pgb + datalabel pair (build_rt.py --grats reads V_GRA_TS[1..3] for the relay pre)
+1 electrical bus = +3 PSCAD nodes (Educational limit 200; v37 / c4t builds 186). Unit Ph0 / V0 unchanged (the cold stage
settles the ~1-2 deg change at GRA). X values: reduce_fullnet.py --open --split-sub "neja:GRA-TS" (corridor_x_fit_open_grats.csv);
the other corridors stay as built (their refit moves <= 2 ohm, GRA-WAN 41.1 -> 43.2; not applied: node-only change).
"""
import argparse, copy, csv, math, os, random
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
W50 = 2 * math.pi * 50
XF = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"])
      for r in csv.DictReader(open(os.path.join(IEQ, "corridor_x_fit_open_grats.csv"), encoding="utf-8"))}
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true")
ap.add_argument("--x1", type=float, default=XF[("GRA", "GRA-TS")], help="GRA - GRA_TS reactance [ohm] (fit 29.1)")
ap.add_argument("--x2", type=float, default=XF[("GRA-TS", "SE")], help="GRA_TS - SE reactance [ohm] (fit 39.1)")
ap.add_argument("--km1", type=float, default=72.85, help="Caparacena-Huéneja km (lines_full_v2.csv, OSM; SOURCES 17.2)")
ap.add_argument("--cnf", type=float, default=11.0, help="line capacitance nF/km [EXT-3]")
ap.add_argument("--at", default="3060,9000", help="free canvas spot (raw units) for the new line and the recorder")
ap.add_argument("--seed", type=int, default=3485, help="ids of the new elements (deterministic output)")
a = ap.parse_args(); random.seed(a.seed)
tree = ET.parse(a.pscx); root = tree.getroot()
main = [d for d in root.find("definitions") if d.get("name") == "Main"][0]; sch = main.find("schematic")
def prm(u): return {p.get("name"): p for p in u.iter("param")}
def val(u, k): return prm(u)[k].get("value") if k in prm(u) else None
def nid(): return str(random.randint(10 ** 9, 2 * 10 ** 9 - 1))
els = list(sch)
if any(e.get("defn") == "master:nodelabel" and val(e, "Name") == "B_GRA_TS" for e in els): raise SystemExit("already patched (B_GRA_TS exists)")
def find(defn, **kv): return [e for e in els if e.get("defn") == defn and all(val(e, k) == v for k, v in kv.items())]
def label_at(x, y): return [e for e in els if e.get("defn") == "master:nodelabel" and (int(e.get("x")), int(e.get("y"))) == (x, y)]
log = []
def xof(e): return float(val(e, "Lp1")) * W50
def setx(e, x_new):
    p = prm(e); k = x_new / xof(e)
    for n in ("Rp1", "Lp1", "Rz1", "Lz1"): p[n].set("value", f"{float(p[n].get('value')) * k:.6g}")
    log.append(f"{val(e, 'Name')}: X x {k:.4f} -> {x_new:.2f} ohm")
# ---- L19 = GRA -> SE
L19 = find("master:pi_section", Name="L19"); assert len(L19) == 1, "L19"; L19 = L19[0]
far = label_at(int(L19.get("x")) + 18, int(L19.get("y"))); assert len(far) == 1 and val(far[0], "Name") == "B_SE", "L19 far end B_SE"
assert abs(xof(L19) - 54.2) < 0.3, f"L19 X {xof(L19):.2f} (expected GRA-SE 54.2)"
c_old = float(val(L19, "Cp1")); q_old = (400e3) ** 2 * W50 * c_old * 1e-6 / 1e6
L19T = copy.deepcopy(L19)                                             # data of the old line for GRA_TS - SE
c1 = a.km1 * a.cnf * 1e-3                                             # uF (km x nF/km)
prm(far[0])["Name"].set("value", "B_GRA_TS"); log.append("L19 far end B_SE -> B_GRA_TS")
setx(L19, a.x1)
kc = c1 / c_old
for n in ("Cp1", "Cz1"): prm(L19)[n].set("value", f"{float(val(L19, n)) * kc:.6g}")
log.append(f"L19: C {c_old:g} -> {val(L19, 'Cp1')} uF ({q_old:.1f} -> {q_old * kc:.1f} Mvar at 400 kV, {a.km1} km)")
# ---- new line L19T GRA_TS - SE with node labels on both ports (ports at x -+ 18, skill P4)
x0, y0 = (int(v) for v in a.at.split(","))
GL = [e for e in els if e.get("defn") == "master:nodelabel" and val(e, "VName") == "V_GRA"]; assert len(GL) == 1, "V_GRA label"
def newlab(x, y, name, meas=None):
    l_ = copy.deepcopy(GL[0] if meas else far[0]); l_.set("x", str(x)); l_.set("y", str(y)); l_.set("id", nid()); prm(l_)["Name"].set("value", name)
    if "MeasV" in prm(l_): prm(l_)["MeasV"].set("value", "1" if meas else "0")
    if "VName" in prm(l_): prm(l_)["VName"].set("value", meas or "VNode")
    sch.append(l_); return l_
L19T.set("x", str(x0)); L19T.set("y", str(y0)); L19T.set("id", nid()); prm(L19T)["Name"].set("value", "L19T"); sch.append(L19T)
newlab(x0 - 18, y0, "B_GRA_TS"); newlab(x0 + 18, y0, "B_SE")
setx(L19T, a.x2); log.append(f"L19T: new GRA_TS -> SE, C {val(L19T, 'Cp1')} uF ({q_old:.1f} Mvar, kept), at ({x0}, {y0})")
# ---- CSH_GRA: charging moved into L19
sh = find("master:varrlc", Name="CSH_GRA"); assert len(sh) == 1, "CSH_GRA"; sh = sh[0]
cs0 = float(val(sh, "C")); prm(sh)["C"].set("value", f"{cs0 - c1:.4f}")
log.append(f"CSH_GRA: C {cs0:g} -> {val(sh, 'C')} uF (-{c1:.3f} uF = -{(400e3) ** 2 * W50 * c1 * 1e-6 / 1e6:.1f} Mvar at 400 kV)")
# ---- R1_Granada off the GRA busbar onto GRA_TS (AC port at (+54, -36))
u = find("v2:RES_Plant", Sbase="394.44"); assert len(u) == 1, "R1_Granada"; u = u[0]
px, py = int(u.get("x")) + 54, int(u.get("y")) - 36
w = [e for e in els if e.tag == "Wire" and int(e.get("x")) == px and int(e.get("y")) + max(int(v.get("y")) for v in e.iter("vertex")) == py]
assert len(w) == 1, f"busbar wire of R1_Granada ({len(w)})"
top = int(w[0].get("y")) + min(int(v.get("y")) for v in w[0].iter("vertex"))
assert top == int(GL[0].get("y")), f"R1 wire top y {top} is not the GRA busbar (y {GL[0].get('y')})"
sch.remove(w[0])
newlab(px, py, "B_GRA_TS", meas="V_GRA_TS")
log.append(f"R1_Granada (Sbase 394.44): busbar wire ({px}, {top}..{py}) removed, label B_GRA_TS measuring V_GRA_TS at its AC port")
# ---- recorder V_GRA_TS
for d in ("master:pgb", "master:datalabel"):
    e = copy.deepcopy([x for x in els if x.get("defn") == d and val(x, "Name") == "V_GRA"][0])
    e.set("x", str(x0 + 270)); e.set("y", str(y0)); e.set("id", nid()); prm(e)["Name"].set("value", "V_GRA_TS"); sch.append(e)
log.append("recorder V_GRA_TS")
print("\n".join(log))
if a.dry: print("dry: not written")
else: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
