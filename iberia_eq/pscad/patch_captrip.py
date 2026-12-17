r"""Capacitor banks with overvoltage protection in the distribution shunts (RUNLOG S34 sec 171; owner: build and test it).

usage: python iberia_eq/pscad/patch_captrip.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--dry]
Why: the post-r 81 overshoot grows with load shedding and needs ~1-1.5 Gvar more absorption in the south-west (twin s8, s13);
in the twin a share of the DSO capacitance tripping on overvoltage removes most of it (s17-s19). Sources (SOURCES.md sec 171):
[FR] p.190 (Portugal applies OV protection to shunt capacitors); ABB DA handbook 8.10 (definite / inverse time 3-phase OV
protection on the bus voltage); NEMA US G 112-2021 (trip above ~110 %); e-distribucion SRZ001 (HV/MV substation banks ~10 % of
transformer rating). Share, threshold and delay are [inf] and set at stage C.
Edit (Main canvas, controls only, no electrical node; the DSO shunt branch of patch_dsoshed2 'reactor' mode is reused):
  per bus with a DSQa_<bus> gain (= -Qc x M, M = M_ES or M_PT): trip_<bus> = [time with VF_<bus> > CT_V] >= CT_T (integral,
  never decreases: latched); factor = 1 - CT_SH x trip; the gain's input M becomes M x factor (label MESC_<bus>), so the bus's
  DSO capacitance falls by CT_SH x M x Qc when it trips (the shed share keeps falling with M as before).
  Three master:const (Name CT_V / CT_T / CT_SH; defaults 1.12 pu, 0.2 s, 0.0). CT_SH 0 = the case unchanged. The const
  values are compiled per step in MainDyn (LIVE after a snapshot restore; snap_gate, sec 171).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true")
ap.add_argument("--at", default="73,349", help="grid x,y of the block area: an empty window inside the Main canvas (sec 171: below the content it was clamped onto other parts)"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = [u for u in sch.findall("User") if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
lab = lambda u: pv(u)["Name"].get("value") if u.get("defn") == "master:datalabel" else None
if any(lab(u) == "CT_SH" for u in us): raise SystemExit("already patched (CT_SH exists)")
T = lambda df: [u for u in us if u.get("defn") == df][0]
lT, cT, mT, gT, kT, iT = T("master:datalabel"), T("master:const"), T("master:mult"), T("master:gain"), T("master:compare"), T("master:integral")
sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["D"].get("value") == "1" and pv(u)["F"].get("value") == "1"][0]
at = {(int(u.get("x")), int(u.get("y"))): u for u in us}
buses = []
for u in us:
    n = lab(u)
    if not n or not n.startswith("DSQa_"): continue
    x, y = int(u.get("x")), int(u.get("y")); g = at.get((x - 2 * G, y)); m = at.get((x - 4 * G, y))
    if g is None or g.get("defn") != "master:gain" or lab(m) not in ("M_ES", "M_PT"): continue
    buses.append((n[5:], m, lab(m)))
if not buses: raise SystemExit("no DSQa_<bus> gain with an M_ES / M_PT input label found")
vf = {lab(u) for u in us if lab(u)}
x0, y0 = (int(v) for v in a.at.split(",")); nid = [1_710_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    for w in list(e):
        if w.tag == "wire": e.remove(w)
    sch.append(e); return e
for k_, (nm, val) in enumerate((("CT_V", "1.12"), ("CT_T", "0.2"), ("CT_SH", "0.0"))):
    put(cT, x0 + 6 * k_, y0, Name=nm, Value=val); put(lT, x0 + 6 * k_ + 2, y0, Name=nm)
done = []
for r_, (b, mlab, mname) in enumerate(buses):
    if f"VF_{b}" not in vf and f"VF_{b.replace('-', '_')}" not in vf: print(f"skip {b}: no VF_{b} label"); continue
    vfn = f"VF_{b}" if f"VF_{b}" in vf else f"VF_{b.replace('-', '_')}"
    y = y0 + 5 + 5 * r_; x = x0
    put(lT, x, y, Name=vfn); put(kT, x + 2, y, X="CT_V", OH="1.0", OL="0.0"); put(lT, x + 4, y, Name=f"CTA_{b}")
    put(lT, x + 7, y, Name=f"CTA_{b}"); put(iT, x + 9, y, T="1.0", YHi="1.0e6", YLo="0.0", Yo="0.0", Reset="0"); put(lT, x + 11, y, Name=f"CTI_{b}")
    put(lT, x + 14, y, Name=f"CTI_{b}"); put(kT, x + 16, y, X="CT_T", OH="1.0", OL="0.0"); put(lT, x + 18, y, Name=f"CTR_{b}")
    put(lT, x + 21, y, Name=f"CTR_{b}"); put(mT, x + 23, y); put(lT, x + 23, y + 2, Name="CT_SH"); put(lT, x + 25, y, Name=f"CTS_{b}")
    put(lT, x + 28, y, Name=f"CTS_{b}"); put(gT, x + 30, y, G="-1.0"); put(lT, x + 32, y, Name=f"CTN_{b}")
    put(lT, x + 35, y, Name=f"CTN_{b}"); put(sjT, x + 37, y); put(lT, x + 37, y + 2, Name="ONE_"); put(lT, x + 39, y, Name=f"CTF_{b}")
    put(lT, x + 42, y, Name=f"CTF_{b}"); put(mT, x + 44, y); put(lT, x + 44, y + 2, Name=mname); put(lT, x + 46, y, Name=f"MESC_{b}")
    pv(mlab)["Name"].set("value", f"MESC_{b}"); done.append(b)
print(f"captrip: {len(done)} buses {done}; consts CT_V 1.12 / CT_T 0.2 / CT_SH 0.0 at grid ({x0}, {y0})")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
tree.write(a.pscx, encoding="utf-8", xml_declaration=False); print("written", a.pscx)
