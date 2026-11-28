r"""Dump the block list of a module definition in a .pscx (S30 sec 31, RMS model): component, position, non-default params.

usage: python iberia_eq\rms\dump_defn.py <pscx> <definition> [--all]
Used to transcribe SyncUnit / RES_Plant / PumpUnit one to one into the RMS model (iberia_eq/rms/). Wires are listed as
vertex chains so the signal flow can be followed. Output is plain text (redirect to iberia_eq/rms/defn_<name>.txt).
"""
import sys, xml.etree.ElementTree as ET
pscx, name = sys.argv[1], sys.argv[2]
r = ET.parse(pscx).getroot()
d = [x for x in r.iter("Definition") if x.get("name") == name][0]
print("== parameters")
for p in d.iter("parameter"):
    v = p.find("value"); print(f"  {p.get('name'):10s} {v.text if v is not None else '':>12s}  {p.get('desc', '')}")
sch = d.find("schematic")
print("== components (x, y grid)")
for c in sch:
    if c.tag not in ("User", "Wire"): continue
    if c.tag == "Wire":
        vs = [(int(v.get("x")), int(v.get("y"))) for v in c.iter("vertex")]
        x0, y0 = int(c.get("x")), int(c.get("y"))
        print(f"  WIRE {[((x0 + a) // 18, (y0 + b) // 18) for a, b in vs]}")
        continue
    ps = {q.get("name"): q.get("value") for q in c.iter("param")}
    keep = {k: v for k, v in ps.items() if v not in ("", "0", "0.0") or "--all" in sys.argv}
    print(f"  {c.get('defn', c.tag):24s} ({int(c.get('x')) // 18:3d},{int(c.get('y')) // 18:3d}) o{c.get('orient')} {keep}")
