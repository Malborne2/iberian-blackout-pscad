"""Self-test of pscx.py connection rules on a built (known-good) case (claude-sld, S36): every block input must have exactly one
driver, no electrical port may dangle, rotated / mirrored components must touch their nets. usage: python selftest.py <case.pscx> [page]"""
import sys, collections; sys.path.insert(0, __import__("os").path.dirname(__file__)); import pscx as X
c = X.Case(sys.argv[1]); pg = sys.argv[2] if len(sys.argv) > 2 else "Main"; us, ws = c.items(pg); U = {u["id"]: u for u in us}
uf, pl, tc = X.connect(c, us, ws)
LBL = ("master:datalabel", "master:nodelabel", "master:radiolink")
net = collections.defaultdict(list)
for uid, n, md, p in pl: net[uf.f(p)].append((uid, n, md))
und, multi, dang = [], [], []
for k, mem in net.items():
    real = [m for m in mem if U[m[0]]["defn"] not in LBL]
    drv = [m for m in real if m[2] == 2]; ins = [m for m in real if m[2] == 1]; el = [m for m in real if m[2] == 3]
    if ins and not drv: und.append(ins)
    if len(drv) > 1: multi.append(drv)
    if el and len(el) == 1 and len(mem) == 1: dang.append(el)
print(f"{pg}: users {len(us)} wires {len(ws)} ports {len(pl)} nets {len(net)}; T-contacts {len(tc)}")
print("undriven inputs", len(und), [(U[m[0]]["defn"], m[1]) for g in und[:8] for m in g[:1]])
print("multi-driven", len(multi), [[(U[m[0]]["defn"], m[1]) for m in g] for g in multi[:5]])
print("dangling electrical ports", len(dang), [(U[m[0]]["defn"], U[m[0]]["P"].get("Name"), m[1]) for g in dang[:10] for m in g])
lone = [u for u in us if u["orient"] and all(len(net[uf.f(p)]) == 1 for uid, n, md, p in pl if uid == u["id"])]
print("rotated components touching nothing", [(u["defn"], u["orient"]) for u in lone])
print("rotated", collections.Counter((u["defn"], u["orient"]) for u in us if u["orient"]))
print("T-contact sample", tc[:5])
