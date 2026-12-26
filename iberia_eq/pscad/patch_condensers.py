r"""Part II P4: eight 250 MVA synchronous condensers (S36 sec 77; paper spec docs/PART2_SPECS_UNTESTED.md; [FR] sec. 4.4.3.2.1 p. 310).
Adds eight SyncUnit instances, copies of G1 (P0 660, reactances include the step-up transformer), each on an existing 400 kV zone bus through a
node label on its T port (x + 54); the SyncUnit module holds no transformer, line or meter, so each costs 0 nodes and 1 page.
Buses SCE, BAD, SE, VAL ([FR]: nearest zones to the planned projects), GRA, CAC, MAD, CAT (assumption). Per unit: Sbase 250, H 6 s (assumption),
Q0 0, V0 / Ph0 = the bus state of the load flow the source case was started from (catsplit_lf_ls25.json, the state of 17 of its 19 units),
Pmec 0, Kgov 0, PSSK 0, Kiq 0, Kdrp 0, KA 80, ExTA 0.02, ExTB = ExTC = 1 (assumption), UEL -0.45 pu gain 2 (as the G units), no trip.
P0: 0.1 ... 0.8 MW, one per unit, so every P0-keyed option (build_rt sup, make_stagec sync= / kiq=) can name a condenser and none of them hits the CE
equivalent CEE (P0 0); 0.1 MW is the source-mode set point only (Pmec 0), 0.04 % of the rating.
usage: python iberia_eq\pscad\patch_condensers.py --pscx <src case>\v2.pscx [--sbase 250] [--h 6] [--extb 1] [--dry]
"""
import argparse, copy, json, math, os, random, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
BUSES = ("SCE", "BAD", "SE", "VAL", "GRA", "CAC", "MAD", "CAT")
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--sbase", type=float, default=250.0); ap.add_argument("--h", type=float, default=6.0)
ap.add_argument("--extb", type=float, default=1.0); ap.add_argument("--layout", default="", help="S36 sec 92: BUS:MVA,... (corrected list: SCE:250,BAD:250,SE:500,VAL:250,CAC:250,NW:500); default the eight 250 MVA units of sec 77"); ap.add_argument("--lf", default="catsplit_lf_ls25.json"); ap.add_argument("--state", default="", help="json bus -> {vm, ph}: start state from condenser_state.py (S36 sec 83: the control's bus state just before the release); wins over --v0 and the load flow"); ap.add_argument("--v0", default="", help="json bus -> V0 pu (the control's pre-event bus voltage, spec; S36 sec 79: condenser_v0_v76a.json); default the load-flow vm"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
LF = json.load(open(os.path.join(HERE, a.lf), encoding="utf-8")); V0J = json.load(open(os.path.join(HERE, a.v0), encoding="utf-8")) if a.v0 else {}; STJ = json.load(open(os.path.join(HERE, a.state), encoding="utf-8")) if a.state else {}
tree = ET.parse(a.pscx); root = tree.getroot(); m = [x for x in root.iter("Definition") if x.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
su = [u for u in m.findall("User") if u.get("defn") == "v2:SyncUnit"]
if any(abs(float(pv(u)["P0"].get("value")) - 0.1 * (k + 1)) < 1e-9 for u in su for k in range(8)): sys.exit("patch_condensers: condensers already in the case")
g1 = [u for u in su if pv(u)["P0"].get("value") == "660.0"]
if len(g1) != 1: sys.exit("patch_condensers: no unique G1 (P0 660.0)")
ref = [u for u in su if pv(u)["P0"].get("value") == "1045.0"][0]     # check: the units on B_CAT_S start at the lf state of CAT-S
assert abs(float(pv(ref)["Ph0"].get("value")) - math.radians(LF["CAT-S"]["va"])) < 2e-6, "load flow file does not match the case"
lab = next(u for u in m.findall("User") if u.get("defn") == "master:nodelabel")
ids = {int(e.get("id")) for e in root.iter() if e.get("id") and e.get("id").lstrip("-").isdigit()}
def newid():
    while True:
        i = random.randint(10**8, 2 * 10**9)
        if i not in ids: ids.add(i); return str(i)
occ = [(int(e.get("x")), int(e.get("y"))) for e in m if e.get("x")]
X0, Y0, DX = 3600, 10800, 360
LAY = [(x.split(":")[0], float(x.split(":")[1])) for x in a.layout.split(",")] if a.layout else [(b, a.sbase) for b in BUSES]
for k, (b, sb_) in enumerate(LAY):
    x, y = X0 + k * DX, Y0
    if any(abs(ox - x) < 180 and abs(oy - y) < 180 for ox, oy in occ): sys.exit(f"patch_condensers: place ({x}, {y}) not free")
    u = copy.deepcopy(g1[0]); u.set("id", newid()); u.set("x", str(x)); u.set("y", str(y)); p = pv(u)
    ib = sb_ / (math.sqrt(3) * 400.0)
    vals = dict(Sbase=f"{sb_:.1f}", Ibase=f"{ib:.4f}", H=f"{a.h:g}", P0=f"{0.1 * (k + 1):.1f}", Q0="0.0", V0=f"{STJ[b]['vm'] if b in STJ else V0J.get(b, LF[b]['vm']):.6f}",
                Ph0=f"{STJ[b]['ph'] if b in STJ else math.radians(LF[b]['va']):.6f}", Pmec="0.000000", Kgov="0", PSSK="0", Kiq="0", Kdrp="0", KA="80", ExTA="0.02",
                ExTB=f"{a.extb:g}", ExTC="1", Uelq="-0.45", Kuel="2", Ttrip="1e6", Ptrip="0.0")
    pl = u.find("paramlist")
    for kk, vv in vals.items():
        if kk in p: p[kk].set("value", vv)
        else: ET.SubElement(pl, "param", {"name": kk, "value": vv})
    m.append(u)
    n = copy.deepcopy(lab); n.set("id", newid()); n.set("x", str(x + 54)); n.set("y", str(y)); pv(n)["Name"].set("value", f"B_{b}"); m.append(n)
    print(f"C{k + 1} at B_{b}: P0 {vals['P0']} Sbase {vals['Sbase']} H {vals['H']} V0 {vals['V0']} Ph0 {vals['Ph0']} ({LF[b]['va']:+.2f} deg) at ({x}, {y})")
print(f"{len(LAY)} condensers, {sum(s for _, s in LAY):.0f} MVA in all")
if not a.dry: tree.write(a.pscx, encoding="utf-8", xml_declaration=True); print("written", a.pscx)
