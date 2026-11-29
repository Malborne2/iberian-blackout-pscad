r"""Gate the PSS input with the release flag L2N (S31 sec 14, second fix of the add_pss.py chain).

usage: python iberia_eq\pscad\gate_pss.py --pscx C:\PSCAD_work\<case>\v2.pscx [--pscx ...]
Found in the compiled SyncUnit.f / PumpUnit.f of v5a: on the first time step the speed signal is not yet the machine's,
so PSE = 1 - w is ~1 for one step; the washout realpole initialises its state from that first input (-1) and, with
Tw = 10 s, holds the PSS output at its +0.1 limit for tens of seconds (DVR = +0.1 on every PSS unit, VREF + 0.1 pu).
Fix: PSEG = PSE * L2N (L2N = 0 before the 5 s rotor release, 1 after; the unit's own release flag), and the PSS input
label (66,70) PSE -> PSEG. The washout then starts from exactly 0 and the PSS acts only after release, as in the RMS
twin (rms_sim.py adds vs only from 5 s). Multiplier at (56,96): IN1 (54,96), IN2 (56,98), OUT (58,96) (layout of the
master:mult in RES_Plant, e.g. (70,182) with IDREF_L / STGSH / IDREF_PP). Applies after fix_pss_input.py; refuses twice.
"""
import argparse, copy
import xml.etree.ElementTree as ET
from pathlib import Path

G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", action="append", required=True); a = ap.parse_args()
for f in a.pscx:
    root = ET.parse(f).getroot(); defs = root.find("definitions")
    res = [d for d in defs if d.get("name") == "RES_Plant"][0]
    mult_t = [u for u in res.find("schematic").findall("User") if u.get("defn") == "master:mult"][0]
    for d in defs:
        if d.get("name") not in ("SyncUnit", "PumpUnit"): continue
        sch = d.find("schematic"); us = sch.findall("User")
        lab = [u for u in us if u.get("defn") == "master:datalabel" and int(u.get("x")) // G == 66 and int(u.get("y")) // G == 70]
        if len(lab) != 1: print(f"{f} {d.get('name')}: no PSS chain, skipped"); continue
        nm = [q for q in lab[0].iter("param") if q.get("name") == "Name"][0]
        if nm.get("value") == "PSEG": raise SystemExit(f"{f} {d.get('name')}: already gated")
        if nm.get("value") != "PSE": raise SystemExit(f"{f} {d.get('name')}: input label is {nm.get('value')} (run fix_pss_input.py first)")
        nm.set("value", "PSEG")
        base = 1_394_000_000 + len(us)
        m = copy.deepcopy(mult_t); m.set("id", str(base)); m.set("x", str(56 * G)); m.set("y", str(96 * G)); sch.append(m)
        for k, (x, y, n) in enumerate(((54, 96, "PSE"), (56, 98, "L2N"), (58, 96, "PSEG"))):
            l = copy.deepcopy(lab[0]); l.set("id", str(base + 1 + k)); l.set("x", str(x * G)); l.set("y", str(y * G))
            [q for q in l.iter("param") if q.get("name") == "Name"][0].set("value", n); sch.append(l)
        print(f"{f} {d.get('name')}: PSS input gated, PSEG = PSE * L2N")
    Path(f).write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8")
