r"""Carmona 400 kV bus (CAR) as a radial load tap of the WAN zone (RUNLOG S32 sec 19, agent claude-mac; owner's decision).

usage: python iberia_eq/pscad/patch_carmona.py --src C:\PSCAD_work\v6j12cs --dst C:\PSCAD_work\claude-mac\v6j12csk
       [--k 0.30] [--vwan 415.23] [--vcar 409.1] [--rx 0.1] [--x ohm] [--dry]
Why (S32 sec 18): Fig 1-8 (Carmona, 400 kV) is the report's most reliable voltage trace, anchored by the Carmona PMU values
printed in Figs 3-27 / 3-28 and the 409.1 kV of footnote 72. The model has no Carmona node: WAN is the six-substation
Seville-zone hub (Guillena, Don Rodrigo, Arcos, Pinar del Rey, Tarifa, Huelva; SCADA 408-414 kV) and starts at 415.2 kV
(v18b1, r 0), so every comparison carried a zone offset. Carmona sits about 30 km east of Seville and reads below its
neighbours: a load pocket [inf, Fig 2-4 SCADA].
Edit (Main canvas, file edit, skill P12; new nodes, so a cold start):
  - a share --k of the WAN zone load (both VLoad_WAN branches, R = RLoad_WAN, L = LLoad_WAN, the voltage-dependent and
    LFDD-scaled signals) moves to a new bus B_CAR: the WAN base gains 101.958 / 1.62271 become / (1 - k) and two new
    varrlc0 loads at B_CAR take R = RLoad_WAN (1 - k) / k (same for L), so the zone total is unchanged;
  - a new pi_section L_CAR B_WAN - B_CAR (R = --rx X, Rz = 3 R, Lz = 3 L, C 0.0118 uF / 0.31 ohm, Cz = 0.6 C, as the zone
    lines), X solved so that CAR = --vcar at WAN = --vwan with the moved load as constant impedance (pi model);
  - V_CAR: a measuring node label (MeasV 1, VName V_CAR) and a recorder (pgb V_CAR).
Nothing else changes: WAN_TS, the Sevilla / Cadiz relays, RPump_WAN and CSH_WAN stay on WAN.
"""
import argparse, copy, math, os, random, shutil
import xml.etree.ElementTree as ET
G = 18; W = 2 * math.pi * 50
ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--dst", required=True)
ap.add_argument("--k", type=float, default=0.30); ap.add_argument("--vwan", type=float, default=415.23); ap.add_argument("--vcar", type=float, default=409.1)
ap.add_argument("--rx", type=float, default=0.1); ap.add_argument("--dry", action="store_true")
ap.add_argument("--x", type=float, help="S32 sec 22: line X [ohm] given directly (car_tap_fit.py on the v23 record: 8.9; the solved value from --vcar was 16.84), instead of solving for --vcar"); a = ap.parse_args()
prm = lambda u: {p.get("name"): p for p in u.iter("param")}
val = lambda u, k: prm(u)[k].get("value")
src = os.path.join(a.src, "v2.pscx"); root = ET.parse(src).getroot()
main = [d for d in root.find("definitions") if d.get("name") == "Main"][0]; sch = main.find("schematic"); els = list(sch)
one = lambda f, what: (lambda r: r[0] if len(r) == 1 else (_ for _ in ()).throw(SystemExit(f"{what}: {len(r)} matches")))([e for e in els if f(e)])
if any(e.get("defn") == "master:pi_section" and val(e, "Name") == "L_CAR" for e in els): raise SystemExit("already patched (L_CAR)")
gR = one(lambda e: e.get("defn") == "master:gain" and val(e, "G") == "101.958", "WAN R base gain")
gL = one(lambda e: e.get("defn") == "master:gain" and val(e, "G") == "1.62271", "WAN L base gain")
for g, lab in ((gR, "RLoad_WANg"), (gL, "LLoad_WANg")):        # the gain must feed the WAN label (checked by position)
    out = [e for e in els if e.get("defn") == "master:datalabel" and (int(e.get("x")), int(e.get("y"))) == (int(g.get("x")) + 36, int(g.get("y")))]
    assert len(out) == 1 and val(out[0], "Name") == lab, f"gain {val(g, 'G')} does not feed {lab}"
loads = [e for e in els if e.get("defn") == "v2:varrlc0" and val(e, "Name") == "VLoad_WAN"]
lR = [e for e in loads if val(e, "R") == "RLoad_WAN"]; lL = [e for e in loads if val(e, "L") == "LLoad_WAN"]
assert len(lR) == 1 and len(lL) == 1, "VLoad_WAN R / L branches"
lR, lL = lR[0], lL[0]
R0, L0 = float(val(gR, "G")), float(val(gL, "G"))
# --- line X from the load-flow target (pi model, moved load as constant impedance at its base value)
ZL = 1 / (a.k * (1 / R0 + 1 / (1j * W * L0)))
def vcar(X):
    R = a.rx * X; C = 0.0118e-6 * X / 0.31; Zp = 1 / (1 / ZL + 1j * W * C / 2); return abs(a.vwan * Zp / (R + 1j * X + Zp))
lo, hi = 0.1, 200.0
for _ in range(60):
    mid = (lo + hi) / 2; lo, hi = (mid, hi) if vcar(mid) > a.vcar else (lo, mid)
X = a.x if a.x else (lo + hi) / 2; Rl = a.rx * X; Cl = 0.0118 * X / 0.31
Pm, Qm = a.vcar ** 2 * a.k / R0, a.vcar ** 2 * a.k / (W * L0)
print(f"moved load {a.k:.2f} of WAN: {Pm:.0f} MW, {Qm:.0f} Mvar at {a.vcar} kV; L_CAR X {X:.2f} ohm (~{X / 0.31:.0f} km), R {Rl:.2f} ohm, "
      f"C {Cl:.3f} uF; CAR {vcar(X):.2f} kV at WAN {a.vwan} kV")
# --- free rectangle inside the canvas extents (patch_dsoshed.py placement rule, S32 sec 6)
occ = set()
def mark(x, y, m=3):
    for dx in range(-m, m + 1):
        for dy in range(-m, m + 1): occ.add((x + dx, y + dy))
for u in sch.iter():
    if u.get("x") is None or u.get("y") is None: continue
    bx, by = int(u.get("x")) // G, int(u.get("y")) // G; mark(bx, by)
    vs = [(bx + int(v.get("x")) // G, by + int(v.get("y")) // G) for v in u.iter("vertex")]
    for (ax, ay), (cx, cy) in zip(vs, vs[1:]):
        n = max(abs(cx - ax), abs(cy - ay), 1)
        for t in range(n + 1): mark(round(ax + t / n * (cx - ax)), round(ay + t / n * (cy - ay)), 1)
us = [u for u in els if u.get("x") is not None]; XS = [int(u.get("x")) // G for u in us]; YS = [int(u.get("y")) // G for u in us]
BW, BH = 44, 18
free = lambda x, y: all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit("no free rectangle inside the canvas extents: place by hand")
x0, y0 = spot; print(f"block at grid ({x0}, {y0}) = raw ({x0 * G}, {y0 * G})")
def nid(): return str(random.randint(10 ** 9, 2 * 10 ** 9 - 1))
def put(tmpl, gx, gy, **kv):
    e = copy.deepcopy(tmpl); e.set("id", nid()); e.set("x", str(gx * G)); e.set("y", str(gy * G)); q = prm(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
nl = one(lambda e: e.get("defn") == "master:nodelabel" and val(e, "Name") == "B_WAN" and val(e, "MeasV") == "1", "measuring B_WAN label")
nl0 = [e for e in els if e.get("defn") == "master:nodelabel" and val(e, "Name") == "B_WAN" and val(e, "MeasV") == "0"][0]
dl = [e for e in els if e.get("defn") == "master:datalabel"][0]
gnd = [e for e in els if e.get("defn") == "master:ground" and (int(e.get("x")), int(e.get("y"))) == (int(lR.get("x")) + 36, int(lR.get("y")))]
assert len(gnd) == 1, "ground of VLoad_WAN R"; gnd = gnd[0]
pgb = one(lambda e: e.get("defn") == "master:pgb" and val(e, "Name") == "V_WAN", "V_WAN recorder")
pgbl = one(lambda e: e.get("defn") == "master:datalabel" and val(e, "Name") == "V_WAN", "V_WAN data label")
pis = one(lambda e: e.get("defn") == "master:pi_section" and val(e, "Name") == "L29", "template line L29")
# 1 WAN keeps 1 - k of its load
gR.find("paramlist")  # (params edited in place)
prm(gR)["G"].set("value", f"{R0 / (1 - a.k):.6g}"); prm(gL)["G"].set("value", f"{L0 / (1 - a.k):.6g}")
for ld in (lR, lL):
    if "X0" in prm(ld):
        try: prm(ld)["X0"].set("value", f"{float(val(ld, 'X0')) / (1 - a.k):.6g}")
        except ValueError: pass
# 2 line L_CAR (ports at x -+ 18, node labels on them)
ln = put(pis, x0 + 4, y0 + 2, Name="L_CAR", Rp1=f"{Rl:.6g}", Lp1=f"{X / W:.6g}", Cp1=f"{Cl:.6g}", Rz1=f"{3 * Rl:.6g}", Lz1=f"{3 * X / W:.6g}", Cz1=f"{0.6 * Cl:.6g}")
put(nl0, x0 + 3, y0 + 2, Name="B_WAN"); put(nl0, x0 + 5, y0 + 2, Name="B_CAR")
# 3 loads at B_CAR (port at the component origin, ground at +2 grid as VLoad_WAN)
cR = put(lR, x0 + 12, y0 + 2, Name="VLoad_CAR", R="RLoad_CAR"); cL = put(lL, x0 + 18, y0 + 2, Name="VLoad_CAR", L="LLoad_CAR")
for c_, base in ((cR, lR), (cL, lL)):
    if "X0" in prm(c_):
        try: prm(c_)["X0"].set("value", f"{float(val(base, 'X0')) * (1 - a.k) / a.k:.6g}")
        except ValueError: pass
put(nl, x0 + 12, y0 + 2, Name="B_CAR", VName="V_CAR"); put(gnd, x0 + 14, y0 + 2)
put(nl0, x0 + 18, y0 + 2, Name="B_CAR"); put(gnd, x0 + 20, y0 + 2)
# 4 signals: RLoad_CAR = RLoad_WAN (1 - k) / k, LLoad_CAR likewise (gain: in at -2, out at +2 grid)
for i, (sin, sout) in enumerate((("RLoad_WAN", "RLoad_CAR"), ("LLoad_WAN", "LLoad_CAR"))):
    gy = y0 + 8 + 4 * i
    put(dl, x0 + 2, gy, Name=sin); put(gR, x0 + 4, gy, G=f"{(1 - a.k) / a.k:.6g}"); put(dl, x0 + 6, gy, Name=sout)
# 5 recorder V_CAR
put(pgb, x0 + 26, y0 + 8, Name="V_CAR"); put(pgbl, x0 + 26, y0 + 8, Name="V_CAR")
print(f"WAN base gains R {R0} -> {val(gR, 'G')}, L {L0} -> {val(gL, 'G')}; CAR R / L = WAN x {(1 - a.k) / a.k:.4g}")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
if os.path.exists(a.dst): raise SystemExit(f"{a.dst} exists")
shutil.copytree(a.src, a.dst, ignore=shutil.ignore_patterns("*.gf81_x86", "*.snp", "run_v2.lock"))
open(os.path.join(a.dst, "v2.pscx"), "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", os.path.join(a.dst, "v2.pscx"))
