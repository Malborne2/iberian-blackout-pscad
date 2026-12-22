"""Shared parser for a PSCAD case page (readable-SLD tool, S35 sec 22): components, ports (all graphic variants), wires,
and a union-find connectivity that joins wire vertices, points on Bus wires, and equal node-label / data-label names."""
import re, collections
def load(pscx, master, page="Main"):
    T = open(pscx, encoding="utf-8").read(); M = open(master, encoding="utf-8", errors="replace").read()
    m = re.search(rf'(<Definition[^>]*name="{page}".*?</Definition>)', T, re.S)
    return T, M, m.start(1), m.end(1), m.group(1)
_PC = {}
def ports_of(defn, T, M):
    if defn in _PC: return _PC[defn]
    lib, nm = defn.split(":"); src = M if lib == "master" else T
    m = re.search(rf'<Definition[^>]*name="{re.escape(nm)}".*?</Definition>', src, re.S)
    g = re.search(r'<graphics.*?</graphics>', m.group(0), re.S)
    out = []
    for blk in re.findall(r'<Port [^>]*>.*?</Port>|<Port [^>]*/>', g.group(0) if g else "", re.S):
        x, y = re.search(r'x="(-?\d+)" y="(-?\d+)"', blk).groups()
        n = re.search(r'<param name="name" value="([^"]+)"', blk); e = re.search(r'<param name="electype" value="([^"]*)"', blk)
        cd = re.search(r'<param name="cond" value="([^"]*)"', blk)
        out.append((int(x), int(y), n.group(1) if n else "?", e.group(1) if e else "?", cd.group(1).replace("&amp;", "&") if cd else "true"))
    _PC[defn] = out; return out
def rot(px, py, o):                     # PSCAD orient 1: 90 deg (breaker BRKE3 in v58: (36,0) -> (0, +-36)); symmetric uses only
    return {0: (px, py), 1: (-py, px), 2: (-px, -py), 3: (py, -px)}[o % 4]
def parse(page):
    users, wires = [], []
    for mm in re.finditer(r'<User [^>]*>.*?</User>', page, re.S):
        b = mm.group(0); h = re.match(r'<User [^>]*>', b).group(0); g = lambda k: re.search(rf' {k}="([^"]*)"', h).group(1)
        users.append(dict(raw=b, span=mm.span(), id=g("id"), defn=g("defn"), x=int(g("x")), y=int(g("y")), orient=int(g("orient")),
                          P=dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', b))))
    for mm in re.finditer(r'<Wire [^>]*>.*?</Wire>', page, re.S):
        b = mm.group(0); h = re.match(r'<Wire [^>]*>', b).group(0); x0, y0 = (int(v) for v in re.search(r' x="(-?\d+)" y="(-?\d+)"', h).groups())
        vs = [(x0 + int(a), y0 + int(c)) for a, c in re.findall(r'<vertex x="(-?\d+)" y="(-?\d+)"', b)]
        nm = re.search(r'<param name="Name" value="([^"]*)"', b)
        wires.append(dict(raw=b, span=mm.span(), id=re.search(r' id="(\d+)"', h).group(1), kind=re.search(r'classid="(\w+)"', h).group(1), v=vs, name=nm.group(1) if nm else ""))
    return users, wires
_CC = {}
def cond_ok(c, P):
    """PSCAD port condition, e.g. (YD1==0)&&(View!=0), evaluated with the instance parameters"""
    c = c.strip()
    if c in ("", "true", "1"): return True
    if c in ("false", "0"): return False
    if c not in _CC:
        py = re.sub(r"!(?!=)", " not ", c.replace("&&", " and ").replace("||", " or "))
        _CC[c] = compile(py.strip(), "cond", "eval")
    env = {}
    for k, v in P.items():
        try: env[k] = float(v)
        except ValueError: env[k] = v
    try: return bool(eval(_CC[c], {"__builtins__": {}, "true": True, "false": False}, collections.defaultdict(float, env)))
    except Exception: return True
def uports(u, T, M):
    return [(u["x"] + rx, u["y"] + ry, n, e) for px, py, n, e, c in ports_of(u["defn"], T, M) if cond_ok(c, u["P"]) for rx, ry in [rot(px, py, u["orient"])]]
class UF:
    def __init__(s): s.p = {}
    def f(s, a):
        s.p.setdefault(a, a)
        while s.p[a] != a: s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a
    def u(s, a, b): s.p[s.f(a)] = s.f(b)
def on_seg(p, a, b):
    return (a[0] == b[0] == p[0] and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])) or (a[1] == b[1] == p[1] and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]))
def connectivity(users, wires, T, M, names=True):
    """union-find over points; returns (uf, port list [(uid, k, name, point)])"""
    uf = UF(); pl = []
    for u in users:
        for k, (x, y, n, e) in enumerate(uports(u, T, M)): pl.append((u["id"], k, n, (x, y))); uf.f((x, y))
    for w in wires:
        for a, b in zip(w["v"], w["v"][1:]): uf.u(a, b)
    pts = set(uf.p)
    segs = [(a, b) for w in wires for a, b in zip(w["v"], w["v"][1:])]
    byx, byy = collections.defaultdict(list), collections.defaultdict(list)
    for a, b in segs:
        (byx[a[0]] if a[0] == b[0] else byy[a[1]]).append((a, b))
    for p in pts:                                                        # T-junctions: a point lying inside a segment
        for a, b in byx.get(p[0], []) + byy.get(p[1], []):
            if on_seg(p, a, b): uf.u(p, a)
    buss = [(a, b) for w in wires if w["kind"] == "Bus" for a, b in zip(w["v"], w["v"][1:])]
    for a, b in buss:                                                    # PSCAD splices any wire that crosses a Bus wire
        for c, d in segs:
            if (c, d) == (a, b): continue
            if a[1] == b[1] and c[0] == d[0] and min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and min(c[1], d[1]) <= a[1] <= max(c[1], d[1]): uf.u(a, c)
            if a[0] == b[0] and c[1] == d[1] and min(a[1], b[1]) <= c[1] <= max(a[1], b[1]) and min(c[0], d[0]) <= a[0] <= max(c[0], d[0]): uf.u(a, c)
    if names:
        lab = collections.defaultdict(list)
        for u in users:
            if u["defn"] in ("master:nodelabel", "master:datalabel") and u["P"].get("Name"): lab[(u["defn"] == "master:nodelabel", u["P"]["Name"])].append((u["x"], u["y"]))
        for ps in lab.values():
            for q in ps[1:]: uf.u(q, ps[0])
    return uf, pl
def partition(users, wires, T, M):
    uf, pl = connectivity(users, wires, T, M)
    grp = collections.defaultdict(set)
    for uid, k, n, p in pl: grp[uf.f(p)].add((uid, k))
    return {frozenset(g) for g in grp.values() if len(g) > 1}
