r"""Cold-build part of the delayed Part II measures (P2Bd1 / P2Bd2 reactors, P6aBd1 HVDC Q): one latched voltage timer per zone (RUNLOG S36 sec 33).

usage: python iberia_eq/pscad/patch_delay_shunt.py --pscx <case>\v2.pscx [--at 150,270] [--dry]
Why a cold build: a delay needs storage (an integral per zone), and new storage voids the r 76 snapshot. Built once with everything OFF, the
chain's own r 76 snapshot then serves every delay and size: thresholds, delay and ratings are set at stage C (patch_delay_apply.py).
Edit (Main canvas, controls only, no electrical node, no change to any existing block):
  per zone meter m (VF_<m> label): DA_<m> = (VF_<m> > DV_<m>) [compare]; DI_<m> = integral of
  DU_<m> = DA_<m> - 50 (1 - DA_<m>) (1 - DS_<m>) DI_<m>: it counts the time above the threshold and resets (time constant 20 ms) when the voltage
  falls below it, until the switch has closed; DS_<m> = (DI_<m> > DT) [compare], then latched (the reset term is 0 once DS = 1). So DT is a
  continuous time above the level, as a relay delay (paper session, 2026-12-25). master:const DV_<m> (default 9.0 pu = never) and DT (default 1.0E6 s): the case is
  unchanged until stage C sets them (master:const values are compiled per step in MainDyn: LIVE after a snapshot restore, patch_captrip sec 171).
  The labels DS_<m> are read at stage C by the load branches (varrlc0 parameter DSW, patch_delay_apply.py).
Zones: WAN SE GRA BAD CAC SCE MAD CYL NW N ARA CAT VAL PT_N PT_S (the meters of the 17 load buses; CAR -> WAN, CATm / CATs -> CAT).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ZONES = ("WAN", "SE", "GRA", "BAD", "CAC", "SCE", "MAD", "CYL", "NW", "N", "ARA", "CAT", "VAL", "PT_N", "PT_S")
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--at", default="150,270"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = [u for u in sch.findall("User") if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
lab = lambda u: pv(u)["Name"].get("value") if u.get("defn") == "master:datalabel" else None
if any(lab(u) == "DT" for u in us): raise SystemExit("already patched (DT exists)")
have = {lab(u) for u in us if lab(u)}
miss = [z for z in ZONES if f"VF_{z}" not in have]
if miss: raise SystemExit(f"no VF label for {miss}")
T = lambda df: [u for u in us if u.get("defn") == df][0]
lT, cT, kT, iT, mT, gT = T("master:datalabel"), T("master:const"), T("master:compare"), T("master:integral"), T("master:mult"), T("master:gain")
sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["D"].get("value") == "1" and pv(u)["F"].get("value") == "1"][0]
if "ONE_" not in have: raise SystemExit("no ONE_ label")
x0, y0 = (int(v) for v in a.at.split(","))
occ = [(int(u.get("x")) // G, int(u.get("y")) // G) for u in us]
if any(x0 - 2 <= x <= x0 + 60 and y0 - 2 <= y <= y0 + 9 * len(ZONES) + 8 for x, y in occ): raise SystemExit(f"block area at grid ({x0}, {y0}) is not empty")
nid = [1_720_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    for w in list(e):
        if w.tag == "wire": e.remove(w)
    sch.append(e); return e
put(cT, x0, y0, Name="DT", Value="1.0E6"); put(lT, x0 + 2, y0, Name="DT")
for r_, z in enumerate(ZONES):
    y = y0 + 5 + 9 * r_; x = x0
    put(cT, x, y - 2, Name=f"DV_{z}", Value="9.0"); put(lT, x + 2, y - 2, Name=f"DV_{z}")
    put(lT, x, y, Name=f"VF_{z}"); put(kT, x + 2, y, X=f"DV_{z}", OH="1.0", OL="0.0"); put(lT, x + 4, y, Name=f"DA_{z}")
    # reset term: DN = ONE_ - DA, DM = ONE_ - DS, DP = DN x DM, DQ = DP x DI, DR50 = 50 DQ, DU = DA - DR50
    put(lT, x + 22, y, Name="ONE_"); put(sjT, x + 24, y, F="-1"); put(lT, x + 24, y + 2, Name=f"DA_{z}"); put(lT, x + 26, y, Name=f"DN_{z}")
    put(lT, x + 29, y, Name="ONE_"); put(sjT, x + 31, y, F="-1"); put(lT, x + 31, y + 2, Name=f"DS_{z}"); put(lT, x + 33, y, Name=f"DM_{z}")
    put(lT, x + 36, y, Name=f"DN_{z}"); put(mT, x + 38, y); put(lT, x + 38, y + 2, Name=f"DM_{z}"); put(lT, x + 40, y, Name=f"DP_{z}")
    put(lT, x + 22, y + 4, Name=f"DP_{z}"); put(mT, x + 24, y + 4); put(lT, x + 24, y + 6, Name=f"DI_{z}"); put(lT, x + 26, y + 4, Name=f"DQ_{z}")
    put(lT, x + 29, y + 4, Name=f"DQ_{z}"); put(gT, x + 31, y + 4, G="50.0"); put(lT, x + 33, y + 4, Name=f"DW_{z}")
    put(lT, x + 36, y + 4, Name=f"DA_{z}"); put(sjT, x + 38, y + 4, F="-1"); put(lT, x + 38, y + 6, Name=f"DW_{z}"); put(lT, x + 40, y + 4, Name=f"DU_{z}")
    put(lT, x + 7, y, Name=f"DU_{z}"); put(iT, x + 9, y, T="1.0", YHi="1.0e6", YLo="0.0", Yo="0.0", Reset="0"); put(lT, x + 11, y, Name=f"DI_{z}")
    put(lT, x + 14, y, Name=f"DI_{z}"); put(kT, x + 16, y, X="DT", OH="1.0", OL="0.0"); put(lT, x + 18, y, Name=f"DS_{z}")
print(f"delay timers on {len(ZONES)} zones at grid ({x0}, {y0}); DT 1.0E6 s and DV_<zone> 9.0 pu (off)")
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
