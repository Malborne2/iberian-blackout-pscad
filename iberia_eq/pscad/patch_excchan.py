r"""Exciter output channels of the synchronous units (RUNLOG S34c sec 101; build_rt.py --exc-chan).

usage: python iberia_eq\pscad\patch_excchan.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx [--dry]
Called by build_rt.py --exc-chan right after make_replay. Default builds never call it. Recording only: no equation changes.
Why: sec 92 / 94 found that EFD0ch is not Efd and the real field voltage (Fortran RT_4, the AC1C output) is not recorded, so
the regulator limits and the excitation run-down could only be emulated offline.
Edit (SyncUnit definition, every instance -> channels 'SyncUnit(k):<name>', unit names via map_instances.py):
  EFD  datalabel on the exciter's EFD output = machine Ef input (canvas (378, 306); was the unnamed wire RT_4) + pgb
  IFD  datalabel on the exciter's IFD input = machine field-current output cfldn (canvas (414, 306); was RT_3) + pgb
  VFE  the AC1C exciter-field-current output (excac_2016_2 text parameter VFE = 'VFE': STORF(THIS+4)) + pgb
  VF   the AC1C rate-feedback output (parameter VF = 'VF': STORF(THIS)) + pgb
The PSCAD AC1C component exposes no VA / VR signal. With VA within VAMIN / VAMAX and no UEL / OEL inside the exciter (both
off here: the UEL acts on DVR), VR = VA and the exciter integrator TE dVE/dt = VR - VFE gives, offline,
  VR = VFE + TE dVE/dt,  VE from EFD = VE FEX(KC IFD / VE)  (TE 0.8, KC 0.2; IEEE 421.5-2016 AC1C).
Budget: 4 channels x 19 SyncUnit instances = 76 more (770 -> 846); the pgb cannot be restricted to G1-G8 inside a module.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot()
su = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0]; sch = su.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
lab = lambda u: pv(u)["Name"].get("value") if "Name" in pv(u) else None
names = {lab(u) for u in us if u.get("defn") == "master:datalabel"}
if "EFD" in names: raise SystemExit("already patched (label EFD exists)")
assert not {"IFD", "VFE", "VF"} & names, "signal names IFD / VFE / VF already used in SyncUnit"
ex = [u for u in us if u.get("defn") == "master:excac_2016_2"]; sm = [u for u in us if u.get("defn") == "master:sync_machine"]
assert len(ex) == 1 and len(sm) == 1, "one exciter and one machine expected"
ex, sm = ex[0], sm[0]; X, Y = int(ex.get("x")), int(ex.get("y")); MX, MY = int(sm.get("x")), int(sm.get("y"))
p = {k: q.get("value") for k, q in pv(ex).items()}
assert p["TYPE"] == "1" and p["VF"] == "" and p["VFE"] == "" and ex.get("orient") == "0" and sm.get("orient") == "0", "exciter AC1C, orient 0, VF / VFE unnamed"
# port geometry (master.pslx): exciter EFD out (-36, +36), IFD in (0, +36); machine efldn in (-36, -72), cfldn out (0, -72)
assert (X - 36, Y + 36) == (MX - 36, MY - 72) and (X, Y + 36) == (MX, MY - 72), "exciter / machine ports do not coincide as expected"
pv(ex)["VF"].set("value", "VF"); pv(ex)["VFE"].set("value", "VFE")
lT = [u for u in us if u.get("defn") == "master:datalabel"][0]
pT = [u for u in us if u.get("defn") == "master:pgb" and lab(u) == "EFD0ch"][0]
nid = [1_404_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x)); e.set("y", str(y))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
put(lT, X - 36, Y + 36, Name="EFD"); put(lT, X, Y + 36, Name="IFD")
x0, y0 = 112, 80                                                  # free rows (grid) below patch_v14 / patch_embof blocks
assert not [u for u in us if 110 <= int(u.get("x")) // G <= 146 and 78 <= int(u.get("y")) // G <= 92], "canvas strip (110-146, 78-92) not free"
for k, n in enumerate(("EFD", "IFD", "VFE", "VF")):              # label + pgb on the same point (as patch_grats' recorder)
    x, y = (x0 + 8 * k) * G, y0 * G
    put(lT, x, y, Name=n); put(pT, x, y, Name=n, enab="1", Max="6.0", Min="-6.0")
print(f"SyncUnit: labels EFD (was RT_4) / IFD (was RT_3) on the exciter-machine ports, exciter outputs VF / VFE named; "
      f"pgb EFD, IFD, VFE, VF (4 channels per instance)")
if a.dry: print("dry: not written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
