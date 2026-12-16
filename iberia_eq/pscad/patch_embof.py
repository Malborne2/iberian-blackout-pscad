r"""Over-frequency trip of the embedded (DSO-connected) synchronous units E1-E3 (RUNLOG S34c sec 101; build_rt.py --emb-of HZ[:T]).

usage: python iberia_eq\pscad\patch_embof.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx --hz 50.2 [--delay 0.15]
                                             [--p0 1520,760,1035,621,414,535] [--dry]
Called by build_rt.py --emb-of after patch_v14.py (it extends patch_v14's turbine-trip path). Default builds never call it.
Why: DSO-connected generation trips on interface over-frequency ([FR] Table 3-4 p.173, SOURCES.md sec 19: 50.2 / 50.5 Hz,
~150 ms incl. breaker). In the v38g chain E3-CAT (535 MW) runs away to 55-73 Hz after the slip (v38gk3ec: > 50.2 Hz from
r 80.36) because nothing trips it.
Edit (SyncUnit definition, every instance; control only, no electrical node):
  OF1 = Wspd > Wof ; OF2 = on-delay(OF1, Tof) (definite time, resets) ; OF3 = integral(OF2) (never decreases: latch) ;
  OFL = OF3 > 1e-9 ; OFX = 1e6 x OFL ; TTRG = TTRG0 + OFX, where TTRG0 = t + 1e6 x UF latch is patch_v14's sum (renamed).
  The existing compare TTRG > Ttrip then applies the turbine trip Pmec += Ptrip (the nuclear UF / Table 3-1 path).
  New module parameters Wof (rad/s, default 1e9 = off) and Tof (s, default 0.15) on every SyncUnit instance.
Instance values on the units whose P0 is in --p0 (make_stagec 'emb' = E1-E3, 8 instances): Wof = 2 pi --hz, Tof = --delay,
Ptrip = -P0 / Sbase (Pmec to zero; Kgov 0 on these units, so PMT = 0 after the trip), Ttrip = 1e6 (as built).
Limitation: a turbine trip, not a breaker: the tripped unit stays on its bus (inertia, AVR / Q-hold, synchronising torque),
as the nuclear UF trips do.
"""
import argparse, copy, math
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--hz", type=float, required=True)
ap.add_argument("--delay", type=float, default=0.15, help="[FR] Table 3-4: ~150 ms with breaker")
ap.add_argument("--p0", default="1520,760,1035,621,414,535", help="P0 of the units to arm (make_stagec 'emb')")
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot()
su = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0]; sch = su.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
lab = lambda u: pv(u)["Name"].get("value") if "Name" in pv(u) else None
if any(u.get("defn") == "master:datalabel" and lab(u) == "OFX" for u in us): raise SystemExit("already patched (label OFX exists)")
tt = [u for u in us if u.get("defn") == "master:datalabel" and lab(u) == "TTRG" and xy(u) != (17, 94)]
assert len(tt) == 1, f"patch_v14's TTRG sum output label not found ({len(tt)}); run patch_v14.py first (build_rt --k6)"
T = lambda d, **kv: [u for u in us if u.get("defn") == d and all(pv(u)[k].get("value") == v for k, v in kv.items())][0]
lT, gT, imT, cmT, intT = T("master:datalabel"), T("master:gain"), T("master:import"), T("master:compare", X="Ttrip"), T("master:integral")
add = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["D"].get("value") == "1" and pv(u)["F"].get("value") == "1"][0]
rp = [d for d in root.iter("Definition") if d.get("name") == "RES_Plant"][0]
dlT = [u for u in rp.find("schematic") if u.get("defn") == "master:delay"][0]       # binary on-delay template (EMTDC_XONDLAY)
nid = [1_403_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
L = lambda x, y, n: put(lT, x, y, Name=n)
x0, y = 112, 62                                                    # free rows below patch_v14's blocks (x 112-140, y 10-54)
assert not [u for u in us if 110 <= xy(u)[0] <= 146 and 58 <= xy(u)[1] <= 76], "canvas strip (110-146, 58-76) not free"
put(cmT, x0 + 6, y, X="Wof", OL="0", OH="1"); L(x0 + 4, y, "Wspd"); L(x0 + 8, y, "OF1")
put(dlT, x0 + 12, y, T="Tof", INTR="0"); L(x0 + 10, y, "OF1"); L(x0 + 14, y, "OF2")
put(intT, x0 + 18, y, T="1.0", Yo="0.0", YHi="1e6", YLo="0.0", Reset="0"); L(x0 + 16, y, "OF2"); L(x0 + 20, y, "OF3")
put(cmT, x0 + 24, y, X="1e-9", OL="0", OH="1"); L(x0 + 22, y, "OF3"); L(x0 + 26, y, "OFL")
put(gT, x0 + 30, y, G="1e6"); L(x0 + 28, y, "OFL"); L(x0 + 32, y, "OFX")
pv(tt[0])["Name"].set("value", "TTRG0")
put(add, x0 + 6, y + 6); L(x0 + 4, y + 6, "TTRG0"); L(x0 + 6, y + 8, "OFX"); L(x0 + 8, y + 6, "TTRG")
put(imT, x0, y + 10, Name="Wof"); put(imT, x0, y + 12, Name="Tof")
cat = su.find("form").find("category"); tmpl = [p for p in cat.iter("parameter") if p.get("name") == "Ttrip"][0]
NEW = {"Wof": ("1e9", "OF trip rotor speed threshold (1e9 = off)", "rad/s"), "Tof": ("0.15", "OF trip delay (definite time)", "s")}
for n, (v, d_, u_) in NEW.items():
    p = copy.deepcopy(tmpl); p.set("name", n); p.set("desc", d_); p.set("unit", u_); p.find("value").text = v; cat.append(p)
P0 = {float(x) for x in a.p0.split(",")}; k = 0; armed = []
for u in root.iter("User"):
    if not (u.get("defn") or "").endswith(":SyncUnit"): continue
    pl = u.find("paramlist") if u.find("paramlist") is not None else u.find("parameters"); q = pv(u)
    for n, (v, _, _) in NEW.items():
        if n not in q: ET.SubElement(pl, "param", name=n, value=v)
    k += 1; q = pv(u)
    p0, sb = float(q["P0"].get("value")), float(q["Sbase"].get("value"))
    if p0 in P0:
        assert float(q["Ttrip"].get("value")) >= 1e5, f"unit P0 {p0}: Ttrip {q['Ttrip'].get('value')} already used"
        q["Wof"].set("value", f"{2 * math.pi * a.hz:.4f}"); q["Tof"].set("value", f"{a.delay:g}"); q["Ptrip"].set("value", f"{-p0 / sb:.4f}")
        armed.append(f"{p0:g}/{sb:g}")
print(f"SyncUnit: OF latch on the Ttrip path (TTRG = TTRG0 + 1e6 OF latch); Wof / Tof on {k} instances; armed at {a.hz:g} Hz "
      f"(Wof {2 * math.pi * a.hz:.4f} rad/s), {a.delay:g} s, Ptrip -P0/Sbase on {len(armed)}: {', '.join(armed)}")
if len(armed) < len(P0): raise SystemExit(f"only {len(armed)} instances matched --p0 {a.p0}")
if a.dry: print("dry: not written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
