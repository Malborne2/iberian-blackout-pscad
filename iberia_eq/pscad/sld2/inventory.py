"""Inventory of a v2 case (claude-sld, S36): components per definition and canvas, wires, labels, extents.
usage: python inventory.py <case.pscx>"""
import sys, collections, xml.etree.ElementTree as ET
r = ET.parse(sys.argv[1]).getroot()
for d in r.iter("Definition"):
    s = d.find("schematic")
    if s is None: continue
    c = collections.Counter(u.get("defn") or u.get("classid") for u in s)
    xs = [int(u.get("x")) for u in s if u.get("x")]; ys = [int(u.get("y")) for u in s if u.get("y")]
    print(f"== {d.get('name')}: {len(s)} items, x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)}")
    for k, v in c.most_common(): print(f"   {v:5d} {k}")
