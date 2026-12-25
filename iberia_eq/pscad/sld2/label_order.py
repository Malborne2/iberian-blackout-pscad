r"""Node numbering through node labels (claude-sld, S36-sld sec 19; build-only probe).
usage: python label_order.py <in v2.pscx> <node order file> <out v2.pscx> [--first N]
EMTDC numbers the nets that a non-measuring node label touches in a later pass than busbar / wire nets (RUNLOG sec 19: one label
on B_NW moved B_NW from node 14 to the end). This writes, at the start of the Main page, one non-measuring node label per net of
the node order file after its first N entries (default 9: GND, NT_1, P_M1-7, which the source numbers first), in that order, each
at a point of its net (a busbar vertex, else a component terminal). Build and compare the numbering (node_order.py)."""
import sys, os, re, argparse, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X, exact_order as E
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("order"); ap.add_argument("out"); ap.add_argument("--first", type=int, default=9); ap.add_argument("--free", action="store_true", help="labels in a free column right of the page (off every busbar), all nets incl. the first N")
A = ap.parse_args()
order = [l.strip() for l in open(A.order) if l.strip()][(1 if A.free else A.first):]
C = X.Case(A.inp); us, ws = C.items("Main"); uf, pl, tc = X.connect(C, us, ws)
si, name, pg = E.page_items(C); byname = {}
for n, nm in name.items(): byname.setdefault(nm, n)
pt = {}
for w in ws:
    if w["kind"] == "Bus": pt.setdefault(uf.f(w["v"][0]), w["v"][0])
for uid, pn, md, p in pl:
    if md == 3: pt.setdefault(uf.f(p), p)
FX = (max([u["x"] for u in us] + [q[0] for w in ws for q in w["v"]]) // 18 + 20) * 18; FY0 = 360
tmpl = next(u["raw"] for u in us if u["defn"] == "master:nodelabel" and u["P"].get("MeasV") == "0")
ids = set(re.findall(r' id="(\d+)"', C.T)); rnd = random.Random(20261225); new = []
for nm in order:
    n = byname.get(nm)
    if n is None or n not in pt: print("no point for", nm); continue
    while True:
        i = str(rnd.randint(100000000, 2147000000))
        if i not in ids: ids.add(i); break
    x, y = pt[n]
    if A.free: x, y = FX, FY0 + 72 * len(new)
    raw = re.sub(r' id="\d+"', f' id="{i}"', tmpl, count=1); raw = re.sub(r' x="-?\d+" y="-?\d+"', f' x="{x}" y="{y}"', raw, count=1)
    new.append(re.sub(r'<param name="Name" value="[^"]*" />', f'<param name="Name" value="{nm}" />', raw, count=1))
a, b, page = C.page("Main")
if os.environ.get("LO_GROUP"):                              # sec 19: also move every existing non-measuring label of a net right after
    grp = []                                                # the new one, so each net's labels are consecutive, in node order
    for nm, raw in zip([x for x in order if byname.get(x) in pt], new):
        n = byname[nm]; grp.append(raw)
        for u in us:
            if u["defn"] == "master:nodelabel" and u["P"].get("MeasV") == "0" and uf.f((u["x"], u["y"])) == n:
                if page.count(u["raw"]) != 1: sys.exit(f"label {u['id']} not unique")
                page = page.replace(u["raw"], "", 1); grp.append(u["raw"])
    new = grp
k = page.find("</paramlist>") + len("</paramlist>")
open(A.out, "w", encoding="utf-8").write(C.T[:a] + page[:k] + "".join(new) + page[k:] + C.T[b:])
print(f"{len(new)} labels written at the start of Main: {A.out}")
