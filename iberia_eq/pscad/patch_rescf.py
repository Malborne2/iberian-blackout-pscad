r"""A tripped RES plant takes its filter capacitor with it (RUNLOG S32 sec 22, agent claude-mac; fix 2 of the post-r 80 analysis).

usage: python iberia_eq/pscad/patch_rescf.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--floor 0.01] [--dry]
Why: in the RES_Plant definition the filter is three master:rtcbranch (Rf + C per phase to ground, C = the imported
parameter Cf, ~0.059 pu of Sbase at 1 pu). On TRIP the converter current goes to zero but the branches stay, so a tripped
plant changes from absorbing (Kpf -0.15) to injecting ~0.06-0.07 pu capacitive Mvar at 1.0-1.1 pu. A real inverter's
LCL filter sits behind its AC contactor and leaves with it [inf, physical].
Edit (RES_Plant definition only, every instance):  CfX = Cf x (1 - (1 - floor) x TRIP), and the three rtcbranch C = CfX.
  With TRIP = 0 CfX = Cf exactly, so the case is unchanged until a plant trips. floor keeps the branch finite (default 1 %).
Size (slip_centre_op.py --lf2 --xd 0.6 on v18g2c_cmA3c, key rres=0): 400 kV island 0-3 kV lower at r 81.7-82.3 (11 of 21
plants tripped there), against 20-37 kV for the DSO-shunt shedding (patch_dsoshed.py). Small alone; cheap to add to a cold
chain that is rebuilt anyway. No new electrical node; a new cold stage A is needed (build_rt.py).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--floor", type=float, default=0.01)
ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); d = [x for x in root.iter("Definition") if x.get("name") == "RES_Plant"][0]; sch = d.find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
br = [u for u in us if u.get("defn") == "master:rtcbranch" and pv(u).get("C") is not None and pv(u)["C"].get("value") == "Cf"]
if any(u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == "CfX" for u in us): raise SystemExit("already patched (CfX label exists)")
if len(br) != 3: raise SystemExit(f"expected 3 filter rtcbranch with C = Cf, found {len(br)}")
T = lambda df: [u for u in us if u.get("defn") == df][0]
lT, gT, cT, mT = T("master:datalabel"), T("master:gain"), T("master:const"), T("master:mult")
sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]
x0 = min(int(u.get("x")) for u in us) // G + 4; y0 = max(int(u.get("y")) for u in us) // G + 6   # strip below the content
nid = [1_520_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    for w in list(e):
        if w.tag == "wire": e.remove(w)
    sch.append(e); return e
# geometry as the existing blocks: label at -2 / +2 grid of a gain; sumjct / mult inputs at (-2, 0) and (0, +2), output (+2, 0)
put(lT, x0, y0, Name="TRIP"); put(gT, x0 + 2, y0, G=f"{-(1 - a.floor):.6g}"); put(lT, x0 + 4, y0, Name="CfT")
put(cT, x0 + 2, y0 + 4, Value="1.0"); put(lT, x0 + 4, y0 + 4, Name="CfO")
put(lT, x0 + 8, y0, Name="CfT"); put(sjT, x0 + 10, y0, D="1", F="1"); put(lT, x0 + 10, y0 + 2, Name="CfO"); put(lT, x0 + 12, y0, Name="CfK")
put(lT, x0 + 16, y0, Name="Cf"); put(mT, x0 + 18, y0); put(lT, x0 + 18, y0 + 2, Name="CfK"); put(lT, x0 + 20, y0, Name="CfX")
for u in br: pv(u)["C"].set("value", "CfX")
print(f"RES_Plant: 3 filter branches C = CfX = Cf x (1 - {1 - a.floor:g} TRIP); blocks at grid ({x0}, {y0})")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
