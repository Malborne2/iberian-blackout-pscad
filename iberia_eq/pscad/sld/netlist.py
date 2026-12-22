r"""Electrical netlist of a built v2 case (readable-SLD tool, S35 sec 19, claude-mac).

usage: python iberia_eq/pscad/sld/netlist.py <case.pscx> <master.pslx> [--json out.json]
Reads the Main page: every component's ports (library / case definitions, orient 0), wires (orthogonal + Bus), node labels,
grounds. Merges points into nets (wire endpoints, points on a Bus wire, equal node-label names) and prints, per electrical
component, the net of each port. A net that holds a Bus wire or a B_<bus> label is named after that bus.
"""
import argparse, json, re, collections
ap = argparse.ArgumentParser(); ap.add_argument("pscx"); ap.add_argument("master"); ap.add_argument("--json"); A = ap.parse_args()
T = open(A.pscx, encoding="utf-8").read(); M = open(A.master, encoding="utf-8", errors="replace").read()
MAIN = re.search(r'<Definition[^>]*name="Main".*?</Definition>', T, re.S).group(0)
def ports_of(defn):
    lib, nm = defn.split(":")
    src = M if lib == "master" else T
    m = re.search(rf'<Definition[^>]*name="{re.escape(nm)}".*?</Definition>', src, re.S)
    g = re.search(r'<graphics.*?</graphics>', m.group(0), re.S).group(0)
    out = []
    for blk in re.findall(r'<Port [^>]*>.*?</Port>|<Port [^>]*/>', g, re.S):
        x, y = re.search(r'x="(-?\d+)" y="(-?\d+)"', blk).groups()
        nm_ = re.search(r'<param name="name" value="([^"]+)"', blk); et = re.search(r'<param name="electype" value="([^"]*)"', blk)
        dim = re.search(r'<param name="dim" value="([^"]*)"', blk)
        out.append((int(x), int(y), nm_.group(1) if nm_ else "?", et.group(1) if et else "?"))
    return out
PC = {}
comps = []
for blk in re.findall(r'<User [^>]*>.*?</User>', MAIN, re.S):
    h = re.match(r'<User [^>]*>', blk).group(0)
    g = lambda k: re.search(rf' {k}="([^"]*)"', h).group(1)
    d = g("defn"); P = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', blk))
    if d not in PC: PC[d] = ports_of(d)
    comps.append(dict(id=g("id"), defn=d, x=int(g("x")), y=int(g("y")), orient=int(g("orient")), P=P))
wires = []
for blk in re.findall(r'<Wire [^>]*>.*?</Wire>', MAIN, re.S):
    h = re.match(r'<Wire [^>]*>', blk).group(0); x0, y0 = (int(v) for v in re.search(r' x="(-?\d+)" y="(-?\d+)"', h).groups())
    vs = [(x0 + int(a), y0 + int(b)) for a, b in re.findall(r'<vertex x="(-?\d+)" y="(-?\d+)"', blk)]
    nm = re.search(r'<param name="Name" value="([^"]*)"', blk)
    wires.append(dict(kind=re.search(r'classid="(\w+)"', h).group(1), v=vs, name=nm.group(1) if nm else ""))
# union-find over points
par = {}
def f(a):
    par.setdefault(a, a)
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def u(a, b): par[f(a)] = f(b)
for w in wires:
    for p, q in zip(w["v"], w["v"][1:]): u(p, q)
ELEC = {"master:pi_section", "master:varrlc", "v2:varrlc0", "v2:RES_Plant", "v2:SyncUnit", "v2:PumpUnit", "master:breaker3", "master:xfmr-3p2w",
        "master:source3", "master:source1", "master:ground", "master:nodelabel"}
pts = collections.defaultdict(list)
for i, c in enumerate(comps):
    if c["defn"] not in ELEC: continue
    for px, py, nm, et in PC[c["defn"]]:
        if et in ("0",) and c["defn"] not in ("master:nodelabel", "master:ground"): continue   # data ports
        pts[(c["x"] + px, c["y"] + py)].append((i, nm))
buses = [w for w in wires if w["kind"] == "Bus"]
for p in list(pts):
    f(p)
    for b in buses:
        (x1, y1), (x2, y2) = b["v"][0], b["v"][-1]
        if y1 == y2 == p[1] and min(x1, x2) <= p[0] <= max(x1, x2): u(p, b["v"][0])
for p in list(par):                       # wire endpoints lying on a Bus segment
    for b in buses:
        (x1, y1), (x2, y2) = b["v"][0], b["v"][-1]
        if y1 == y2 == p[1] and min(x1, x2) <= p[0] <= max(x1, x2): u(p, b["v"][0])
lab = collections.defaultdict(list)
for i, c in enumerate(comps):
    if c["defn"] == "master:nodelabel": lab[c["P"]["Name"]].append((c["x"], c["y"]))
for n, ps in lab.items():
    for p in ps[1:]: u(p, ps[0])
netname = {}
for b in buses: netname[f(b["v"][0])] = b["name"]
for n, ps in lab.items():
    r = f(ps[0]); netname.setdefault(r, n)
for i, c in enumerate(comps):
    if c["defn"] == "master:ground":
        netname[f((c["x"], c["y"]))] = "GND"
out = []
for i, c in enumerate(comps):
    if c["defn"] not in ELEC or c["defn"] in ("master:nodelabel", "master:ground"): continue
    pn = {}
    for px, py, nm, et in PC[c["defn"]]:
        p = (c["x"] + px, c["y"] + py)
        if p in par: pn[nm] = netname.get(f(p), f"n{abs(hash(f(p))) % 100000}")
    out.append(dict(id=c["id"], defn=c["defn"], name=c["P"].get("Name") or c["P"].get("NAME") or c["P"].get("Sbase") or c["P"].get("P0") or "", ports=pn))
for o in out: print(o["defn"].split(":")[1][:10].ljust(10), str(o["name"])[:14].ljust(14), o["ports"])
if A.json: json.dump(dict(comps=out, buses=[b["name"] for b in buses]), open(A.json, "w"), indent=1)
