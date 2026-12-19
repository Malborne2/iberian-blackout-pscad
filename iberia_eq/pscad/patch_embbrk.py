r"""Breaker of the Catalan embedded unit E3-CAT (535 MW at B_CAT), opened by its over-frequency trip (RUNLOG S34 sec 197).

usage: python iberia_eq/pscad/patch_embbrk.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--dry]     (after patch_embof.py)
Why: patch_embof removes only the turbine power; the generator stays on the bus, slips against the island (52.5 vs 48.2 Hz in v48csAk3ec)
and beats at the slip frequency in every 400 kV voltage (4.4 Hz; 11.8 Hz in v38gk3ec). A real interface protection opens the breaker
([FR] Table 3-4: ~150 ms including the breaker; Tof already carries it).
Edit: SyncUnit gets an output port OFB = OFL (the over-frequency latch) at (0, -3) grid units; a master:breaker3 (copy of BRKM1) goes in the
vertical wire between E3-CAT's terminal (645, 85) and its bus (645, 78), NAME BRKE3; the label BRKE3 sits on that unit's OFB port.
1 = open, 0 = closed. Cost: 3 nodes (one 3-phase bus). New storage: needs a cold chain.
"""
import argparse, copy, sys
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); D = {d.get("name"): d for d in root.iter("Definition")}
su, mn = D["SyncUnit"], D["Main"].find("schematic"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G); nid = [1_720_000_000]
def new(t, sch, x, y, **kv):
    e = copy.deepcopy(t); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
us = [u for u in mn.findall("User") if u.get("x") is not None]
if any(u.get("defn") == "master:breaker3" and pv(u)["NAME"].get("value") == "BRKE3" for u in us): sys.exit("already patched (BRKE3 exists)")
# 1. output port OFB on the module
sch = su.find("schematic"); sus = [u for u in sch.findall("User") if u.get("x") is not None]
if not any(u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "OFL" for u in sus): sys.exit("no OFL latch: run patch_embof.py first")
exT = [u for d in D.values() if d.find("schematic") is not None for u in d.find("schematic").findall("User") if u.get("defn") == "master:export"][0]
lT = [u for u in sus if u.get("defn") == "master:datalabel"][0]
if [u for u in sus if 148 <= xy(u)[0] <= 158 and 60 <= xy(u)[1] <= 64]: sys.exit("module canvas (148-158, 60-64) not free")
new(lT, sch, 152, 62, Name="OFL"); new(exT, sch, 150, 62, Name="OFB")   # export input port N at x + 2
rp = [p for p in D["RES_Plant"].find("graphics").iter("Port") if any(q.get("name") == "name" and q.get("value") == "Trip" for q in p.iter("param"))][0]
p = copy.deepcopy(rp); p.set("id", "1720100001"); p.set("x", "0"); p.set("y", str(-3 * G)); pv(p)["name"].set("value", "OFB"); su.find("graphics").append(p)
for svg in su.iter("svg"): svg.append(ET.fromstring(f'<port model="Transfer" name="OFB" x="0" y="{-3 * G}" dim="1" mode="Output" type="Real">true</port>'))
# 2. no instance's new port may sit on a part or wire
pts = {}
for u in us: pts.setdefault(xy(u), []).append(u.get("defn"))
wires = [(int(w.get("x")) // G, int(w.get("y")) // G, [(int(v.get("x")) // G, int(v.get("y")) // G) for v in w.iter("vertex")]) for w in mn.findall("Wire")]
def onwire(x, y):
    for wx, wy, vs in wires:
        P = [(wx + i, wy + j) for i, j in vs]
        for (x1, y1), (x2, y2) in zip(P, P[1:]):
            if min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2) and (x1 == x2 or y1 == y2): return True
    return False
units = [u for u in us if u.get("defn").endswith(":SyncUnit")]
for u in units:
    x, y = xy(u)
    if (x, y - 3) in pts or onwire(x, y - 3): sys.exit(f"port OFB of the unit at {x, y} would touch {pts.get((x, y - 3), 'a wire')}")
# 3. breaker in E3-CAT's terminal wire
e3 = [u for u in units if pv(u)["P0"].get("value") == "535.0" and xy(u) == (642, 85)]
w = [w_ for w_ in mn.findall("Wire") if (int(w_.get("x")) // G, int(w_.get("y")) // G) == (645, 78)]
if len(e3) != 1 or len(w) != 1 or [(int(v.get("x")) // G, int(v.get("y")) // G) for v in w[0].iter("vertex")] != [(0, 0), (0, 7)]:
    sys.exit("E3-CAT at (642, 85) with a straight terminal wire (645, 78)-(645, 85) not found")
near = [(q, d) for q, d in pts.items() if 643 <= q[0] <= 647 and 79 <= q[1] <= 84]
if near: sys.exit(f"breaker site not free: {near}")
brT = [u for u in us if u.get("defn") == "master:breaker3" and pv(u)["NAME"].get("value") == "BRKM1"][0]
b = new(brT, mn, 645, 81, NAME="BRKE3"); b.set("orient", "1")
w2 = copy.deepcopy(w[0]); nid[0] += 1; w2.set("id", str(nid[0])); w2.set("y", str(83 * G)); mn.append(w2)
def vert(w_, n): vs = list(w_.iter("vertex")); vs[1].set("y", str(n * G)); w_.set("h", str(n * G + 10)) if w_.get("h") else None
vert(w[0], 1); vert(w2, 2)                                         # bus (645, 78)-(645, 79) ; (645, 83)-(645, 85) terminal
lM = [u for u in us if u.get("defn") == "master:datalabel"][0]; new(lM, mn, 642, 82, Name="BRKE3")
print(f"E3-CAT breaker BRKE3 at (645, 81), opened by its OF latch; OFB port on {len(units)} SyncUnit instances")
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
