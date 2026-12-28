r"""Design v97 (order: claude-paper RUNLOG sec 130): tripped units leave the grid.

usage: python iberia_eq/pscad/patch_v97.py --pscx <case>/v2.pscx [--hz 47.5] [--delay 0.3] [--pump-hz 49.55] [--dry]
Apply to a case that already has patch_v14, patch_embof and patch_embbrk (v80kg). New storage: needs a cold chain.
  1. Under-frequency generator breaker on three units (build_v2 names in brackets):
       1,520 MW embedded block, Sbase 1688.9 (E1 embedded at NW)  -> BRKE1NW
       570 MW unit, Sbase 1611.1 (G4 N thermal)                   -> BRKG4
       600 MW unit, Sbase 1666.7 (G8 PT conventional)             -> BRKG8
     SyncUnit (all instances; control only): UB1 = Wspd < Wbk ; UB2 = on-delay(UB1, Tbk) (definite time, resets) ;
     latch UBL ; output port UFB = UBL ; TTRG += 1e6 x UBL (so the turbine power goes with it, Pmec += Ptrip).
     Module parameters Wbk (rad/s, 0 = off) and Tbk (s) are literal arguments of the compiled call: live after a snapshot.
     Each breaker: a master:breaker3 in the unit's terminal wire (+1 three-phase bus = 3 nodes).
     The governor of G4 / G8 (Kgov, limit 0.054 pu) stays on the disconnected machine.
  2. Portuguese pumps M5 (438 MW) and M6 (470 MW) become one unit of 908 MW behind BRKM5 (-3 nodes), at --pump-hz.
     The M6 frequency stage stays; its output BRKM6 drives nothing.
"""
import argparse, copy, math, sys
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--hz", type=float, default=47.5)
ap.add_argument("--delay", type=float, default=0.3); ap.add_argument("--pump-hz", type=float, default=49.55); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
UNITS = [("BRKE1NW", "1688.9", "1520.0"), ("BRKG4", "1611.1", "570.0"), ("BRKG8", "1666.7", "600.0")]
tree = ET.parse(a.pscx); root = tree.getroot(); D = {d.get("name"): d for d in root.iter("Definition")}
su, mn = D["SyncUnit"], D["Main"].find("schematic"); sch = su.find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}; val = lambda u, k: pv(u)[k].get("value") if k in pv(u) else None
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G); nid = [1_730_000_000]
def new(t, s, x, y, **kv):
    e = copy.deepcopy(t); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    s.append(e); return e
def verts(w):
    x, y = xy(w); return [(x + int(v.get("x")) // G, y + int(v.get("y")) // G) for v in w.iter("vertex")]
mus = [u for u in mn.findall("User") if u.get("x") is not None]
if any(u.get("defn") == "master:breaker3" and val(u, "NAME") == "BRKG4" for u in mus): sys.exit("already patched (BRKG4 exists)")
# ---- module: latch, port UFB, turbine trip
sus = [u for u in sch.findall("User") if u.get("x") is not None]
def T(d, **kv): return [u for u in sus if u.get("defn") == d and all(val(u, k) == v for k, v in kv.items())][0]
tt = [u for u in sus if u.get("defn") == "master:datalabel" and val(u, "Name") == "TTRG" and xy(u) != (17, 94)]
assert len(tt) == 1, "TTRG sum output label not found (patch_v14 / patch_embof first)"
if [u for u in sus if 108 <= xy(u)[0] <= 150 and 80 <= xy(u)[1] <= 100]: sys.exit("module canvas (108-150, 80-100) not free")
lT, gT, imT, cmT, intT = T("master:datalabel"), T("master:gain"), T("master:import"), T("master:compare", X="Ttrip"), T("master:integral")
add = [u for u in sus if u.get("defn") == "master:sumjct" and val(u, "D") == "1" and val(u, "F") == "1"][0]
dlT = [u for u in D["RES_Plant"].find("schematic") if u.get("defn") == "master:delay"][0]
exT = [u for d in D.values() if d.find("schematic") is not None for u in d.find("schematic").findall("User") if u.get("defn") == "master:export"][0]
L = lambda x, y, n: new(lT, sch, x, y, Name=n)
x0, y = 112, 82
new(cmT, sch, x0 + 6, y, X="Wbk", OL="1", OH="0"); L(x0 + 4, y, "Wspd"); L(x0 + 8, y, "UB1")
new(dlT, sch, x0 + 12, y, T="Tbk", INTR="0"); L(x0 + 10, y, "UB1"); L(x0 + 14, y, "UB2")
new(intT, sch, x0 + 18, y, T="1.0", Yo="0.0", YHi="1e6", YLo="0.0", Reset="0"); L(x0 + 16, y, "UB2"); L(x0 + 20, y, "UB3")
new(cmT, sch, x0 + 24, y, X="1e-9", OL="0", OH="1"); L(x0 + 22, y, "UB3"); L(x0 + 26, y, "UBL")
new(gT, sch, x0 + 30, y, G="1e6"); L(x0 + 28, y, "UBL"); L(x0 + 32, y, "UBX")
pv(tt[0])["Name"].set("value", "TTRG1")
new(add, sch, x0 + 6, y + 6); L(x0 + 4, y + 6, "TTRG1"); L(x0 + 6, y + 8, "UBX"); L(x0 + 8, y + 6, "TTRG")
new(imT, sch, x0, y + 10, Name="Wbk"); new(imT, sch, x0, y + 12, Name="Tbk")
L(x0 + 4, y + 14, "UBL"); new(exT, sch, x0 + 2, y + 14, Name="UFB")          # export input port N at x + 2
ofb = [p for p in su.find("graphics").iter("Port") if any(q.get("name") == "name" and q.get("value") == "OFB" for q in p.iter("param"))][0]
p = copy.deepcopy(ofb); p.set("id", "1730100001"); p.set("x", "0"); p.set("y", str(3 * G)); pv(p)["name"].set("value", "UFB"); su.find("graphics").append(p)
for svg in su.iter("svg"): svg.append(ET.fromstring(f'<port model="Transfer" name="UFB" x="0" y="{3 * G}" dim="1" mode="Output" type="Real">true</port>'))
cat = su.find("form").find("category"); tmpl = [q for q in cat.iter("parameter") if q.get("name") == "Ttrip"][0]
NEW = {"Wbk": ("0", "UF breaker rotor speed threshold (0 = off)", "rad/s"), "Tbk": ("0.3", "UF breaker delay (definite time)", "s")}
for n, (v, d_, u_) in NEW.items():
    q = copy.deepcopy(tmpl); q.set("name", n); q.set("desc", d_); q.set("unit", u_); q.find("value").text = v; cat.append(q)
# ---- instances: new parameters everywhere, the new port must be free
pts = {}
for u in mus: pts.setdefault(xy(u), []).append(u.get("defn"))
wires = [verts(w) for w in mn.findall("Wire")]
def onwire(x, y):
    return any(min(p[0], q[0]) <= x <= max(p[0], q[0]) and min(p[1], q[1]) <= y <= max(p[1], q[1]) and (p[0] == q[0] or p[1] == q[1])
               for P in wires for p, q in zip(P, P[1:]))
units = [u for u in root.iter("User") if (u.get("defn") or "").endswith(":SyncUnit")]
for u in units:
    pl = u.find("paramlist") if u.find("paramlist") is not None else u.find("parameters")
    for n, (v, _, _) in NEW.items():
        if n not in pv(u): ET.SubElement(pl, "param", name=n, value=v)
    x, y_ = xy(u)
    if (x, y_ + 3) in pts or onwire(x, y_ + 3): sys.exit(f"port UFB of the unit at {x, y_} would touch {pts.get((x, y_ + 3), 'a wire')}")
# ---- breakers
brT = [u for u in mus if u.get("defn") == "master:breaker3" and val(u, "NAME") == "BRKM1"][0]
lM = [u for u in mus if u.get("defn") == "master:datalabel"][0]
w_hz = 2 * math.pi * a.hz; done = []
for name, sb, p0 in UNITS:
    us_ = [u for u in units if val(u, "Sbase") == sb and val(u, "P0") == p0]
    assert len(us_) == 1, f"{name}: {len(us_)} units with Sbase {sb} P0 {p0}"
    u = us_[0]; x, yu = xy(u); X = x + 3
    w = [w_ for w_ in mn.findall("Wire") if verts(w_) == [(X, yu - 7), (X, yu)]]
    assert len(w) == 1, f"{name}: no straight terminal wire ({X}, {yu - 7})-({X}, {yu})"
    near = [(q, d) for q, d in pts.items() if X - 2 <= q[0] <= X + 2 and yu - 6 <= q[1] <= yu - 1]
    if near: sys.exit(f"{name}: breaker site not free: {near}")
    b = new(brT, mn, X, yu - 4, NAME=name, BP=f"PB{name[3:]}"); b.set("orient", "1")
    w2 = copy.deepcopy(w[0]); nid[0] += 1; w2.set("id", str(nid[0])); w2.set("y", str((yu - 2) * G)); mn.append(w2)
    for w_, n in ((w[0], 1), (w2, 2)):
        list(w_.iter("vertex"))[1].set("y", str(n * G))
        if w_.get("h"): w_.set("h", str(n * G + 10))
    new(lM, mn, X - 3, yu + 3, Name=name)                             # on the unit's port UFB (0, +3); (0, -3) is OFB
    q = pv(u); q["Wbk"].set("value", f"{w_hz:.4f}"); q["Tbk"].set("value", f"{a.delay:g}")
    ptr = f"{-float(p0) / float(sb):.4f}"; old = q["Ptrip"].get("value")
    assert float(q["Ttrip"].get("value")) >= 1e5 and (float(old) == 0 or abs(float(old) - float(ptr)) < 1e-3), f"{name}: Ttrip / Ptrip already used ({old})"
    if float(old) == 0: q["Ptrip"].set("value", ptr)
    done.append(f"{name} (Sbase {sb}, Ptrip {old} -> {q['Ptrip'].get('value')})")
# ---- pumps M5 + M6
pu = lambda p0: [u for u in mus if (u.get("defn") or "").endswith(":PumpUnit") and val(u, "P0") == p0]
m5, m6 = pu("-438.0"), pu("-470.0"); assert len(m5) == 1 and len(m6) == 1, "M5 / M6 pump units not found"
m5, m6 = m5[0], m6[0]; S = 908.0 / 0.863; Q = float(val(m5, "Q0")) + float(val(m6, "Q0"))
for k, v in (("Sbase", f"{S:.1f}"), ("Ibase", f"{S / (3 ** 0.5 * 400):.4f}"), ("P0", "-908.0"), ("Q0", f"{Q:.1f}")): pv(m5)[k].set("value", v)
x6, y6 = xy(m6)
brk6 = [u for u in mus if u.get("defn") == "master:breaker3" and val(u, "NAME") == "BRKM6"]; assert len(brk6) == 1
lab6 = [u for u in mus if u.get("defn") == "master:nodelabel" and val(u, "Name") == "P_M6"]; assert len(lab6) == 2
pld = [u for u in mus if u.get("defn") == "master:datalabel" and val(u, "Name") == "PLD0" and xy(u) == (x6, y6 + 2)]; assert len(pld) == 1
bx, by = xy(brk6[0]); w6 = [w_ for w_ in mn.findall("Wire") if verts(w_) == [(bx + 2, by - 7), (bx + 2, by)]]
assert len(w6) == 1, f"M6 bus wire at ({bx + 2}, {by}) not found"
for e in (m6, brk6[0], *lab6, *pld, *w6): mn.remove(e)
cp = [u for u in mn.findall("User") if u.get("defn") == "master:compare" and xy(u) == (19, 434) and val(u, "X") == "49.6"]
assert len(cp) == 1, "M5 frequency compare (19, 434) X 49.6 not found"
pv(cp[0])["X"].set("value", f"{a.pump_hz:g}")
print(f"v97: UF breaker {a.hz:g} Hz ({w_hz:.4f} rad/s) {a.delay:g} s on {', '.join(done)}; port UFB on {len(units)} SyncUnit instances; "
      f"pumps M5+M6 = one unit 908 MW (Sbase {S:.1f}, Q0 {Q:.1f}) at {a.pump_hz:g} Hz, M6 unit, breaker and node removed")
if a.dry: print("dry: not written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
