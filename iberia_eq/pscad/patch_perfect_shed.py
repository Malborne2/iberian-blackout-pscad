r"""Part II C2: load shedding exactly as planned ([FR] section 4.4.2.2, p.301: the theoretical share at each step). Values only: the gain of each
load-shedding stage is changed from the actual share (Tables 3-10, 3-13) to the planned one; no node, branch or storage changes, so the r 76
snapshots stay valid, and nothing acts before f < 49.0 Hz. Pumps, Portuguese industry (49.2 Hz) and generation lost on frequency are unchanged.
Spain: Table 3-8 (p.197) 6 / 9 / 8 / 8 / 7 / 7 %; Portugal: Table 3-13 (p.202) 6.7 / 6.6 / 6.9 / 6.6 / 6.4 / 9.7 % (49.0 ... 48.0 Hz).
usage: python iberia_eq/pscad/patch_perfect_shed.py --pscx <case>\v2.pscx --on 1 [--dry]   (--on 0: no change)
"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--on", type=float, default=1.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
if a.on < 0.5: print("patch_perfect_shed: --on 0, no change"); sys.exit(0)
PLAN = {"ES": (0.06, 0.09, 0.08, 0.08, 0.07, 0.07), "PT": (0.067, 0.066, 0.069, 0.066, 0.064, 0.097)}
REAL = {"ES": (0.040, 0.056, 0.053, 0.051, 0.044, 0.043), "PT": tuple(x / 5865.0 for x in (315, 293, 315, 323, 282, 427))}   # build_v2.py, to confirm the match
tree = ET.parse(a.pscx); m = [x for x in tree.getroot().iter("Definition") if x.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")), int(u.get("y")))
gains = {xy(u): u for u in m.findall("User") if u.get("defn") == "master:gain"}; n = 0
for c in PLAN:
    for j, new in enumerate(PLAN[c]):
        hit = [gains[(x - 36, y)] for u in m.findall("User") if u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == f"M_{c}xw{j}"
               for x, y in [xy(u)] if (x - 36, y) in gains]                   # the gain sits 36 units left of its output label
        if len(hit) != 1 or abs(float(pv(hit[0])["G"].get("value")) + REAL[c][j]) > 1e-5: sys.exit(f"patch_perfect_shed: {c} step {j}: {len(hit)} gains found, or not the actual share")
        pv(hit[0])["G"].set("value", f"{-new:g}"); n += 1; print(f"  {c} step {j} ({49.0 - 0.2 * j:.1f} Hz): {REAL[c][j] * 100:.1f} % -> {new * 100:.1f} %")
print(f"load shedding as planned: {n} stages, Spain {sum(PLAN['ES']) * 100:.1f} %, Portugal {sum(PLAN['PT']) * 100:.1f} % (actual {sum(REAL['ES']) * 100:.1f} / {sum(REAL['PT']) * 100:.1f} %)")
if not a.dry: tree.write(a.pscx, encoding="utf-8", xml_declaration=True); print("written", a.pscx)
