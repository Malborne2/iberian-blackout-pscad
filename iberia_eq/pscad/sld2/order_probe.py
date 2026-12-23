r"""Build-only experiments on PSCAD's node numbering (claude-sld, S36 speed diagnosis): rewrite the Main page of a case with its
Bus wires moved to the start or the end of the XML (or users sorted by a key), so the effect on Main.dta numbering can be seen.
usage: python order_probe.py <in.pscx> <out.pscx> <mode: bus_first | bus_last | users_by_y>"""
import sys, re
T = open(sys.argv[1], encoding="utf-8").read(); mode = sys.argv[3]
a = T.find('<Definition classid="UserCmpDefn" name="Main"'); b = T.find("</Definition>", a); d = T[a:b]
s0 = d.find("</paramlist>", d.find("<schematic")) + len("</paramlist>"); s1 = d.rfind("</schematic>")
items = re.findall(r'<User [^>]*>.*?</User>|<User [^>]*/>|<Wire [^>]*>.*?</Wire>', d[s0:s1], re.S)
assert "".join(items).replace(" ", "") .__len__() > 0
bus = [x for x in items if 'classid="Bus"' in x[:60]]; rest = [x for x in items if x not in bus]
if mode == "bus_first": items = bus + rest
elif mode == "bus_last": items = rest + bus
elif mode == "users_by_y": items = sorted(items, key=lambda x: int(re.search(r' y="(-?\d+)"', x).group(1)))
open(sys.argv[2], "w", encoding="utf-8").write(T[:a] + d[:s0] + "".join(items) + d[s1:] + T[b:])
