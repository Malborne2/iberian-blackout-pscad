r"""Second PSS washout stage (IEEE 421.5 PSS2B-style ramp tracking on the speed input) in the SyncUnit definition (RUNLOG S36 sec 29).

usage: python iberia_eq/pscad/patch_pss2w.py --pscx <case>\v2.pscx --p0 4033.4 --tw2 5
Why: the Moroccan unit's PSS (gain 60, single washout 10 s) turns Morocco's speed fall after the Granada trip into a field cut: Moroccan Q
-218 Mvar at r 58.3 and the Carmona dip (sec 28, dose-response M1-M3). A second washout in series blocks a frequency ramp but passes the
0.2 Hz swing (twin w2a: Tw2 5 s CAR r56-65 rms 2.38 -> 1.90 kV, r65-70 f rms 14.8 -> 6.9 mHz).
Edit (definition SyncUnit; new parameters PSSTw2 [s, default 5] and PW2 [0/1, default 0 = as built]):
  PSY (first washout output) -> realpole T=PSSTw2 -> PSL2;  PSL2 x PW2 -> PSL2G;  PSYW = PSY - PSL2G;  lead-lag 1 now reads PSYW.
  With PW2 = 0 the chain is PSY exactly (the gain is 0): every other unit stays as built. Only the instance with --p0 gets PW2 1.
New storage (one realpole state) and new blocks: the case structure changes, snapshots of other builds do not load (cold stage A).
"""
import argparse, copy, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--p0", type=float, required=True)
ap.add_argument("--tw2", type=float, required=True); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); D = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0]; sch = D.find("schematic")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
if any(u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "PSYW" for u in sch.findall("User")): sys.exit("already patched (label PSYW exists)")
# the lead-lag 1 input label PSY at (1188, 1440) (the first lead-lag sits at (1224, 1440))
ll = [u for u in sch.findall("User") if u.get("defn") == "master:leadlag" and (int(u.get("x")), int(u.get("y"))) == (1224, 1440)]
lab = [u for u in sch.findall("User") if u.get("defn") == "master:datalabel" and (int(u.get("x")), int(u.get("y"))) == (1188, 1440) and pv(u)["Name"].get("value") == "PSY"]
if len(ll) != 1 or len(lab) != 1: sys.exit(f"PSS chain not as expected: lead-lag {len(ll)}, PSY label {len(lab)}")
NEW = {"rp": (1224, 1656), "g": (1224, 1692), "s": (1404, 1656)}
occ = [(int(u.get("x")), int(u.get("y"))) for u in sch.findall("User")]
for x, y in [(1188, 1656), (1224, 1656), (1260, 1656), (1188, 1692), (1224, 1692), (1260, 1692), (1368, 1656), (1404, 1656), (1440, 1656), (1404, 1692)]:
    if any(abs(ox - x) <= 30 and abs(oy - y) <= 12 for ox, oy in occ): sys.exit(f"position {x},{y} is occupied")
nid = [max(int(u.get("id")) for u in root.iter("User") if u.get("id", "").isdigit())]
def clone(defn, x, y, params, src_xy=None):
    src = [u for u in sch.findall("User") if u.get("defn") == defn and (src_xy is None or (int(u.get("x")), int(u.get("y"))) == src_xy)][0]
    u = copy.deepcopy(src); nid[0] += 1; u.set("id", str(nid[0])); u.set("x", str(x)); u.set("y", str(y)); q = pv(u)
    for k, v in params.items():
        if k in q: q[k].set("value", v)
        else: ET.SubElement(u.find("paramlist"), "param", name=k, value=v)
    sch.append(u); return u
def label(x, y, name): clone("master:datalabel", x, y, {"Name": name}, src_xy=(1188, 1440))
clone("master:realpole", *NEW["rp"], {"G": "1", "T": "PSSTw2", "Max": "10", "Min": "-10", "Name": ""}, src_xy=(1224, 1332))
label(1188, 1656, "PSY"); label(1260, 1656, "PSL2")
clone("master:gain", *NEW["g"], {"G": "PW2", "Name": ""}, src_xy=(1224, 1260))
label(1188, 1692, "PSL2"); label(1260, 1692, "PSL2G")
clone("master:sumjct", *NEW["s"], {"D": "1", "F": "-1", "Name": ""}, src_xy=(1404, 1260))
label(1368, 1656, "PSY"); label(1404, 1692, "PSL2G"); label(1440, 1656, "PSYW")
pv(lab[0])["Name"].set("value", "PSYW")
# definition parameters + their publishing imports (column x 2016, free rows checked)
cat = D.find("form/category"); tmpl = [p for p in D.iter("parameter") if p.get("name") == "PSSTw"][0]
for nm, desc, val in (("PSSTw2", "PSS second washout time constant (s), S36 sec 29", f"{a.tw2:g}"), ("PW2", "PSS second washout on (1) / off (0)", "0.0")):
    p = copy.deepcopy(tmpl); p.set("name", nm); p.set("desc", desc); p.find("value").text = val; cat.append(p)
for y, nm in ((1404, "PSSTw2"), (1440, "PW2")):
    if any(abs(ox - 2016) <= 30 and abs(oy - y) <= 12 for ox, oy in occ): sys.exit(f"import position 2016,{y} is occupied")
    clone("master:import", 2016, y, {"Name": nm}, src_xy=None)
# the instance: PW2 1, PSSTw2 tw2
m = [u for u in root.iter("User") if u.get("defn") == "v2:SyncUnit" and any(q.get("name") == "P0" and abs(float(q.get("value")) - a.p0) < 1e-6 for q in u.iter("param"))]
if len(m) != 1: sys.exit(f"{len(m)} units with P0 {a.p0:g}")
pl = m[0].find("paramlist"); q = {x.get("name"): x for x in pl}
for k, v in (("PW2", "1.0"), ("PSSTw2", f"{a.tw2:g}")):
    if k in q: q[k].set("value", v)
    else: ET.SubElement(pl, "param", name=k, value=v)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
print(f"PSS second washout: definition SyncUnit patched (PSY -> PSYW), PW2 1 / PSSTw2 {a.tw2:g} s on the unit P0 {a.p0:g}; written {a.pscx}")
