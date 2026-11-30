r"""Out-of-step trip of the France AC tie from the measured angle Madrid - CE-West (S31 sec 66; twin: rms_replay.py --oos).

usage: python iberia_eq\pscad\patch_oos.py --pscx C:\PSCAD_work\<case>\v2.pscx [--deg 120] [--delay 0.02] [--keep-time]
The PSCAD example "Multi-Instance Modules/OOS_Protection.pscx" (installed examples) implements an impedance two-blinder
out-of-step relay (measuring unit with FFT, mho circles, blinders, a timing unit): too many module pages and a CT/VT
per line for this case. The twin's equivalent uses the angle between two buses, which the master library measures
directly: master:phasediff (Meters; PHAS3P, two 3-phase signals, output in degrees).
Edits on Main (project unloaded, skill P12; new components, so a cold start is needed):
  1 one CEW node label gets MeasV 1 / VName V_CEW (3-phase voltage signal, no node cost); V_MAD exists.
  2 phasediff(V_MAD, V_CEW) -> AMC [deg]; compare AMC > deg and compare (-AMC) > deg, summed -> OOSc.
  3 latch: integral (T = delay, Reset port to ZERO, limits 0..1) of OOSc, compare > 0.999 -> OOS (stays 1 once set).
  (AMC and OOS are recorded, pgb)
  4 the time compare that drives BRKFR (X 32.735 = 12:33:21.535) now drives BRKFRt; BRKFR = limit(BRKFRt + OOS, 0, 1).
     Without --keep-time the time compare is parked (X 1000): the separation is emergent.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--deg", type=float, default=120.0)
ap.add_argument("--delay", type=float, default=0.02); ap.add_argument("--keep-time", action="store_true"); ap.add_argument("--tbrk", default="32.735"); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
labs = [u for u in us if u.get("defn") == "master:datalabel"]; LAB = {}
for l in labs: LAB.setdefault(xy(l), []).append(l)
def names(x, y): return [pv(l)["Name"].get("value") for l in LAB.get((x, y), [])]
if any(pv(l)["Name"].get("value") == "BRKFRt" for l in labs): raise SystemExit("already patched (label BRKFRt exists)")
# 1 V_CEW
cew = [u for u in us if u.get("defn") == "master:nodelabel" and pv(u)["Name"].get("value") == "CEW"]
if not cew: raise SystemExit("no CEW node label")
pv(cew[0])["MeasV"].set("value", "1"); pv(cew[0])["VName"].set("value", "V_CEW"); print("V_CEW signal on node label CEW at", xy(cew[0]))
# 4 BRKFR time compare
tc = [u for u in us if u.get("defn") == "master:compare" and pv(u)["X"].get("value") == a.tbrk and "BRKFR" in names(xy(u)[0] + 2, xy(u)[1])]
if len(tc) != 1: raise SystemExit(f"{len(tc)} BRKFR time compares with X {a.tbrk}")
for l in LAB[(xy(tc[0])[0] + 2, xy(tc[0])[1])]:
    if pv(l)["Name"].get("value") == "BRKFR": pv(l)["Name"].set("value", "BRKFRt")
if not a.keep_time: pv(tc[0])["X"].set("value", "1000.000")
print("BRKFR time compare ->", "kept as backup" if a.keep_time else "parked (X 1000)")
cmpT = tc[0]; gT = [u for u in us if u.get("defn") == "master:gain"][0]
intT = [u for u in us if u.get("defn") == "master:integral" and pv(u)["Reset"].get("value") == "1" and pv(u)["Mthd"].get("value") == "0"][0]
hlT = [u for u in us if u.get("defn") == "master:hardlimit"][0]
sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]; lT = labs[0]
ymax = max(xy(u)[1] for u in us); nid = [1_399_000_000]; x0, y0 = 10, ymax + 12
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
# 2 phasediff (built from the compare element: new defn and its own parameter list)
pd = copy.deepcopy(cmpT); nid[0] += 1; pd.set("id", str(nid[0])); pd.set("defn", "master:phasediff"); pd.set("x", str(x0 * G)); pd.set("y", str(y0 * G))
pl = pd.find("paramlist")
for q in list(pl): pl.remove(q)
for k, v in (("Name", "AMC"), ("DorR", "1"), ("Rms1", ""), ("Rms2", ""), ("View", "1")): ET.SubElement(pl, "param", name=k, value=v)
sch.append(pd); put(lT, x0, y0 - 2, Name="V_MAD"); put(lT, x0, y0 + 2, Name="V_CEW"); put(lT, x0 + 4, y0, Name="AMC")
pgT = [u for u in us if u.get("defn") == "master:pgb" and pv(u)["Name"].get("value") == "PFR"][0]
put(pgT, x0 + 4, y0 - 6, Name="AMC"); put(lT, x0 + 4, y0 - 6, Name="AMC"); put(pgT, x0 + 44, y0 - 6, Name="OOS"); put(lT, x0 + 44, y0 - 6, Name="OOS")   # recorded
put(cmpT, x0 + 10, y0, X=f"{a.deg:g}", OL="0.0", OH="1.0"); put(lT, x0 + 8, y0, Name="AMC"); put(lT, x0 + 12, y0, Name="OOSp")
put(gT, x0 + 10, y0 + 6, G="-1.0"); put(lT, x0 + 8, y0 + 6, Name="AMC"); put(lT, x0 + 12, y0 + 6, Name="AMCn")
put(cmpT, x0 + 18, y0 + 6, X=f"{a.deg:g}", OL="0.0", OH="1.0"); put(lT, x0 + 16, y0 + 6, Name="AMCn"); put(lT, x0 + 20, y0 + 6, Name="OOSn")
put(sjT, x0 + 26, y0); put(lT, x0 + 24, y0, Name="OOSp"); put(lT, x0 + 26, y0 + 2, Name="OOSn"); put(lT, x0 + 28, y0, Name="OOSc")
# 3 latch
put(intT, x0 + 34, y0, T=f"{a.delay:g}", Yo="0.0", YHi="1.0", YLo="0.0"); put(lT, x0 + 32, y0, Name="OOSc"); put(lT, x0 + 36, y0, Name="OOSi"); put(lT, x0 + 34, y0 + 2, Name="ZERO")
put(cmpT, x0 + 42, y0, X="0.999", OL="0.0", OH="1.0"); put(lT, x0 + 40, y0, Name="OOSi"); put(lT, x0 + 44, y0, Name="OOS")
# 4 BRKFR = limit(BRKFRt + OOS)
put(sjT, x0 + 50, y0); put(lT, x0 + 48, y0, Name="BRKFRt"); put(lT, x0 + 50, y0 + 2, Name="OOS"); put(lT, x0 + 52, y0, Name="BRKFRs")
put(hlT, x0 + 58, y0, UL="1.0", LL="0.0"); put(lT, x0 + 56, y0, Name="BRKFRs"); put(lT, x0 + 60, y0, Name="BRKFR")
print(f"out-of-step: |angle MAD - CEW| > {a.deg:g} deg for {a.delay:g} s -> BRKFR latched open; blocks at ({x0}, {y0})")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
