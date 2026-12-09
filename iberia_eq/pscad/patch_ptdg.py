r"""Portuguese distributed-generation loss as a load step on the Portuguese load factor (RUNLOG S34 sec 10, agent claude-main).

usage: python iberia_eq/pscad/patch_ptdg.py --pscx C:\PSCAD_work\<case>\v2.pscx --mw 1073 --t 93.0 [--load 5865] [--dry]
[FR] Table 3-1 event 25: "Generation loss, distributed generation on DSO side (estimate)", 1,073 MW, PT, 12:33:21.000 (r 81.000,
t = 12 + r = 93.0 s in the replay). The model nets Portuguese DG into the PT zone loads; their admittance is divided by M_PT
(build_v2 LFDD: M_PT = 1 - sum of shed fractions of LOAD_PT 5,865 MW; DSO generation lost on frequency enters as a negative
fraction, Table 3-4). Same convention here: M_PT gets + mw / load from t on.
Patch: M_PTx (the LFDD sum) -> sumjct with the step -> M_PTy -> the existing hard limiter (input label renamed M_PTx -> M_PTy).
Step: compare (TR > t) -> gain mw / load. Needs a new cold stage A (structure).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mw", type=float, default=1073.0)
ap.add_argument("--t", type=float, default=93.0); ap.add_argument("--load", type=float, default=5865.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot()
sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
val = lambda u, k: pv(u)[k].get("value") if k in pv(u) else None
lab = {}
for u in us:
    if u.get("defn") == "master:datalabel": lab.setdefault((int(u.get("x")), int(u.get("y"))), []).append(u)
if any(val(u, "Name") == "M_PTy" for v in lab.values() for u in v): raise SystemExit("already patched (M_PTy exists)")
hl = [u for u in us if u.get("defn") == "master:hardlimit" and any(val(d, "Name") == "M_PT" for d in lab.get((int(u.get("x")) + 36, int(u.get("y"))), []))]
if len(hl) != 1: raise SystemExit(f"{len(hl)} M_PT limiters")
hin = [d for d in lab[(int(hl[0].get("x")) - 36, int(hl[0].get("y")))] if val(d, "Name") == "M_PTx"]
if len(hin) != 1: raise SystemExit("M_PT limiter input label M_PTx not found")
T = lambda df: [u for u in us if u.get("defn") == df][0]
lT, gT, cT, sT = T("master:datalabel"), T("master:gain"), T("master:compare"), T("master:sumjct")
cmp_tr = [u for u in us if u.get("defn") == "master:compare" and any(val(d, "Name") == "TR" for d in lab.get((int(u.get("x")) - 36, int(u.get("y"))), []))]
if not cmp_tr: raise SystemExit("no compare driven by TR to copy (tstep pattern)")
cT = cmp_tr[0]                                                   # a tstep compare: input TR, X = time, OL 0 / OH 1
XS = [int(u.get("x")) // G for u in us]; YS = [int(u.get("y")) // G for u in us]
occ = set()                                                      # free rectangle inside the drawn area (patch_loadlv.py method)
def mark(x, y, m=3):
    for dx in range(-m, m + 1):
        for dy in range(-m, m + 1): occ.add((x + dx, y + dy))
for u in sch.iter():
    if u.get("x") is None or u.get("y") is None: continue
    bx, by = int(u.get("x")) // G, int(u.get("y")) // G; mark(bx, by)
    vs = [(bx + int(v.get("x")) // G, by + int(v.get("y")) // G) for v in u.iter("vertex")]
    for (ax, ay), (cx, cy) in zip(vs, vs[1:]):
        n_ = max(abs(cx - ax), abs(cy - ay), 1)
        for t in range(n_ + 1): mark(round(ax + t / n_ * (cx - ax)), round(ay + t / n_ * (cy - ay)), 1)
BW, BH = 24, 8
free = lambda x, y: all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit("no free rectangle")
x0, y0 = spot
nid = [1_590_000_000]
def put(tmpl, gx, gy, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(gx * G)); e.set("y", str(gy * G)); q = pv(e)
    for k, v in kv.items():
        if k in q: q[k].set("value", str(v))
    sch.append(e); return e
sx, sy = int(sT.get("x")), int(sT.get("y"))                      # sumjct port offsets from an existing one: D (x-2), F (y+2), OUT (x+2)
put(lT, x0, y0, Name="TR"); put(cT, x0 + 2, y0, X=f"{a.t:.3f}", OL="0.0", OH="1.0"); put(lT, x0 + 4, y0, Name="PTDGs")
put(lT, x0 + 6, y0, Name="PTDGs"); put(gT, x0 + 8, y0, G=f"{a.mw / a.load:.6g}"); put(lT, x0 + 10, y0, Name="PTDGg")
put(lT, x0 + 12, y0, Name="M_PTx"); put(sT, x0 + 14, y0, D="1", F="1")   # choice params take the index (skill P3): 1 = ADD; put(lT, x0 + 14, y0 + 2, Name="PTDGg"); put(lT, x0 + 16, y0, Name="M_PTy")
pv(hin[0])["Name"].set("value", "M_PTy")
print(f"PT DG step: +{a.mw:g} MW / {a.load:g} = +{a.mw / a.load:.4f} on M_PT from t {a.t:.3f} s; limiter input M_PTx -> M_PTy; blocks at grid ({x0}, {y0})")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
