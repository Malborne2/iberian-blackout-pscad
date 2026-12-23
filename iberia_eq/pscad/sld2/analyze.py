"""Survey of the control cells of a v2 case (claude-sld, S36): size, blocks, signal names, links to electrical components.
usage: python analyze.py <case.pscx> > cells.txt"""
import sys, collections; sys.path.insert(0, __import__("os").path.dirname(__file__)); import pscx as X, model as Mo
c = X.Case(sys.argv[1]); P = Mo.Page(c); cells = P.cells()
print("electrical users", len(P.E), "electrical wires", len(P.EW), "cells", len(cells))
for k, cl in enumerate(sorted(cells, key=lambda cl: min(P.U[i]["y"] * 100000 + P.U[i]["x"] for t, i in cl if t == "u") if any(t == "u" for t, i in cl) else 0)):
    us = [P.U[i] for t, i in cl if t == "u"]
    blocks = collections.Counter(u["defn"].split(":")[1] for u in us if u["defn"] not in Mo.LBL)
    names = sorted({u["P"]["Name"] for u in us if u["defn"] == "master:datalabel"})
    ann = [u["P"].get("AL1", "") for u in us if u["defn"] == "master:annotation"]
    x0 = min(u["x"] for u in us); y0 = min(u["y"] for u in us)
    print(f"C{k} @({x0},{y0}) n={len(cl)} {dict(blocks)} {' '.join(names)[:200]} {ann}")
