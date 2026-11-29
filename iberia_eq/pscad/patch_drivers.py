r"""Pre-event minute drivers from the report (S31 sec 33): RES ramp 500 MW by 12:32:48 and a 317 MW net load step at 12:32:00.

usage: python iberia_eq\pscad\patch_drivers.py --pscx C:\PSCAD_work\<case>\v2.pscx [--ramp 500 --ramp-end 48 --dg 317]
                                               [--t0 20 --tw 5] [--psum 20590]
Data: [FR] p.13 "From 12:32:00 to 12:32:48 ... the active power output of large RES generators in Spain decreased by
approximately 500 MW" (fixed power factor); [FR] Fig 1-8 "317 MW net load increase assumed at 12:32:00". The build_v2
replay had a 270 MW ramp over 57 s ([CA] p.88 less events 2a/2b) and no step; export then fell by about 400 MW against
the report's 1,050 MW (pm_v4b; twin replay S31 sec 33). Twin replay with these drivers (rms_replay.py --ramp 500
--ramp-end 48 --dg 317, design v6i): export 1,490 -> about 420 MW at 12:32:56 (report 450), 400 kV max 417 -> 421.6 kV
at 12:32:57 (Fig 3-7a: 421.8).
Edits on the Main canvas (the project must not be loaded, skill P12):
  1 the RRAMP upramp (X1 = t0, the only upramp with output label RRAMP): X2 = t0 + ramp_end / tw, Y2 = ramp / psum
  2 new upramp DGR: X1 = t0, X2 = t0 + 0.001, Y2 = dg / psum, input TR (a step at 12:32:00, pro rata on all RES:
    lost embedded generation, as the twin's --dg)
  3 new sumjct RRAMPT = RRAMP + DGR; the three -1 gains whose input label is RRAMP now read RRAMPT (RF_N, RF_S, RF_O)
  4 rooftop PV band (--pv-dv0 7, width 12 kV): the 13 PVo_<bus> consts 3/12 -> 7/12, so the voltage-driven PV trips act
    from +7 kV above the bus voltage at 12:32:00; [FR]'s 317 MW step already covers the distributed-generation loss of the
    pre-event minute. Twin (rms_replay.py --dg 317 --pv-dv 7 19): export 1,490 -> 407 MW at 12:32:56 (report 450), PV
    43 MW by 12:33:15; with the old band (3..15) the PV trips double-count (export 274 MW).
Not snapshot-safe for an earlier snapshot of the case (upramp data is kept from t = 0, and the blocks are new): run cold.
Refuses to apply twice.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--ramp", type=float, default=500.0)
ap.add_argument("--ramp-end", type=float, default=48.0); ap.add_argument("--dg", type=float, default=317.0); ap.add_argument("--t0", type=float, default=20.0)
ap.add_argument("--tw", type=float, default=5.0); ap.add_argument("--psum", type=float, default=20590.0)
ap.add_argument("--pv-dv0", type=float, default=7.0); ap.add_argument("--pv-width", type=float, default=12.0); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
labs = [u for u in us if u.get("defn") == "master:datalabel"]
def lab_at(x, y): return [l for l in labs if xy(l) == (x, y)]
if any(pv(l)["Name"].get("value") == "RRAMPT" for l in labs): raise SystemExit("already patched (label RRAMPT exists)")
ups = [u for u in us if u.get("defn") == "master:upramp" and any(pv(l)["Name"].get("value") == "RRAMP" for l in lab_at(xy(u)[0] + 2, xy(u)[1]))]
if len(ups) != 1: raise SystemExit(f"{len(ups)} RRAMP upramps")
up = ups[0]; p = pv(up)
if abs(float(p["X1"].get("value")) - a.t0) > 1e-6: raise SystemExit(f"RRAMP X1 = {p['X1'].get('value')}, expected t0 {a.t0}")
print(f"RRAMP: X2 {p['X2'].get('value')} -> {a.t0 + a.ramp_end / a.tw:g}, Y2 {p['Y2'].get('value')} -> {a.ramp / a.psum:.6f}")
p["X2"].set("value", f"{a.t0 + a.ramp_end / a.tw:g}"); p["Y2"].set("value", f"{a.ramp / a.psum:.6f}")
gains = [u for u in us if u.get("defn") == "master:gain" and float(pv(u)["G"].get("value")) == -1.0
         and any(pv(l)["Name"].get("value") == "RRAMP" for l in lab_at(xy(u)[0] - 2, xy(u)[1]))]
if len(gains) != 3: raise SystemExit(f"{len(gains)} gains read RRAMP (expected 3: RF_N, RF_S, RF_O)")
for g in gains:
    for l in lab_at(xy(g)[0] - 2, xy(g)[1]):
        if pv(l)["Name"].get("value") == "RRAMP": pv(l)["Name"].set("value", "RRAMPT")
print("3 RF gains now read RRAMPT")
sj = [u for u in us if u.get("defn") == "master:sumjct" and pv(u).get("F") is not None and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]
ymax = max(xy(u)[1] for u in us); x0, y0 = 10, ymax + 12; nid = [1_397_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
put(up, x0, y0, X1=f"{a.t0:g}", X2=f"{a.t0 + 0.001:g}", Y2=f"{a.dg / a.psum:.6f}")
put(labs[0], x0 - 2, y0, Name="TR"); put(labs[0], x0 + 2, y0, Name="DGR")
put(sj, x0 + 10, y0); put(labs[0], x0 + 8, y0, Name="RRAMP"); put(labs[0], x0 + 10, y0 + 2, Name="DGR"); put(labs[0], x0 + 12, y0, Name="RRAMPT")
print(f"DGR step {a.dg:g} MW ({a.dg / a.psum:.6f}) at {a.t0:g} s and RRAMPT = RRAMP + DGR placed at ({x0}, {y0})")
# 4 rooftop PV band (S31 sec 34): onset dv0 above the bus V held at t0, same width; the PVo_<bus> consts = dv0 / width
pvo = [u for u in us if u.get("defn") == "master:const" and any((pv(l)["Name"].get("value") or "").startswith("PVo_") for l in lab_at(xy(u)[0] + 2, xy(u)[1]))]
if len(pvo) != 13: raise SystemExit(f"{len(pvo)} PVo consts (expected 13)")
for u in pvo:
    old = float(pv(u)["Value"].get("value"))
    if abs(old - 3.0 / a.pv_width) > 1e-6: raise SystemExit(f"PVo const {old}, expected 3 / {a.pv_width:g} (band 3..15 kV)")
    pv(u)["Value"].set("value", f"{a.pv_dv0 / a.pv_width:.6g}")
print(f"rooftop PV band: +3..+15 kV -> +{a.pv_dv0:g}..+{a.pv_dv0 + a.pv_width:g} kV on 13 buses")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
