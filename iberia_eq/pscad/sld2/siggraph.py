"""Named-signal graph of the control layer of Main (claude-sld, S36): one record per control block with its input / output
signal names (from the datalabel on each port), plus which electrical components read / drive each signal.
usage: python siggraph.py <case.pscx> [--dump]"""
import sys, collections; sys.path.insert(0, __import__("os").path.dirname(__file__)); import pscx as X, model as Mo
def graph(case):
    P = Mo.Page(case); lab = collections.defaultdict(set)
    for u in P.us:
        if u["defn"] == "master:datalabel": lab[P.uf.f((u["x"], u["y"]))].add(u["P"]["Name"])
    B = []
    for u in P.us:
        if u["defn"] in Mo.LBL: continue
        ins, outs, el = [], [], []
        for x, y, n, md in X.uports(case, u):
            nm = sorted(lab.get(P.uf.f((x, y)), []))
            (ins if md == 1 else outs if md == 2 else el).append((n, nm[0] if nm else None))
        B.append(dict(id=u["id"], defn=u["defn"], P=u["P"], x=u["x"], y=u["y"], ins=ins, outs=outs, el=bool(el) or u["id"] in P.E))
    return P, B
if __name__ == "__main__":
    P, B = graph(X.Case(sys.argv[1]))
    multi = [n for n, c in collections.Counter(nm for b in B for _, nm in b["outs"] if nm).items() if c > 1]
    print("blocks", len(B), "electrical", sum(b["el"] for b in B), "signals driven twice", multi)
    print("ports without label", collections.Counter(b["defn"] for b in B for n, nm in b["ins"] + b["outs"] if nm is None))
    if "--dump" in sys.argv:
        for b in sorted(B, key=lambda b: (b["y"], b["x"])):
            print(("E " if b["el"] else "  ") + b["defn"].split(":")[1], b["P"].get("Name", "") if b["defn"] != "master:pgb" else "", "|", ",".join(f"{nm}" for n, nm in b["ins"]), "->", ",".join(f"{nm}" for n, nm in b["outs"]), f"@{b['x']},{b['y']}")
