r"""Short-circuit ratio of every RES plant of a network case (P11 check, paper session 2026-12-25): SCR = S_sc(bus, inverters excluded) / plant rating.

usage: SC_ALL=1 python iberia_eq/pp_v2.py --quick --kres 0 > sc_all.txt ; python iberia_eq/pscad/mitigation/gfm/plant_scr.py <case>\v2.pscx sc_all.txt
S_sc per bus from pp_v2 sc_report (IEC 60909 max, RES k = 0). The pp_v2 reduced network differs from [FR] Table 4-26 by -27 % (BAD) to +122 % (NW),
so the table value is used where it is lower (conservative). Plants: Sbase and the bus of the AC port label in Main. Also: SCR on the total RES rating per bus."""
import re, sys, collections
import xml.etree.ElementTree as ET
pscx, sct = sys.argv[1:3]
SSC = {m.group(1): float(m.group(2)) for m in re.finditer(r"SC_ALL (\S+(?: \S+)*?) \S+ (\d+)\s*$", open(sct).read(), re.M)}
T426 = {"MAD": 10555, "VAL": 11167, "N": 10158, "CAT": 9967, "NW": 9665, "WAN": 12271, "BAD": 8386}
root = ET.parse(pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}; U = [u for u in main if u.tag == "User" and u.get("x")]
lab = {(int(u.get("x")), int(u.get("y"))): pv(u).get("Name") for u in U if u.get("defn") == "master:nodelabel"}
W = [w for w in main if w.tag == "Wire"]
def ends(w):
    x0, y0 = int(w.get("x")), int(w.get("y")); vs = [(x0 + int(v.get("x")), y0 + int(v.get("y"))) for v in w.iter("vertex")]; return vs
BUS = [(pv(w).get("Name"), ends(w)) for w in W if w.get("classid") == "Bus"]; WR = [ends(w) for w in W if w.get("classid") != "Bus"]
def on_bus(p):
    for n, vs in BUS:
        for a_, b_ in zip(vs, vs[1:]):
            if min(a_[0], b_[0]) <= p[0] <= max(a_[0], b_[0]) and min(a_[1], b_[1]) <= p[1] <= max(a_[1], b_[1]) and (a_[0] == b_[0] == p[0] or a_[1] == b_[1] == p[1]): return n
def find_bus(p, seen=None, depth=0):                                          # follow wires from a port to a named bus or node label
    seen = seen or set(); seen.add(p)
    if p in lab: return lab[p]
    n = on_bus(p)
    if n: return n
    if depth > 6: return None
    for vs in WR:
        if p in (vs[0], vs[-1]):
            q = vs[-1] if p == vs[0] else vs[0]
            if q not in seen:
                r = find_bus(q, seen, depth + 1)
                if r: return r
    return None
rows, tot = [], collections.defaultdict(float)
for u in U:
    if u.get("defn") == "v2:RES_Plant":
        x, y = int(u.get("x")), int(u.get("y")); bus = (find_bus((x + 54, y - 36)) or "?").replace("B_", "").replace("_", "-"); sb = float(pv(u)["Sbase"]); rows.append((bus, sb)); tot[bus] += sb
print(f"{'bus':8s} {'Sbase':>8s} {'Ssc model':>9s} {'Ssc used':>9s} {'SCR own':>8s} {'SCR bus total':>13s}")
low = []
for bus, sb in sorted(rows):
    s_m = SSC.get(bus); base = bus.replace("-TS", ""); s_u = min(x for x in (s_m, T426.get(base) if bus == base else None) if x) if s_m else None
    if s_u is None: print(f"{bus:8s} {sb:8.1f}   no S_sc for this bus"); continue
    r1, r2 = s_u / sb, s_u / tot[bus]; low += [(bus, sb, r1, r2)] if min(r1, r2) < 3 else []
    print(f"{bus:8s} {sb:8.1f} {s_m:9.0f} {s_u:9.0f} {r1:8.1f} {r2:13.1f}")
print("below 3:", low if low else "none")
