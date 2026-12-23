"""Logical model of the Main page of a v2 case (claude-sld, S36): electrical layer (components with an electrical port, Bus
wires, labels and wires on electrical nets) and control cells (connected drawings of the other items, moved as a whole).
Used by gen.py (writes the readable case) and verify.py (equivalence)."""
import collections, re
import pscx as X
LBL = {"master:datalabel", "master:nodelabel", "master:radiolink"}
def is_elec(case, u): return u["defn"] in ("master:ground", "master:nodelabel") or any(md == 3 for *_, md in X.uports(case, u))
class Page:
    def __init__(s, case, name="Main"):
        s.case = case; s.us, s.ws = case.items(name); s.U = {u["id"]: u for u in s.us}; s.W = {w["id"]: w for w in s.ws}
        s.uf, s.pl, s.tc = X.connect(case, s.us, s.ws)
        s.E = {u["id"] for u in s.us if is_elec(case, u)}
        s.elec_pts = {s.uf.f(p) for uid, n, md, p in s.pl if md == 3}
        s.EW = {w["id"] for w in s.ws if w["kind"] == "Bus" or s.uf.f(w["v"][0]) in s.elec_pts}
    def cells(s):
        """connected components (by shared points / T-contacts, not by label names) of the non-electrical items"""
        uf = X.UF(); own = collections.defaultdict(list)
        for u in s.us:
            if u["id"] in s.E: continue
            own[(u["x"], u["y"])].append(("u", u["id"]))
            for x, y, n, md in X.uports(s.case, u): own[(x, y)].append(("u", u["id"]))
        for w in s.ws:
            if w["id"] in s.EW: continue
            for p in w["v"]: own[p].append(("w", w["id"]))
        segs = collections.defaultdict(list)
        for w in s.ws:
            if w["id"] in s.EW: continue
            for a, b in zip(w["v"], w["v"][1:]): segs[("x", a[0]) if a[0] == b[0] else ("y", a[1])].append((a, b, w["id"]))
        for p in list(own):
            for a, b, wid in segs.get(("x", p[0]), []) + segs.get(("y", p[1]), []):
                if X.inside(p, a, b): own[p].append(("w", wid))
        for o in own.values():
            for q in o[1:]: uf.u(q, o[0])
        g = collections.defaultdict(list)
        for k in [("u", u["id"]) for u in s.us if u["id"] not in s.E] + [("w", w["id"]) for w in s.ws if w["id"] not in s.EW]: g[uf.f(k)].append(k)
        return list(g.values())
    def netname(s, p):
        """datalabel names on the net of point p (sorted)"""
        r = s.uf.f(p); return sorted({u["P"]["Name"] for u in s.us if u["defn"] == "master:datalabel" and s.uf.f((u["x"], u["y"])) == r})
