r"""Gate the governor input with the release flag L2N (S31 sec 25; same fault class as gate_pss.py, S31 sec 14).

usage: python iberia_eq\pscad\gate_gov.py --pscx C:\PSCAD_work\<case>\v2.pscx [--pscx ...]
Found in PSCAD v5c_q2: at the first time step the speed signal is not yet the machine's, so 1 - w is ~1 and the
governor lag (master:realpole at (48,48), T Tgov, limited at GovLim) starts at its limit (DPGOV +0.054 ... +0.06 pu at
t = 0.01 s on every unit). It then decays with Tgov: CE-East (Tgov 8 s, S 50 GVA) still carried DPGOV 0.0325 pu
= 1.6 GW of mechanical torque at the 5 s release, which drove a 0.17 Hz swing of +-750 MW on the tie; Iberian units
(Tgov 5 s) carried 0.005 pu. The twin has no such offset (governor input = 1 - w = 0 with the rotor locked).
Fix: the governor gain (44,48) G 'Kgov' -> signal KGOVG = Kgov * L2N, made by a new gain block (G 'Kgov', input L2N)
at (56,104): IN (54,104), OUT (58,104). L2N = 0 before the 5 s release, so DPGOV stays exactly 0 until release.
Applies to SyncUnit and PumpUnit definitions whose (44,48) gain has G 'Kgov'. Refuses to apply twice.
"""
import argparse, copy
import xml.etree.ElementTree as ET
from pathlib import Path

G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", action="append", required=True); a = ap.parse_args()
for f in a.pscx:
    root = ET.parse(f).getroot(); defs = root.find("definitions")
    for d in defs:
        if d.get("name") not in ("SyncUnit", "PumpUnit"): continue
        sch = d.find("schematic"); us = sch.findall("User")
        at = lambda x, y, dn: [u for u in us if u.get("defn") == dn and int(u.get("x")) // G == x and int(u.get("y")) // G == y]
        gn = at(44, 48, "master:gain")
        if len(gn) != 1: print(f"{f} {d.get('name')}: no governor gain at (44,48), skipped"); continue
        gp = [q for q in gn[0].iter("param") if q.get("name") == "G"][0]
        if gp.get("value") == "KGOVG": raise SystemExit(f"{f} {d.get('name')}: already gated")
        if gp.get("value") != "Kgov": raise SystemExit(f"{f} {d.get('name')}: governor gain G is {gp.get('value')}")
        lab = [u for u in us if u.get("defn") == "master:datalabel"][0]
        base = 1_395_000_000 + len(us)
        ng = copy.deepcopy(gn[0]); ng.set("id", str(base)); ng.set("x", str(56 * G)); ng.set("y", str(104 * G)); sch.append(ng)
        for k, (x, y, n) in enumerate(((54, 104, "L2N"), (58, 104, "KGOVG"))):
            l = copy.deepcopy(lab); l.set("id", str(base + 1 + k)); l.set("x", str(x * G)); l.set("y", str(y * G))
            [q for q in l.iter("param") if q.get("name") == "Name"][0].set("value", n); sch.append(l)
        gp.set("value", "KGOVG")
        print(f"{f} {d.get('name')}: governor gain = KGOVG = Kgov * L2N")
    Path(f).write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8")
