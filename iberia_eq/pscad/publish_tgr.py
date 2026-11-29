r"""Publish the AC1C lead-lag TB_1 / TC_1 as ExTB / ExTC in SyncUnit and PumpUnit (S31 sec 29: transient gain reduction).

usage: python iberia_eq\pscad\publish_tgr.py --pscx C:\PSCAD_work\<case>\v2.pscx [--pscx ...]
The excac_2016_2 (TYPE 1 = AC1C) of the definitions has TB_1 = TC_1 = 0.0 (no lead-lag). Published with default 0.0 = old
behaviour; set per instance (apply_design_pscad.py: TB -> ExTB, TC -> ExTC). TGR (TC 1, TB 10) keeps the AVR's
steady-state gain KA and cuts its transient gain to KA TC / TB (twin: rms_sim.py state LL, same sec). Same pattern as
add_pss.py publish() (ExTA, MTq01); imports at (62, 79 / 81) in SyncUnit, (62, 59 / 61) in PumpUnit. Refuses twice.
"""
import argparse, os, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import add_pss
from add_pss import PARAM_XML, place
add_pss._id[0] = 1_396_000_000            # own id range: add_pss.py used 1_391_000_001.. in the same definitions

ap = argparse.ArgumentParser(); ap.add_argument("--pscx", action="append", required=True); a = ap.parse_args()
for f in a.pscx:
    tree = ET.parse(f); root = tree.getroot()
    for d in root.find("definitions"):
        kind = d.get("name")
        if kind not in ("SyncUnit", "PumpUnit"): continue
        cat = d.find("form").find("category"); sch = d.find("schematic")
        if any(p.get("name") == "ExTB" for p in cat.iter("parameter")): raise SystemExit(f"{f} {kind}: already published")
        T = {u.get("defn"): u for u in sch.findall("User")}
        blk = [u for u in sch.findall("User") if u.get("defn") == "master:excac_2016_2"]
        if len(blk) != 1: raise SystemExit(f"{kind}: {len(blk)} exciters")
        ys = 79 if kind == "SyncUnit" else 59
        for k, (n, ds, pn) in enumerate((("ExTB", "exciter TB_1 lag time constant (s); 0 = no lead-lag", "TB_1"),
                                         ("ExTC", "exciter TC_1 lead time constant (s); TGR: TC 1, TB 10", "TC_1"))):
            q = [q for q in blk[0].find("paramlist").findall("param") if q.get("name") == pn][0]
            if float(q.get("value")) != 0.0: raise SystemExit(f"{kind} {pn} = {q.get('value')}, expected 0")
            cat.append(ET.fromstring(PARAM_XML.format(n=n, d=ds, v="0.0"))); q.set("value", n)
            sch.append(place(T["master:import"], (62, ys + 2 * k), Name=n))
            print(f"{f} {kind}: excac {pn} published as {n} (default 0.0)")
    open(f, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
