r"""Does PSCAD's node numbering depend on where items sit on the page? (claude-sld, S36-sld sec 13; build-only probe)
usage: python geom_probe.py <in v2.pscx> <out v2.pscx> [--page Main] [--width 14400] [--shift dx,dy] [--manual]
Splits the page into geometric clusters (items joined by touching points: ports, wire vertices, label positions; names are
NOT used) and moves every cluster, unchanged inside, to a new place (shelf packing, reverse order). The XML order of the items, their ids and all
parameters stay as they are, and every name-based connection (node labels, data labels, busbar names) is kept, so the circuit
is the same. Build the result and cmp its Main.dta with the input's build: identical = numbering independent of geometry."""
import sys, os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--page", default="Main")
ap.add_argument("--width", type=int, default=14400)
ap.add_argument("--shift", help="dx,dy: move the whole page by this offset instead of packing clusters")
ap.add_argument("--manual", action="store_true", help="page in manual sequence with its saved z numbers (input saved after a build)"); A = ap.parse_args()
case = X.Case(A.inp); us, ws = case.items(A.page); uf, pl, tc = X.connect(case, us, ws, names=False)
pts = {}
for uid, n, md, p in pl: pts.setdefault(uid, []).append(p)
for u in us:
    pts.setdefault(u["id"], []).append((u["x"], u["y"]))
    for q in pts[u["id"]][1:]: uf.u(q, pts[u["id"]][0])
for w in ws: pts[w["id"]] = list(w["v"])
items = [(u, "u") for u in us] + [(w, "w") for w in ws]
cl = {}
for it, k in items: cl.setdefault(uf.f(pts[it["id"]][0]), []).append(it)
box = {}
for c, its in cl.items():
    P = [p for it in its for p in pts[it["id"]]]
    box[c] = (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))
print(f"{len(cl)} clusters")
a, b, pg = case.page(A.page); new = pg
SH = tuple(int(v) for v in A.shift.split(",")) if A.shift else None
cx, cy, rowh = 360, 360, 0                                  # shelf packing in the clusters' reverse position order
for k, (c, its) in enumerate(sorted(cl.items(), key=lambda t: box[t[0]], reverse=True)):
    w_, h_ = box[c][2] - box[c][0] + 108, box[c][3] - box[c][1] + 108
    if cx + w_ > A.width: cx, cy, rowh = 360, cy + rowh, 0
    dx, dy = SH if SH else ((cx - box[c][0]) // 18 * 18, (cy - box[c][1]) // 18 * 18)
    cx += (w_ // 18 + 1) * 18; rowh = max(rowh, (h_ // 18 + 1) * 18)
    for it in its:
        raw = it["raw"]; h = re.match(r'<(User|Wire) [^>]*>', raw).group(0)
        x, y = int(X.attr(h, "x")), int(X.attr(h, "y"))
        h2 = re.sub(r' x="-?\d+" y="-?\d+"', f' x="{x + dx}" y="{y + dy}"', h, count=1)
        if new.count(raw) != 1: sys.exit(f"item {it['id']} not unique on the page")
        new = new.replace(raw, h2 + raw[len(h):], 1)
T = case.T[:a] + new + case.T[b:]
if A.manual:
    d0 = T.find(f'<Definition classid="UserCmpDefn" name="{A.page}"'); k = T.find('<param name="auto_sequence" value="1" />', d0)
    if k < 0 or k > T.find("<schematic", d0) + 2000: sys.exit("auto_sequence of the page not found")
    T = T[:k] + T[k:].replace('value="1"', 'value="0"', 1)
open(A.out, "w", encoding="utf-8").write(T); print("written", A.out)
