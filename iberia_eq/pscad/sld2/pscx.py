"""Core reader of a PSCAD 5.1 case for the readable-SLD generator (claude-sld, S36): items of a page, port geometry
(library or case definitions, port conditions on the instance parameters, orientation), and point connectivity.
Strict connection rules (checked on the source case by verify.py --selftest):
  points join when equal; a wire's consecutive vertices join; a point inside a wire segment joins that wire (T-junction); a wire crossing a Bus wire is spliced to it (PSCAD build warning);
  datalabels / nodelabels of equal Name join (page namespace); Bus wires join nodelabels of equal Name."""
import re, collections, os
MASTER = os.environ.get("PSCAD_MASTER", r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx")
_RE_USER = re.compile(r'<User [^>]*>.*?</User>|<User [^>]*/>', re.S)
_RE_WIRE = re.compile(r'<Wire [^>]*>.*?</Wire>', re.S)
def attr(h, k):
    m = re.search(rf' {k}="([^"]*)"', h); return m.group(1) if m else None
class Case:
    def __init__(s, path):
        s.path = path; s.T = open(path, encoding="utf-8").read(); s.M = open(MASTER, encoding="utf-8", errors="replace").read(); s._pc = {}
    def defn_span(s, name):
        m = re.search(rf'<Definition [^>]*name="{re.escape(name)}"[^>]*>.*?</Definition>', s.T, re.S); return m.span()
    def page(s, name):
        a, b = s.defn_span(name); txt = s.T[a:b]; i = txt.find("<schematic"); j = txt.rfind("</schematic>")
        return a + i, a + j, txt[i:j]
    def items(s, name):
        """users and wires of a page: dicts with raw, id, defn, x, y, orient, P (params) / v (vertices)"""
        a, b, pg = s.page(name); us, ws = [], []
        for m in _RE_USER.finditer(pg):
            raw = m.group(0); h = re.match(r'<User [^>]*>', raw).group(0)
            us.append(dict(raw=raw, id=attr(h, "id"), defn=attr(h, "defn"), x=int(attr(h, "x")), y=int(attr(h, "y")), orient=int(attr(h, "orient") or 0),
                           P=dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', raw))))
        for m in _RE_WIRE.finditer(pg):
            raw = m.group(0); h = re.match(r'<Wire [^>]*>', raw).group(0); x0, y0 = int(attr(h, "x")), int(attr(h, "y"))
            v = [(x0 + int(p), y0 + int(q)) for p, q in re.findall(r'<vertex x="(-?\d+)" y="(-?\d+)"', raw)]
            nm = re.search(r'<param name="Name" value="([^"]*)"', raw)
            ws.append(dict(raw=raw, id=attr(h, "id"), kind=attr(h, "classid"), v=v, name=nm.group(1) if nm else ""))
        return us, ws
    def ports(s, defn):
        """[(x, y, name, mode, cond)]; mode 1 in, 2 out, 3 electrical"""
        if defn in s._pc: return s._pc[defn]
        lib, nm = defn.split(":"); src = s.M if lib == "master" else s.T
        m = re.search(rf'<Definition [^>]*name="{re.escape(nm)}"[^>]*>.*?</Definition>', src, re.S)
        out = []
        if m:
            g = re.search(r'<graphics.*?</graphics>', m.group(0), re.S)
            for blk in re.findall(r'<Port [^>]*>.*?</Port>', g.group(0) if g else "", re.S):
                x, y = (int(v) for v in re.search(r'x="(-?\d+)" y="(-?\d+)"', blk).groups()); P = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', blk))
                if P.get("internal") == "true": continue
                out.append((x, y, P.get("name", "?"), int(P.get("mode", 0)), P.get("cond", "true").replace("&amp;", "&").replace("&gt;", ">").replace("&lt;", "<")))
        s._pc[defn] = out; return out
_CC = {}
def cond_ok(c, P):
    c = c.strip()
    if c in ("", "true", "1"): return True
    if c in ("false", "0"): return False
    if c not in _CC: _CC[c] = compile(re.sub(r"!(?!=)", " not ", c.replace("&&", " and ").replace("||", " or ")).strip(), "c", "eval")
    env = collections.defaultdict(float)
    for k, v in P.items():
        try: env[k] = float(v)
        except ValueError: env[k] = v
    return bool(eval(_CC[c], {"__builtins__": {}, "true": True, "false": False}, env))
def xform(px, py, o):
    """PSCAD orient: bits 0-1 = quarter turns, bit 2 = mirror (applied first). Checked by verify.py --selftest."""
    if o & 4: px = -px
    for _ in range(o & 3): px, py = -py, px
    return px, py
def uports(case, u):
    return [(u["x"] + dx, u["y"] + dy, n, md) for px, py, n, md, c in case.ports(u["defn"]) if cond_ok(c, u["P"]) for dx, dy in [xform(px, py, u["orient"])]]
class UF:
    def __init__(s): s.p = {}
    def f(s, a):
        s.p.setdefault(a, a)
        while s.p[a] != a: s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a
    def u(s, a, b): s.p[s.f(a)] = s.f(b)
def inside(p, a, b):
    return (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]))
def connect(case, us, ws, names=True):
    """union-find over points of one page -> (uf, port list [(uid, port, mode, point)], T-contacts [(point, wire id)])"""
    uf = UF(); pl = []
    for u in us:
        for x, y, n, md in uports(case, u): pl.append((u["id"], n, md, (x, y))); uf.f((x, y))
    for w in ws:
        for p in w["v"]: uf.f(p)
        for a, b in zip(w["v"], w["v"][1:]): uf.u(a, b)
    segs = collections.defaultdict(list)
    for w in ws:
        for a, b in zip(w["v"], w["v"][1:]): segs[("x", a[0]) if a[0] == b[0] else ("y", a[1])].append((a, b, w["id"]))
    tc = []
    for p in list(uf.p):
        for a, b, wid in segs.get(("x", p[0]), []) + segs.get(("y", p[1]), []):
            if inside(p, a, b): uf.u(p, a); tc.append((p, wid))
    for b in ws:                                                 # PSCAD splices a wire that crosses a Bus wire (build warning
        if b["kind"] != "Bus": continue                          # "Ideal wire has an implied connection to bus"): joined
        for a1, a2 in zip(b["v"], b["v"][1:]):
            for w in ws:
                if w is b: continue
                for c1, c2 in zip(w["v"], w["v"][1:]):
                    if a1[1] == a2[1] and c1[0] == c2[0] and min(a1[0], a2[0]) < c1[0] < max(a1[0], a2[0]) and min(c1[1], c2[1]) < a1[1] < max(c1[1], c2[1]):
                        uf.u((c1[0], a1[1]), a1); uf.u((c1[0], a1[1]), c1); tc.append(((c1[0], a1[1]), "splice:" + w["id"]))
    if names:
        lab = collections.defaultdict(list)
        for u in us:
            d = u["defn"]
            if d in ("master:datalabel", "master:nodelabel") and u["P"].get("Name"): lab[(d, u["P"]["Name"])].append((u["x"], u["y"]))
        for w in ws:
            if w["kind"] == "Bus" and w["name"]: lab[("master:nodelabel", w["name"])].append(w["v"][0])
        for ps in lab.values():
            for q in ps[1:]: uf.u(q, ps[0])
    return uf, pl, tc
