"""A tripped RES plant keeps its gates on at zero order, so its own current loop cancels the Rf-Cf filter (RUNLOG sec 48, agent claude-paper).
usage: python iberia_eq/pscad/patch_gateon.py --pscx <case .pscx> [--out <file>] [--dry]
The loop measures the grid current with the filter included (IsrcB = ICB - ILB). A relay trip sets the share STGSH to 0, so IDREF = IQREF = 0; only the
gate block (g = h * EN) keeps the loop from acting. Change: the six EN labels at the gate multipliers read ONE. No component, node or signal is added.
Refused with grid-forming or voltage-control plants unless patch_ctltrip.py was applied: their orders would not go to zero after a trip."""
import argparse, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--out"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); par = lambda u, n: next((q for q in u.iter("param") if q.get("name") == n), None)
d = next(x for x in root.iter("Definition") if x.get("name") == "RES_Plant"); lab = [u for u in d.iter("User") if u.get("defn") == "master:datalabel"]
at = {}; [at.setdefault((int(u.get("x")), int(u.get("y"))), []).append(par(u, "Name").get("value")) for u in lab]
hit = [u for u in lab if par(u, "Name").get("value") == "EN" and any(n.startswith("g") for n in at.get((int(u.get("x")) + 36, int(u.get("y")) - 36), []))
       and any(n.startswith("h") for n in at.get((int(u.get("x")) - 36, int(u.get("y")) - 36), []))]
assert len(hit) == 6, f"{len(hit)} gate multipliers found, 6 expected (already patched?)"
assert any(par(u, "Name").get("value") == "ONE" for u in lab), "no ONE label in RES_Plant"
pl = [u for u in root.iter("User") if (u.get("defn") or "").endswith(":RES_Plant")]; q = [(par(u, "Qmode").get("value") if par(u, "Qmode") is not None else "0") for u in pl]
scaled = "GFID*STGSH" in open(a.pscx, encoding="utf-8").read()                                    # patch_ctltrip.py: every order follows the connected share
gf = [(par(u, "GFon").get("value") if par(u, "GFon") is not None else "0") for u in pl]; bad = [par(u, "Sbase").get("value") for u, v, g in zip(pl, q, gf) if float(v.split()[0]) or float(g.split()[0])]
assert pl and (scaled or not bad), f"grid-forming or voltage-control plants {bad}: run patch_ctltrip.py first"
for u in hit: par(u, "Name").set("value", "ONE")
print(f"{len(hit)} gate labels EN -> ONE, {len(pl)} plants, {len(bad)} grid-forming or voltage-control (orders scaled)")
if not a.dry: tree.write(a.out or a.pscx, encoding="utf-8", xml_declaration=False); print("written", a.out or a.pscx)
