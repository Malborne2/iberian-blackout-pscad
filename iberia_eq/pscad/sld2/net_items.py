r"""Items of a case's Main page that touch named nets, in XML order (claude-sld, S36-sld sec 13: DC-rail numbering).
usage: python net_items.py <case.pscx> <net name> [<net name> ..]
Prints per net: the XML index, kind, defn / wire kind, name and position of each item touching it, and the index of the
first item that touches it among all electrical items of the page (its first-touch rank)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X, exact_order as E
case = X.Case(sys.argv[1]); si, name, pg = E.page_items(case); inv = {}
for n, nm in name.items(): inv.setdefault(nm, n)
first = {}
for k, (kind, it, nets) in enumerate(si):
    for n in nets: first.setdefault(n, k)
rank = {n: r for r, n in enumerate(sorted(first, key=first.get))}
for nm in sys.argv[2:]:
    n = inv.get(nm)
    if n is None: print(f"{nm}: no such net"); continue
    print(f"{nm}: first touched by item {first.get(n)}, first-touch rank {rank.get(n)} of {len(rank)}")
    for k, (kind, it, nets) in enumerate(si):
        if n in nets:
            d = it.get("defn") or it.get("kind"); nm2 = it.get("name") or (it.get("P") or {}).get("Name", "")
            xy = (it.get("x"), it.get("y")) if kind == "u" else it["v"][:2]
            print(f"   {k:5d} {kind} {d} {nm2} {xy}")
