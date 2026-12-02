r"""Two-beat loss-of-synchronism trip (DRS) of the France AC tie, replacing the one-crossing out-of-step trip (S31 sec 85).

usage: python iberia_eq\pscad\patch_drs.py --pscx C:\PSCAD_work\<case>\v2.pscx [--d1 170] [--d2 90] [--tdrs 0.05] [--beats 2]
Needs patch_oos.py first (signals AMC = angle MAD - CEW [deg, +-180], AMCn = -AMC; BRKFR = limit(BRKFRt + OOS)).
[FR] sec 3.2.2.4 p.182-185: the RTE DRS relays count beats on the voltage envelope (>= 10 falling half-cycle peaks then 4
rising, minimum below a threshold); after the set number of beats (two on the France-Spain border) the relay trips after a
delay that starts when the voltage exceeds its average over the oscillation. Baixas - Vic opened at 12:33:21.407 (r 81.41),
loss of synchronism at about 12:33:19.62. The voltage minimum at the electrical centre coincides with the angle across the tie
passing 180 deg, so a beat is taken here from the angle (equivalent form [inf]):
  beat k : |AMC| > d1 (near the slip) after the previous stage;  return k : |AMC| < d2 after beat k (voltage back up)
  stage chain  S1 = beat 1, R1 = return 1, S2 = beat 2, R2 = return 2 (delay --tdrs) -> DRS = 1 -> BRKFR open (latched)
Each stage is the patch_oos latch (integral 0..1 of its condition with time constant T, compare > 0.999). d1 / d2 are
master:compare X values (live from a snapshot: set_live.py --cmp 170=..., 90=...). --beats 1 builds S1 -> R1 only.
The old one-crossing OOS stays computed and recorded (OOS) but no longer drives BRKFR. Records DRS and the stage signals.
New components: a new cold stage A is needed (build_rt.py runs one per build).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--d1", type=float, default=170.0)
ap.add_argument("--d2", type=float, default=90.0); ap.add_argument("--tdrs", type=float, default=0.05); ap.add_argument("--beats", type=int, default=2)
ap.add_argument("--test-hz", type=float, default=0.0, help="TEST ONLY: drive the DRS chain with a +-180 deg sawtooth at this slip frequency [Hz] instead of AMC")
a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
labs = [u for u in us if u.get("defn") == "master:datalabel"]; LAB = {}
for l in labs: LAB.setdefault(xy(l), []).append(l)
names = lambda x, y: [pv(l)["Name"].get("value") for l in LAB.get((x, y), [])]
allnames = {pv(l)["Name"].get("value") for l in labs}
if "DRS" in allnames: raise SystemExit("already patched (label DRS exists)")
if "AMCn" not in allnames or "BRKFRt" not in allnames: raise SystemExit("run patch_oos.py first (AMCn / BRKFRt missing)")
# rewire: the OOS input of the BRKFR sum (sumjct F port at (x, y + 2)) becomes DRS
sj = [u for u in us if u.get("defn") == "master:sumjct" and "BRKFRt" in names(xy(u)[0] - 2, xy(u)[1])]
if len(sj) != 1: raise SystemExit(f"{len(sj)} BRKFR sums")
fl = [l for l in LAB.get((xy(sj[0])[0], xy(sj[0])[1] + 2), []) if pv(l)["Name"].get("value") == "OOS"]
if len(fl) != 1: raise SystemExit("OOS label on the BRKFR sum not found")
pv(fl[0])["Name"].set("value", "DRS"); print("BRKFR = limit(BRKFRt + DRS) (was + OOS)")
cmpT = [u for u in us if u.get("defn") == "master:compare"][0]
intT = [u for u in us if u.get("defn") == "master:integral" and pv(u)["Reset"].get("value") == "1" and pv(u)["Mthd"].get("value") == "0"][0]
sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]
muT = [u for u in us if u.get("defn") == "master:mult"][0]; lT = labs[0]
pgT = [u for u in us if u.get("defn") == "master:pgb" and pv(u)["Name"].get("value") == "OOS"][0]
ymax = max(xy(u)[1] for u in us); nid = [1_499_000_000]; x0, y0 = 30, ymax + 14
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
def two_in(tmpl, x, y, i1, i2, o, **kv):                         # sumjct / mult: inputs left (x-2) and bottom (y+2), output x+2
    put(tmpl, x, y, **kv); put(lT, x - 2, y, Name=i1); put(lT, x, y + 2, Name=i2); put(lT, x + 2, y, Name=o)
def cmp(x, y, i, o, X, lo, hi): put(cmpT, x, y, X=X, OL=lo, OH=hi); put(lT, x - 2, y, Name=i); put(lT, x + 2, y, Name=o)
def latch(x, y, i, o, T):                                        # patch_oos latch: integral (reset ZERO) then compare > 0.999
    put(intT, x, y, T=f"{T:g}", Yo="0.0", YHi="1.0", YLo="0.0"); put(lT, x - 2, y, Name=i); put(lT, x + 2, y, Name=o + "i"); put(lT, x, y + 2, Name="ZERO")
    cmp(x + 8, y, o + "i", o, "0.999", "0.0", "1.0")
d1, d2 = f"{a.d1:g}", f"{a.d2:g}"
AIN, AINn = "AMC", "AMCn"
if a.test_hz > 0:                                                # test hook: sawtooth -180 -> 180 deg (a steady slip), its negative
    cT = [u for u in us if u.get("defn") == "master:const"][0]; gT = [u for u in us if u.get("defn") == "master:gain"][0]
    put(cT, x0 - 20, y0, Value=f"{a.test_hz:g}"); put(lT, x0 - 18, y0, Name="DRtf")
    sg = copy.deepcopy(cmpT); nid[0] += 1; sg.set("id", str(nid[0])); sg.set("defn", "master:sig_gen"); sg.set("x", str((x0 - 12) * G)); sg.set("y", str(y0 * G))
    pl = sg.find("paramlist")
    for q in list(pl): pl.remove(q)
    for k, v in (("Name", ""), ("Max", "180.0"), ("Min", "-180.0")): ET.SubElement(pl, "param", name=k, value=v)
    sch.append(sg); put(lT, x0 - 14, y0, Name="DRtf"); put(lT, x0 - 10, y0, Name="AMCt")
    put(gT, x0 - 12, y0 + 6, G="-1.0"); put(lT, x0 - 14, y0 + 6, Name="AMCt"); put(lT, x0 - 10, y0 + 6, Name="AMCtn")
    AIN, AINn = "AMCt", "AMCtn"; print(f"TEST: DRS driven by a {a.test_hz:g} Hz sawtooth (AMCt)")
# |AMC| > d1 -> DRh ; |AMC| < d2 -> DRr
cmp(x0, y0, AIN, "DRhp", d1, "0.0", "1.0"); cmp(x0, y0 + 6, AINn, "DRhn", d1, "0.0", "1.0"); two_in(sjT, x0 + 8, y0, "DRhp", "DRhn", "DRh")
cmp(x0, y0 + 12, AIN, "DRrp", d2, "1.0", "0.0"); cmp(x0, y0 + 18, AINn, "DRrn", d2, "1.0", "0.0"); two_in(muT, x0 + 8, y0 + 12, "DRrp", "DRrn", "DRr")
# stage chain
put(lT, x0 + 14, y0, Name="DRh"); latch(x0 + 18, y0, "DRh", "DS1", 0.01)
two_in(muT, x0 + 34, y0, "DRr", "DS1", "DR1c"); latch(x0 + 40, y0, "DR1c", "DR1", 0.01 if a.beats > 1 else a.tdrs)
last = "DR1"
if a.beats > 1:
    two_in(muT, x0 + 56, y0, "DRh", "DR1", "DS2c"); latch(x0 + 62, y0, "DS2c", "DS2", 0.01)
    two_in(muT, x0 + 78, y0, "DRr", "DS2", "DR2c"); latch(x0 + 84, y0, "DR2c", "DR2", a.tdrs); last = "DR2"
put(sjT, x0 + 100, y0, D="1", F="1"); put(lT, x0 + 98, y0, Name=last); put(lT, x0 + 100, y0 + 2, Name="ZERO"); put(lT, x0 + 102, y0, Name="DRS")
for k, n in enumerate(("DRS", "DS1", "DR1") + (("DS2", "DR2") if a.beats > 1 else ())):
    put(pgT, x0 + 110 + 6 * k, y0 - 6, Name=n); put(lT, x0 + 110 + 6 * k, y0 - 6, Name=n)
print(f"DRS: {a.beats} beat(s): |angle| > {d1} deg then < {d2} deg per beat, final delay {a.tdrs:g} s; blocks at ({x0}, {y0})")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
