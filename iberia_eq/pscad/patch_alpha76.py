"""Load P voltage exponent changed at the start of a stage C screening run (RUNLOG sec 63, agent claude-paper). Screening only: a final run sets it from r 0 (patch_alpha.py).
R = G * VF^(2 - alpha): the new gain is G * V76^(alpha_new - alpha_old), with V76 the bus voltage at the end of the snapshot run, so the load does not jump at the start. Values only, 0 nodes.
usage: python iberia_eq/pscad/patch_alpha76.py --pscx <case .pscx> --alpha 1.2 --old 0.8 --run <folder of the run that wrote the snapshot> [--dry]"""
import argparse, glob, re, sys, xml.etree.ElementTree as ET, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--alpha", type=float, required=True); ap.add_argument("--old", type=float, default=.8); ap.add_argument("--run", required=True); ap.add_argument("--zone", default="", help="other exponents for single loads, e.g. CAT:1.0,ARA:1.0"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args(); G = 18
ZN = {z.split(":")[0]: float(z.split(":")[1]) for z in re.split("[,+]", a.zone) if z}; used = set()
t = open(a.run + "/v2.infx", encoding="latin1").read(); V = {}
for m in re.finditer(r'name="Main\(0\):V_(\w+)" index="(\d+)"[^>]*dim="3"', t):
    y = []
    for i in range(int(m[2]) - 1, int(m[2]) + 2):
        with open(glob.glob(f"{a.run}/v2_{i // 10 + 1:02d}.out")[0], "rb") as f: f.seek(0, 2); f.seek(-min(f.tell(), 260000), 2); L = [q.split() for q in f.read().decode().splitlines()[1:-1]]
        w = max(map(len, L)); y.append([float(q[i % 10 + 1]) for q in L if len(q) == w][-400:])
    V[m[1]] = float(np.sqrt((np.array(y) ** 2).sum(0)).mean() / 400)
tree = ET.parse(a.pscx); us = [d for d in tree.getroot().iter("Definition") if d.get("name") == "Main"][0].find("schematic").findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G); LAB = {}; n = 0
for u in us:
    if u.get("defn") == "master:datalabel": LAB.setdefault(xy(u), []).append(pv(u)["Name"].get("value"))
for u in us:
    if u.get("defn") != "master:x_power_y" or pv(u)["y"].get("value") != f"{2 - a.old:.4f}": continue
    o = [s for s in LAB.get((xy(u)[0] + 2, xy(u)[1]), []) if s and s.startswith("XR")]
    if len(o) != 1: continue
    b = o[0][len("XRLoad_"):]; g = [z for z in us if z.get("defn") == "master:gain" and o[0] in LAB.get((xy(z)[0] - 2, xy(z)[1]), [])]
    if b not in V or len(g) != 1: sys.exit(f"STOP: {o[0]}: voltage {b in V}, gains {len(g)}; nothing written")
    al = ZN.get(b, a.alpha); used.add(b); q = pv(g[0])["G"]; g0 = float(q.get("value")); pv(u)["y"].set("value", f"{2 - al:.4f}"); q.set("value", f"{g0 * V[b] ** (al - a.old):.9g}"); n += 1; print(f"  {b:8s} V76 {V[b]:.4f} pu, gain {g0:g} -> {q.get('value')}")
if not n: sys.exit("STOP: no load branches found")
if set(ZN) - used: sys.exit(f"STOP: --zone names not found: {sorted(set(ZN) - used)}; loads: {sorted(used)}")
print(f"load P exponent {a.old:g} -> {a.alpha:g} on {n} loads, power at the snapshot unchanged")
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(tree.getroot(), encoding="unicode")); print("written", a.pscx)
