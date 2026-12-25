r"""Which item order gives EMTDC's node numbering? (claude-sld, S36-sld sec 7). For each case + build: the first-touch order of
the nets under several candidate rules, against the build's real numbering (node_order.py).
usage: python numbering_rules.py <case.pscx> <build dir> [<case.pscx> <build dir> ...]"""
import sys, os, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X, exact_order as E
HERE = os.path.dirname(os.path.abspath(__file__))
def numbering(b):
    out = subprocess.run([sys.executable, os.path.join(HERE, "node_order.py"), b], capture_output=True, text=True).stdout
    return [l.strip() for l in out.split("\n") if l.strip() and l.strip() != "GND"]
args = sys.argv[1:]
for f, b in zip(args[::2], args[1::2]):
    si, name, pg = E.page_items(X.Case(f)); want = numbering(b)
    def ft(sub):
        seen = []
        for k, it, nets in sub:
            for n in nets:
                if n not in seen: seen.append(n)
        return [name.get(n, "?") for n in seen]
    isbus = lambda x: x[0] == "w" and x[1]["kind"] == "Bus"
    isw = lambda x: x[0] == "w" and x[1]["kind"] != "Bus"
    islab = lambda x: x[0] == "u" and x[1]["defn"] == "master:nodelabel"
    iscomp = lambda x: x[0] == "u" and x[1]["defn"] not in ("master:nodelabel", "master:ground")
    rules = {"all items": si, "labels": [x for x in si if islab(x)], "labels, buses": [x for x in si if islab(x) or isbus(x)],
             "labels then buses": [x for x in si if islab(x)] + [x for x in si if isbus(x)],
             "wires+labels then buses": [x for x in si if islab(x) or isw(x)] + [x for x in si if isbus(x)],
             "comps then buses": [x for x in si if iscomp(x)] + [x for x in si if isbus(x)],
             "buses then comps": [x for x in si if isbus(x)] + [x for x in si if iscomp(x)],
             "buses then labels": [x for x in si if isbus(x)] + [x for x in si if islab(x)]}
    zz = lambda x: int(x[1].get("z") or re.search(r' z="(-?\d+)"', x[1]["raw"]).group(1))     # sec 13: sorted rules
    for key, f2 in (("z", zz), ("id", lambda x: int(x[1]["id"])),
                    ("y,x", lambda x: (x[1].get("y", 0), x[1].get("x", 0))), ("x,y", lambda x: (x[1].get("x", 0), x[1].get("y", 0)))):
        rules[f"comps by {key}"] = sorted([x for x in si if iscomp(x)], key=f2)
        rules[f"comps+labels by {key}"] = sorted([x for x in si if iscomp(x) or islab(x)], key=f2)
    ismod = lambda x: iscomp(x) and not x[1]["defn"].startswith("master:")
    rules["modules (XML) then comps"] = [x for x in si if ismod(x)] + [x for x in si if iscomp(x) and not ismod(x)]
    rules["modules by z then comps"] = sorted([x for x in si if ismod(x)], key=zz) + [x for x in si if iscomp(x) and not ismod(x)]
    print("==", f, "| numbering", want[:10])
    for r, sub in rules.items():
        g = [x for x in ft(sub) if x in want]; w2 = [x for x in want if x in g]
        print(f"  {r:26s}", "MATCH" if g == w2 and len(g) >= len(want) - 5 else "no   ", len(g), g[:8])
