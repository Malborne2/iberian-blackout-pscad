r"""Graded RES trip stages (RUNLOG S34 sec 158, owner: the zone-aggregate losses should ramp like the report's Fig 3-7a).

usage: python iberia_eq/pscad/patch_gradestage.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--dry]
Why: each RES_Plant OV stage k drops its whole share at once (STGk = Sharek x STGUk, STGUk = 1 - latched trip). A zone
aggregate stands for hundreds of plants whose delays differ, so its loss should spread in time. The patch puts a
master:ratelimit on STGUk: the in-service fraction of stage k falls at most at Drk per second after the stage trips, i.e.
the stage's plants trip uniformly over [Tt_k, Tt_k + 1/Drk] [inf, physical]. Restoration (rise) is unlimited.
Edit (RES_Plant definition only; controls, no electrical node, no new page):
  - the three producer datalabels STGU1/2/3 renamed STGU1R/2R/3R; ratelimit STGUkR -> STGUk (IR 1e6, DR = Drk);
  - new parameters Dr1, Dr2, Dr3 (1/s, default 1e6 = instant: the case is unchanged until set), published by master:import;
  - every RES_Plant instance in Main gets Dr1-3 = 1e6.
The storage layout changes: old snapshots are invalid; a new cold chain is needed (build_rt.py, then stage_variant sets Drk).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); d = [x for x in root.iter("Definition") if x.get("name") == "RES_Plant"][0]; sch = d.find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
lab = lambda u: u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value")
if any(lab(u) == "STGU1R" for u in us): raise SystemExit("already patched (STGU1R exists)")
lT = [u for u in us if u.get("defn") == "master:datalabel"][0]; iT = [u for u in us if u.get("defn") == "master:import"][0]
xmin = min(int(u.get("x")) for u in us)
for k in (1, 2, 3):
    ls = [u for u in us if lab(u) == f"STGU{k}"]
    prod = [u for u in ls if int(u.get("x")) == min(int(v.get("x")) for v in ls)]
    if len(ls) != 2 or len(prod) != 1: raise SystemExit(f"STGU{k}: expected one producer and one consumer label, found {len(ls)}")
    pv(prod[0])["Name"].set("value", f"STGU{k}R")
x0 = xmin // G + 4; y0 = max(int(u.get("y")) for u in us) // G + 6; nid = [1_580_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k_, v in kv.items(): q[k_].set("value", str(v))
    for w in list(e):
        if w.tag == "wire": e.remove(w)
    sch.append(e); return e
def ratelimit(x, y, dr):
    nid[0] += 1
    e = ET.fromstring(f'<User classid="UserCmp" id="{nid[0]}" name="master:ratelimit" x="{x * G}" y="{y * G}" w="72" h="36" z="-1" '
                      f'orient="0" defn="master:ratelimit" link="-1" disable="false"><paramlist name="" link="-1" crc="0">'
                      f'<param name="Name" value="" /><param name="IR" value="1e6" /><param name="DR" value="{dr}" />'
                      f'<param name="COM" value="graded stage (S34 sec 158)" /><param name="Dim" value="1" /></paramlist></User>')
    sch.append(e)
for k in (1, 2, 3):
    xb = x0 + 12 * (k - 1)
    put(lT, xb, y0, Name=f"STGU{k}R"); ratelimit(xb + 2, y0, f"Dr{k}"); put(lT, xb + 4, y0, Name=f"STGU{k}")
    put(iT, xb, y0 + 4, Name=f"Dr{k}")
form = d.find("form"); sh = [p for p in form.iter("parameter") if p.get("name") == "Share1"][0]
cat = [c for c in form.iter("category") if sh in list(c)][0]
for k in (1, 2, 3):
    p = copy.deepcopy(sh); p.set("name", f"Dr{k}"); p.set("desc", f"Graded stage {k}: max fall rate of the in-service share (1/s; 1e6 = instant)")
    p.set("unit", "1/s"); p.find("value").text = "1e6"; cat.append(p)
n = 0
for dd in root.iter("Definition"):
    if dd.get("name") != "Main": continue
    for u in dd.find("schematic").findall("User"):
        if u.get("defn", "").endswith(":RES_Plant"):
            pl = u.find("paramlist")
            for k in (1, 2, 3):
                if pl.find(f"param[@name='Dr{k}']") is None: ET.SubElement(pl, "param", name=f"Dr{k}", value="1e6")
            n += 1
print(f"RES_Plant: STGU1-3 through ratelimit (DR = Dr1-3), blocks at grid ({x0}, {y0}); {n} instances given Dr1-3 = 1e6")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
tree.write(a.pscx, encoding="utf-8", xml_declaration=False); print("written", a.pscx)
