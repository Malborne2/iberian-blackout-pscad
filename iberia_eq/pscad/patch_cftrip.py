r"""A tripped RES_Plant takes its filter capacitor Cf with it (RUNLOG S34c sec 101; build_rt.py --res-cf-trip).

usage: python iberia_eq\pscad\patch_cftrip.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--dry]
Called by build_rt.py --res-cf-trip right after make_replay (in place on the replay copy). Default builds never call it.
Why: the RES_Plant filter is three master:rtcbranch (Rf + C = Cf per phase to ground, I = ICA / ICB / ICC). After a trip
(relay latch -> gate block, or Force / Tforce) the branches stay on the bus: ~0.06-0.07 pu capacitive of the plant rating
(~45 Mvar on the 646 MVA Badajoz plant at 400 kV; S30 sec 25, S34c sec 78 / 99). A real plant's main breaker opens the
whole plant [inf, physical].
Why not patch_rescf.py (S32 sec 22, never built): master:rtcbranch reads R / L / C once, in #BEGIN (E_BRANCH_CFG; its
C field is content_type Constant), so a signal in C cannot follow TRIP.
Edit (RES_Plant definition only, every instance; no new electrical node):
  1 the three filter branches master:rtcbranch -> master:var_impedance (master library 'Variable RLC Series Branch':
    same ports (-18, 0) / (+18, 0), R / L / C content_type Variable, a BREAKER-type branch updated only when a value
    changes), ER 1, EL 0, EC 1, R = Rf, C = CFX, ZeroC = 1 (C = 0 is an open circuit), I = ICA / ICB / ICC kept;
  2 CFU = ONE - TRIP (sumjct), CFX = Cf x CFU (gain G = Cf): C = Cf until the plant trips, then 0 (open).
  TRIP is the plant's exported trip (TRIP0 = relay latch TRIP1 that blocks the gates, OR Force, OR t > Tforce; > 0.5).
  Aggregates (Nsub 3): stages 2 / 3 only scale the current reference while the converter runs (Cf stays in the current
  loop, as before); a stage-1 latch blocks the whole converter (S31 sec 107) and now removes the whole Cf.
Before a trip the branch values equal the old ones (R = Rf, C = Cf); var_impedance's companion model (E_VARIMPBRANCH2)
is not proven bit-identical to rtcbranch's (cf. the varrlc finding of S32 sec 22): a stage-A identity check against the
default build is the first run of a chain with this option.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot()
d = [x for x in root.iter("Definition") if x.get("name") == "RES_Plant"][0]; sch = d.find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
if any(u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "CFX" for u in us): raise SystemExit("already patched (CFX label exists)")
br = [u for u in us if u.get("defn") == "master:rtcbranch" and "C" in pv(u) and pv(u)["C"].get("value") == "Cf"]
if len(br) != 3: raise SystemExit(f"expected 3 filter rtcbranch with C = Cf, found {len(br)}")
for u in br:
    p = {k: q.get("value") for k, q in pv(u).items()}
    assert (p["ER"], p["EL"], p["EC"], p["R"]) == ("1", "0", "1", "Rf") and p["I"] in ("ICA", "ICB", "ICC"), f"filter branch {p}"
labs = {pv(u)["Name"].get("value") for u in us if u.get("defn") == "master:datalabel"}
assert {"TRIP", "ONE"} <= labs, "labels TRIP / ONE not in RES_Plant"
# 1 branch type: rtcbranch -> var_impedance, in place (same ports, same nodes)
for u in br:
    i_name = pv(u)["I"].get("value")
    u.set("name", "master:var_impedance"); u.set("defn", "master:var_impedance")
    pl = u.find("paramlist")
    for q in list(pl): pl.remove(q)
    for k, v in (("Name", ""), ("ER", "1"), ("EL", "0"), ("EC", "1"), ("ZeroC", "1"), ("R", "Rf"), ("L", "0.1"), ("C", "CFX"), ("I", i_name)):
        ET.SubElement(pl, "param", name=k, value=v)
# 2 CFU = ONE - TRIP ; CFX = Cf x CFU   (geometry as the existing blocks: sumjct inputs (-2, 0) [D] and (0, +2) [F], out (+2, 0);
#   gain in (-2, 0), out (+2, 0); labels on the ports)
T = lambda df, **kv: [u for u in us if u.get("defn") == df and all(pv(u)[k].get("value") == v for k, v in kv.items())][0]
lT, gT = T("master:datalabel"), T("master:gain", G="Kmod"); sjT = T("master:sumjct", D="-1", F="1")
x0 = min(int(u.get("x")) for u in us) // G + 4; y0 = max(int(u.get("y")) for u in us) // G + 6     # free strip below the content
nid = [1_530_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
put(lT, x0, y0, Name="TRIP"); put(sjT, x0 + 2, y0, D="-1", F="1"); put(lT, x0 + 2, y0 + 2, Name="ONE"); put(lT, x0 + 4, y0, Name="CFU")
put(lT, x0 + 8, y0, Name="CFU"); put(gT, x0 + 10, y0, G="Cf"); put(lT, x0 + 12, y0, Name="CFX")
print(f"RES_Plant: 3 filter branches rtcbranch -> var_impedance (R Rf, C CFX, ZeroC open); CFX = Cf x (ONE - TRIP) at grid ({x0}, {y0}); "
      "no new electrical node")
if a.dry: print("dry: not written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
