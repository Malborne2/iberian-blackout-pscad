r"""Copy a built v2 case and change a block parameter inside a module DEFINITION (S30 sec 32, ripple test).

usage: python iberia_eq\pscad\make_def_variant.py --src C:\PSCAD_work\v4b --dst C:\PSCAD_work\rp_pod0 \
           RES_Plant:master:gain@26,336:G=0.4:0.0 [RES_Plant:master:pi_ctlr@32,10:GP=0.45:0.225 ...]
  DEFN:BLOCKDEFN@X,Y:PARAM=OLD:NEW   the block of type BLOCKDEFN at grid position (X, Y) of definition DEFN (positions as
                                     printed by iberia_eq/rms/dump_defn.py); its PARAM must hold OLD (checked) and gets NEW.
make_v2_variant.py changes instance parameters only; definition blocks (fixed gains inside RES_Plant) need this.
The copy's other files are not copied: run_v2.py builds into the --dst folder (own build folder, AGENTS.md sec 2).
"""
import argparse, os, re
import xml.etree.ElementTree as ET

ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--dst", required=True)
ap.add_argument("sets", nargs="+"); a = ap.parse_args()
txt = open(os.path.join(a.src, "v2.pscx"), encoding="utf-8").read()
root = ET.fromstring(txt)
for st in a.sets:
    m = re.match(r"(\w+):([\w:\-]+)@(\d+),(\d+):(\w+)=([^:]+):(.+)$", st)
    if not m: raise SystemExit(f"bad spec {st}")
    dn, bd, x, y, pn, old, new = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5), m.group(6), m.group(7)
    d = [e for e in root.iter("Definition") if e.get("name") == dn]
    if len(d) != 1: raise SystemExit(f"definition {dn}: {len(d)} found")
    hit = [c for c in d[0].find("schematic") if c.tag == "User" and c.get("defn") == bd
           and int(c.get("x")) // 18 == x and int(c.get("y")) // 18 == y]
    if len(hit) != 1: raise SystemExit(f"{st}: {len(hit)} blocks found")
    p = [q for q in hit[0].iter("param") if q.get("name") == pn]
    if len(p) != 1 or p[0].get("value") != old: raise SystemExit(f"{st}: value is {p[0].get('value') if p else None}, expected {old}")
    # textual replacement of this block's param only (keeps the file byte-identical elsewhere): locate by the block id
    bid = hit[0].get("id"); i0 = txt.index(f'id="{bid}"'); i1 = txt.index("</User>", i0)
    seg = txt[i0:i1]; seg2, n = re.subn(rf'(<param name="{pn}" value="){re.escape(old)}(")', rf"\g<1>{new}\g<2>", seg)
    if n != 1: raise SystemExit(f"{st}: textual replace hit {n}")
    txt = txt[:i0] + seg2 + txt[i1:]; print(f"{dn} {bd} ({x},{y}) {pn}: {old} -> {new}")
os.makedirs(a.dst, exist_ok=True)
open(os.path.join(a.dst, "v2.pscx"), "w", encoding="utf-8").write(txt); print("written", os.path.join(a.dst, "v2.pscx"))
