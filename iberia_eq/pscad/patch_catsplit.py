r"""Catalonia split in the PSCAD v2 case (S31 sec 104): new 400 kV node CAT_S (Asco / Vandellos) with nuclear G2 / G3 and
the ARA / VAL corridors; CAT keeps Barcelona, Vic, the France tie, HVDC, load, E3 and RES.

usage: python iberia_eq\pscad\patch_catsplit.py --src C:\PSCAD_work\v6j12 --dst C:\PSCAD_work\v6j12cs
Why (RUNLOG sec 103): with Asco / Vandellos on the border node, the nuclear units sit at the electrical centre of the
Iberia-CE slips (CAT 400 kV -> 50 kV at r 81), follow CE and split off after separation (+4 Hz at r 82, every run).
Reactances: reduce_fullnet.py --open --cat-split 1.5 (corridor_x_fit_open_cs.csv); initial angles / voltages:
catsplit_lf.py (catsplit_lf.json, pandapower state build_v2 started from). Changes (Main canvas, file edit, skill P12):
  L0  ARA -> CAT        far-end label B_CAT -> B_CAT_S, X -> ARA-CAT-S (R, zero-sequence scaled alike)
  L12 CAT -> VAL        becomes CAT -> CAT_S: far-end label B_VAL -> B_CAT_S, X -> CAT-CAT-S, no charging
  new L_CSV CAT_S - VAL  X CAT-S-VAL, R / C of the old L12 scaled to the new X / kept
  new L_ARAC ARA - CAT   X ARA-CAT, R / X of L0, no charging
  G2 / G3 (P0 1045 / 1692) busbar wires removed, label B_CAT_S on their ports (the G2 label measures V_CAT_S + recorder)
  Ph0 / V0 of every SyncUnit / PumpUnit: the load-flow angle / voltage of its bus (matched by the old Ph0 = base angle)
"""
import argparse, copy, csv, json, math, os, random, shutil
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--src", default=r"C:\PSCAD_work\v6j12"); ap.add_argument("--dst", required=True)
ap.add_argument("--at", default="2700,9450", help="free canvas spot (raw units) for the two new lines and the recorder")
ap.add_argument("--qcomp", type=float, default=0.0, help="sec 105: extra capacitive Mvar in the CAT shunt CSH_CAT (restores CAT V lost to the CAT-CAT_S link Q)")
ap.add_argument("--v0s", type=float, help="sec 105: V0 (AVR reference) of G2 / G3 at CAT_S; 1.0147 = load flow with the units at 1.02 pu (CAT 1.002)")
ap.add_argument("--v0c", type=float, help="sec 105: V0 of the units on CAT (E3 CAT) for that load flow (1.0019)")
ap.add_argument("--fit", default=os.path.join(IEQ, "corridor_x_fit_open_cs.csv"), help="sec 116: corridor reactances (zone_a, zone_b, x_fit_ohm)")
ap.add_argument("--lf", default="catsplit_lf.json", help="sec 116: split load flow (catsplit_lf.py --out) in iberia_eq/pscad")
a = ap.parse_args()
X = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(a.fit, encoding="utf-8"))}
LF = json.load(open(os.path.join(HERE, a.lf), encoding="utf-8"))
import pandapower as pp
net0 = pp.from_pickle(os.path.join(IEQ, "cal_s29", "base_vk3_net.p")); pp.runpp(net0)
BASE = {n: (net0.res_bus.vm_pu[i], math.radians(net0.res_bus.va_degree[i])) for i, n in zip(net0.bus.index, net0.bus.name)}
W50 = 2 * math.pi * 50
if os.path.exists(a.dst): raise SystemExit(f"{a.dst} exists")
shutil.copytree(a.src, a.dst, ignore=shutil.ignore_patterns("*.gf81_x86", "*.snp", "run_v2.lock"))
PX = os.path.join(a.dst, "v2.pscx"); tree = ET.parse(PX); root = tree.getroot()
main = [d for d in root.find("definitions") if d.get("name") == "Main"][0]; sch = main.find("schematic")
def prm(u): return {p.get("name"): p for p in u.iter("param")}
def nid(): return str(random.randint(10 ** 9, 2 * 10 ** 9 - 1))
els = list(sch)
def find(defn, **kv): return [e for e in els if e.get("defn") == defn and all(prm(e)[k].get("value") == v for k, v in kv.items())]
def label_at(x, y): return [e for e in els if e.get("defn") == "master:nodelabel" and (int(e.get("x")), int(e.get("y"))) == (x, y)]
log = []
def setx(e, x_new, nochg=False):
    p = prm(e); k = x_new / (float(p["Lp1"].get("value")) * W50)
    for n in ("Rp1", "Lp1", "Rz1", "Lz1"): p[n].set("value", f"{float(p[n].get('value')) * k:.6g}")
    if nochg: p["Cp1"].set("value", "1e-06"); p["Cz1"].set("value", "1e-06")
    log.append(f"{p['Name'].get('value')}: X x {k:.3f} -> {x_new:.1f} ohm{' (no charging)' if nochg else ''}")
# L0 ARA -> CAT_S
L0 = find("master:pi_section", Name="L0")[0]; lb = label_at(int(L0.get("x")) + 18, int(L0.get("y")))
assert len(lb) == 1 and prm(lb[0])["Name"].get("value") == "B_CAT", "L0 far end"; prm(lb[0])["Name"].set("value", "B_CAT_S")
setx(L0, X[("ARA", "CAT-S")]); log.append("L0 far end B_CAT -> B_CAT_S")
# L12 CAT -> VAL becomes CAT -> CAT_S; keep a copy of its data for the new CAT_S - VAL line
L12 = find("master:pi_section", Name="L12")[0]; lb = label_at(int(L12.get("x")) + 18, int(L12.get("y")))
assert len(lb) == 1 and prm(lb[0])["Name"].get("value") == "B_VAL", "L12 far end"
csv_ = copy.deepcopy(L12); arac = copy.deepcopy(L0)
prm(lb[0])["Name"].set("value", "B_CAT_S"); prm(L12)["Name"].set("value", "L_CCS"); setx(L12, X[("CAT", "CAT-S")], nochg=True)
log.append("L12 (CAT -> VAL) -> L_CCS CAT -> CAT_S")
# new lines with node labels on both ports (ports at x -+ 18, skill P4: a label on a port connects)
x0, y0 = (int(v) for v in a.at.split(","))
lab0 = label_at(int(L0.get("x")) + 18, int(L0.get("y")))[0]
def place(e, x, y, name, n1, n2):
    e.set("x", str(x)); e.set("y", str(y)); e.set("id", nid()); prm(e)["Name"].set("value", name); sch.append(e)
    for px, n in ((x - 18, n1), (x + 18, n2)):
        l_ = copy.deepcopy(lab0); l_.set("x", str(px)); l_.set("y", str(y)); l_.set("id", nid()); prm(l_)["Name"].set("value", n)
        for k in ("MeasV", "VName"):
            if k in prm(l_): prm(l_)[k].set("value", "NO" if k == "MeasV" else "")
        sch.append(l_)
place(csv_, x0, y0, "L_CSV", "B_CAT_S", "B_VAL"); setx(csv_, X[("CAT-S", "VAL")])
place(arac, x0 + 180, y0, "L_ARAC", "B_ARA", "B_CAT"); setx(arac, X[("ARA", "CAT")], nochg=True)
# G2 / G3 off the CAT busbar onto CAT_S
vlab = [e for e in els if e.get("defn") == "master:nodelabel" and prm(e)["Name"].get("value") == "B_CAT" and prm(e).get("VName") is not None
        and prm(e)["VName"].get("value") == "V_CAT"][0]
for k, p0 in enumerate(("1045.0", "1692.0")):
    u = find("v2:SyncUnit", P0=p0)[0]; px, py = int(u.get("x")) + 54, int(u.get("y"))
    w = [e for e in els if e.tag == "Wire" and int(e.get("x")) == px and int(e.get("y")) + max(int(v.get("y")) for v in e.iter("vertex")) == py]
    assert len(w) == 1, f"busbar wire of P0 {p0}"; sch.remove(w[0]); els.remove(w[0])
    l_ = copy.deepcopy(vlab if k == 0 else lab0); l_.set("x", str(px)); l_.set("y", str(py)); l_.set("id", nid())
    prm(l_)["Name"].set("value", "B_CAT_S")
    if k == 0: prm(l_)["VName"].set("value", "V_CAT_S")
    sch.append(l_); log.append(f"SyncUnit P0 {p0}: busbar wire removed, label B_CAT_S at ({px}, {py}){' measuring V_CAT_S' if k == 0 else ''}")
# recorder V_CAT_S: copy of the V_CAT pgb + datalabel pair
for d in ("master:pgb", "master:datalabel"):
    e = copy.deepcopy([x for x in els if x.get("defn") == d and prm(x)["Name"].get("value") == "V_CAT"][0])
    e.set("x", str(x0 + 360)); e.set("y", str(y0)); e.set("id", nid()); prm(e)["Name"].set("value", "V_CAT_S"); sch.append(e)
log.append("recorder V_CAT_S")
if a.qcomp:                                                     # sec 105: CSH_CAT C scaled by (Q + qcomp) / Q at 400 kV
    sh = find("master:varrlc", Name="CSH_CAT")[0]; c0 = float(prm(sh)["C"].get("value")); q0 = 400e3 ** 2 * W50 * c0 * 1e-6 / 1e6
    prm(sh)["C"].set("value", f"{c0 * (q0 + a.qcomp) / q0:.4f}"); log.append(f"CSH_CAT C {c0:g} -> {prm(sh)['C'].get('value')} uF ({q0:.0f} -> {q0 + a.qcomp:.0f} Mvar)")
# initial conditions
for u in root.iter("User"):
    if u.get("defn") not in ("v2:SyncUnit", "v2:PumpUnit"): continue
    p = prm(u); ph = float(p["Ph0"].get("value"))
    if u.get("defn") == "v2:SyncUnit" and p["P0"].get("value") in ("1045.0", "1692.0"): bus = "CAT-S"
    else:
        c = [n for n, (v, an) in BASE.items() if abs(an - ph) < 2e-6 and " term" not in n] or             [n for n, (v, an) in BASE.items() if abs(an - ph) < 2e-6]          # Morocco sits on its terminal bus
        if len(c) != 1: log.append(f"{u.get('defn')} P0 {p['P0'].get('value')} Ph0 {ph}: no unique bus ({c}), kept"); continue
        bus = c[0]
    vn, an = LF[bus]["vm"], math.radians(LF[bus]["va"])
    if bus == "CAT-S" and a.v0s: vn = a.v0s
    if bus == "CAT" and a.v0c: vn = a.v0c
    p["V0"].set("value", f"{vn:.5f}"); p["Ph0"].set("value", f"{an:.6f}")
    log.append(f"{u.get('defn')[3:]} P0 {p['P0'].get('value')}: {bus} V0 {vn:.5f} Ph0 {ph:.6f} -> {an:.6f}")
open(PX, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
print("\n".join(log)); print("written", PX)
