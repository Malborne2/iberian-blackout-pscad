"""A tripped RES plant keeps its gates on at zero order, so its own current loop cancels the Rf-Cf filter (RUNLOG sec 48, agent claude-paper).
usage: python iberia_eq/pscad/patch_gateon.py --pscx <case .pscx> [--out <file>] [--dry]
The loop measures the grid current with the filter included (IsrcB = ICB - ILB). A relay trip sets the share STGSH to 0, so IDREF = IQREF = 0; only the
gate block (g = h * EN) keeps the loop from acting. Change: the six EN labels at the gate multipliers read ONE. No component, node or signal is added.
Refused if a plant with Qmode other than 0 can trip (threshold below 1.5 pu or a forced trip): it would go on supporting the voltage after its trip."""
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
num = lambda u, n, dflt: float((par(u, n).get("value") if par(u, n) is not None else dflt).split()[0])
never = lambda u: min(num(u, k, "0") for k in ("Vt1", "Vt2", "Vt3")) >= 1.5 and num(u, "Tforce", "0") >= 1e6                 # cannot trip: EN stays 1, the patch changes nothing on it
bad = [(par(u, "Sbase").get("value"), v) for u, v in zip(pl, q) if float(v.split()[0]) != 0 and not never(u)]
assert pl and not bad, f"plants with Qmode other than 0 that can trip: {bad}"
for u in hit: par(u, "Name").set("value", "ONE")
print(f"{len(hit)} gate labels EN -> ONE, {len(pl)} plants, {sum(float(v.split()[0]) != 0 for v in q)} with Qmode other than 0 (cannot trip)")
if not a.dry: tree.write(a.out or a.pscx, encoding="utf-8", xml_declaration=False); print("written", a.out or a.pscx)
