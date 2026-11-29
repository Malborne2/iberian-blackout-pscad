r"""Fix of the PSS input of add_pss.py (S31 sec 14): feed the washout from the speed DEVIATION, not from the speed.

usage: python iberia_eq\pscad\fix_pss_input.py --pscx C:\PSCAD_work\<case>\v2.pscx [--pscx ...]
Fault found in PSCAD v5a: the washout lag (master:realpole) starts from 0, not from its t = 0 input, so with
u = Wspd / 314.159 = 1 the washout output starts at 1 and decays with Tw = 10 s; Kpss * 1 saturates the PSS at +0.1 pu
from t = 0.01 s, and all PSS units run with VREF + 0.1 (400 kV buses at 1.2-1.28 pu after the 2 s hand-over).
Fix: u = -(1 - w), with 1 - w taken from the governor's sumjct output at (42, 48) (label PSE placed on that port), and
the input gain (68, 70) G 1/314.159 -> -1. u is exactly 0 in the source and locked stages, so the washout starts at 0
whatever the realpole initialisation; after release it is the same signal (w - 1) as in the RMS twin.
Applies to the SyncUnit and PumpUnit definitions that carry the add_pss.py chain. Refuses to apply twice.
"""
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", action="append", required=True); a = ap.parse_args()
for f in a.pscx:
    root = ET.parse(f).getroot()
    for d in root.find("definitions"):
        if d.get("name") not in ("SyncUnit", "PumpUnit"): continue
        sch = d.find("schematic"); us = sch.findall("User")
        at = lambda x, y, defn: [u for u in us if u.get("defn") == defn and int(u.get("x")) // G == x and int(u.get("y")) // G == y]
        lab = at(66, 70, "master:datalabel"); gain = at(68, 70, "master:gain")
        if len(lab) != 1 or len(gain) != 1: print(f"{f} {d.get('name')}: no add_pss chain, skipped"); continue
        nm = [q for q in lab[0].iter("param") if q.get("name") == "Name"][0]
        if nm.get("value") == "PSE": raise SystemExit(f"{f} {d.get('name')}: already fixed")
        if nm.get("value") != "Wspd": raise SystemExit(f"{f} {d.get('name')}: input label is {nm.get('value')}")
        gs = [at(36, 48, "master:gain"), at(40, 48, "master:sumjct"), at(44, 48, "master:gain")]
        if not all(len(x) == 1 for x in gs): raise SystemExit(f"{f} {d.get('name')}: governor error junction not found at (40,48)")
        nm.set("value", "PSE")
        [q for q in gain[0].iter("param") if q.get("name") == "G"][0].set("value", "-1")
        new = ET.fromstring(ET.tostring(lab[0])); new.set("id", str(1_393_000_000 + len(us))); new.set("x", str(42 * G)); new.set("y", str(48 * G))
        sch.append(new)
        print(f"{f} {d.get('name')}: PSS input = -(1 - w) from (42,48)")
    Path(f).write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8")
