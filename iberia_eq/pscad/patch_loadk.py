r"""Active load of the Spanish exp-load branches x k (paper 2026-12-30, v111): gain of R = G * VF^(2 - alpha) divided by k, and the start value X0 of its varrlc0 too.
Load Q, Portugal, Morocco and the HVDC branches are unchanged. The same factor in the load flow: lf_fresh.py --load-k. Values only, 0 nodes.
usage: python iberia_eq/pscad/patch_loadk.py --pscx <case .pscx> --k 0.9873 [--dry]"""
import argparse, sys, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--k", type=float, required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
ES = ["ARA", "BAD", "CAC", "CAT", "CYL", "GRA", "MAD", "N", "NW", "SCE", "SE", "VAL", "WAN"]   # load gains; CAR = 2.33 x WAN and CATs = 4 x CAT follow their gain
BR = [b for b in ES if b != "CAT"] + ["CATm", "CATs", "CAR"]                                              # branches with a start value X0
tree = ET.parse(a.pscx); us = [d for d in tree.getroot().iter("Definition") if d.get("name") == "Main"][0].find("schematic").findall("User")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}; val = lambda u, n: pv(u)[n].get("value") if n in pv(u) else None
xy = lambda u: (int(u.get("x")), int(u.get("y"))); LAB = {}
for u in us:
    if u.get("defn") == "master:datalabel": LAB.setdefault(xy(u), []).append(val(u, "Name"))
done = []
for u in us:
    if u.get("defn") != "master:gain": continue
    s = [x for d in (36, 2) for x in LAB.get((xy(u)[0] - d, xy(u)[1]), []) if x.startswith("XRLoad_")]
    if not s or s[0][len("XRLoad_"):] not in ES: continue
    b = s[0][len("XRLoad_"):]; q = pv(u)["G"]; g = float(q.get("value")); q.set("value", f"{g / a.k:.9g}"); done.append(b); print(f"  {b:10s} G {g:.6g} -> {g / a.k:.6g}")
if sorted(done) != ES: sys.exit(f"STOP: gains found for {sorted(done)}; nothing written")
x0 = []
for u in us:
    r = val(u, "R") if u.get("defn") == "v2:varrlc0" else None
    if r and val(u, "RLC") == "0" and r.startswith("RLoad_") and r[len("RLoad_"):] in BR: q = pv(u)["X0"]; q.set("value", f"{float(q.get('value').split()[0]) / a.k:.9g}"); x0.append(r[len("RLoad_"):])
if sorted(x0) != sorted(BR): sys.exit(f"STOP: start values found for {sorted(x0)}; nothing written")
print(f"Spanish load P x {a.k:g}: {len(done)} gains, {len(x0)} start values")
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(tree.getroot(), encoding="unicode")); print("written", a.pscx)
