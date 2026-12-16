r"""Split the French hub into Baixas (B_FR: CAT-FR L11, HVDC) and Argia (B_FR_A: FR-N L17), each to CE-West through its own line,
plus a Baixas-Argia link (RUNLOG S34c sec 116, claude-main). +2 buses = +6 nodes (v38 map 189 -> 195 / 200).

usage: python iberia_eq/pscad/patch_frsplit.py --pscx C:\PSCAD_work\<case>\v2.pscx [--xs 4] [--frl 50] [--at 3240,9450]
  --xs   each French node -> CE-West reactance as a multiple of the current L_CEW (X_IW 16 ohm): 4 -> 64 ohm (o12 / o13 / o14 fit;
         the order of the French 400 kV network behind Baixas / Argia, ~300-400 km double circuit)
  --frl  Baixas-Argia reactance [ohm]
Why: the full-network check (tie_equiv_fit.py, sec 115) puts the Spain-border coupling stronger than the PTDF model, so the slip
needs the missing impedance on the French side; one FR hub 16 ohm from CE puts the slip centre into Catalonia (dip 360 vs 420 kV).
The case must not be loaded in PSCAD. Lines connect through node labels on their ports (x -/+ 18), as patch_catsplit.py.
"""
import argparse, copy, math, random
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--xs", type=float, default=4.0)
ap.add_argument("--frl", type=float, default=50.0); ap.add_argument("--at", default="3240,9450"); a = ap.parse_args()
W50 = 2 * math.pi * 50
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
els = list(sch)
def prm(u): return {p.get("name"): p for p in u.iter("param")}
def nid(): return str(random.randint(10 ** 9, 2 * 10 ** 9 - 1))
def pi(name): r = [e for e in els if e.get("defn") == "master:pi_section" and prm(e)["Name"].get("value") == name]; assert len(r) == 1, name; return r[0]
def labs(e): return [l for l in els if l.get("defn") == "master:nodelabel" and int(l.get("y")) == int(e.get("y"))
                     and int(l.get("x")) in (int(e.get("x")) - 18, int(e.get("x")) + 18)]
def setx(e, x):
    p = prm(e); k = x / (float(p["Lp1"].get("value")) * W50)
    for n in ("Rp1", "Lp1", "Rz1", "Lz1"): p[n].set("value", f"{float(p[n].get('value')) * k:.6g}")
# Topology (v38): tie bus B_FR (L17 FR-N wired, L11 CAT-FR by label) -- breaker3 BRKFR -- FR_S -- L_CEW -- CEW.
# Split: L11's French end -> new B_FR_B -- cloned breaker3 (same trip signal) -- FR_B_S -- L_CEWB -- CEW; L_CEW scaled; Baixas-Argia
# link L_FRBA FR_S - FR_B_S (inside France, beyond both breakers). +2 buses (B_FR_B, FR_B_S) = +6 nodes.
L11, LCEW = pi("L11"), pi("L_CEW")
b11 = [l for l in labs(L11) if prm(l)["Name"].get("value") == "B_FR"]; assert len(b11) == 1, "L11 French end label"
prm(b11[0])["Name"].set("value", "B_FR_B")
ends = {prm(l)["Name"].get("value") for l in labs(LCEW)}; assert ends == {"FR_S", "CEW"}, ends
brk = [e for e in els if e.get("defn") == "master:breaker3" and any(prm(l)["Name"].get("value") == "FR_S" for l in els
       if l.get("defn") == "master:nodelabel" and (int(l.get("x")), int(l.get("y"))) == (int(e.get("x")) - 36, int(e.get("y"))))]
assert len(brk) == 1, "tie breaker next to FR_S"
x16 = float(prm(LCEW)["Lp1"].get("value")) * W50; setx(LCEW, x16 * a.xs)
lab0 = labs(LCEW)[0]; x0, y0 = (int(v) for v in a.at.split(","))
def label(x, y, n):
    l_ = copy.deepcopy(lab0); l_.set("x", str(x)); l_.set("y", str(y)); l_.set("id", nid()); prm(l_)["Name"].set("value", n)
    for k in ("MeasV", "VName"):
        if k in prm(l_): prm(l_)[k].set("value", "NO" if k == "MeasV" else "")
    sch.append(l_)
def place(name, x, y, n1, n2, X):
    e = copy.deepcopy(LCEW); e.set("x", str(x)); e.set("y", str(y)); e.set("id", nid()); prm(e)["Name"].set("value", name); setx(e, X); sch.append(e)
    label(x - 18, y, n1); label(x + 18, y, n2)
b2 = copy.deepcopy(brk[0]); b2.set("x", str(x0)); b2.set("y", str(y0)); b2.set("id", nid()); sch.append(b2)
for k_, v_ in (("BP", "PFRB"), ("BQ", "QFRB")):                  # own P / Q outputs (PFR / QFR would be driven twice: source contention)
    if k_ in prm(b2): prm(b2)[k_].set("value", v_)               # the AC exchange is PFR + PFRB
label(x0 - 36, y0, "FR_B_S"); label(x0 + 36, y0, "B_FR_B")
place("L_CEWB", x0 + 180, y0, "FR_B_S", "CEW", x16 * a.xs); place("L_FRBA", x0 + 360, y0, "FR_S", "FR_B_S", a.frl)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
print(f"L11 French end B_FR -> B_FR_B; breaker3 cloned B_FR_B - FR_B_S; L_CEW X {x16:.1f} -> {x16 * a.xs:.1f} ohm; new L_CEWB "
      f"FR_B_S-CEW {x16 * a.xs:.1f} ohm, L_FRBA FR_S-FR_B_S {a.frl:.1f} ohm at x {x0}..{x0 + 378}, y {y0}")
