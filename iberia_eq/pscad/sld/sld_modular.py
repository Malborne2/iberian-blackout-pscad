r"""Split the readable SLD case into functional subsystems (page modules) linked by radio links (S35 sec 24, claude-mac).

usage: SLD_MODULAR=1 python sld_build.py ... <sld.pscx>        (writes <sld.pscx>.panels.json)
       python sld_modular.py <sld.pscx> <master.pslx> <out.pscx> [--stats]
- Main keeps the single-line diagram (every component with an electrical port, node labels, grounds) and the module blocks;
- each control group goes, whole and with its panel layout, into one module (see MODS); recorders (pgb) go to RECORDERS
  (legacy_out strips the RECORDERS(0) prefix, so channel names stay as before);
- a signal used on another page than the one that drives it gets one radio-link transmitter on the driving page and one
  receiver per using page, each as a stub: receiver -> wire -> data label (inputs left, outputs right of the page);
- ends with a flattened signal-graph check against the input: every data input port must be driven by the same output port
  (and every parameter reference by the same driver) as before, else it exits 1."""
import sys, os, re, json, collections
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pscx_net as N
IN, MASTER, OUT = sys.argv[1:4]
T, M, a0, a1, page = N.load(IN, MASTER); users, wires = N.parse(page); U = {u["id"]: u for u in users}; W = {w["id"]: w for w in wires}
J = json.load(open(IN + ".panels.json")); G = 18; LIMX, LIMY = 14200, 14100
# ---- modules ------------------------------------------------------------------------------------------------------------------
MODS = [  # name, description (page title), source blocks: (panel, family or None)
    ("SCENARIO", "Event scenario: clock (t0 = 20 s = 12:32:00), RES driver shapes and group factors, plant references, Table 3-1 unnamed losses",
     [("System", "DRIVERS"), ("System", "UNNAMED"), ("System", "misc")]),
    ("DEFENCE", "Defence plans: LFDD under-frequency load shedding per country, pump shedding", [("System", "LFDD")]),
    ("ZONE_NORTH", "Zone logic NW, N, CAT, CYL, ARA: load voltage dependence, DSO shedding, capacitor trips, local signals",
     [("Zone NW", None), ("Zone N", None), ("Zone CAT", None), ("Zone CYL", None), ("Zone ARA", None)]),
    ("ZONE_CENTRE", "Zone logic MAD, CAC, VAL: load voltage dependence, DSO shedding, capacitor trips, local signals",
     [("Zone MAD", None), ("Zone CAC", None), ("Zone VAL", None)]),
    ("ZONE_SOUTH", "Zone logic BAD, SCE, SE, GRA, WAN: load voltage dependence, DSO shedding, capacitor trips, local signals",
     [("Zone BAD", None), ("Zone SCE", None), ("Zone SE", None), ("Zone GRA", None), ("Zone WAN", None)]),
    ("PORTUGAL", "Zone logic PT-N, PT-S: load voltage dependence, DSO shedding, capacitor trips, local signals", [("Zone PT-N", None), ("Zone PT-S", None)]),
    ("FRANCE_TIE", "France tie: HVDC law and block, AC tie breaker, out-of-step protection, France / CE equivalent", [("France / CE", None)]),
    ("MOROCCO_TIE", "Morocco tie: tie relay, Strait cable, Moroccan loads", [("Morocco tie", None), ("Morocco", None)]),
    ("RECORDERS", "Recorded channels (names as before: legacy_out strips the RECORDERS(0) prefix)", []),
]
MODNAME = [m[0] for m in MODS]
# ---- ports with direction -----------------------------------------------------------------------------------------------------
_PI = {}
def pinfo(defn):
    if defn in _PI: return _PI[defn]
    lib, nm = defn.split(":"); src = M if lib == "master" else T
    m = re.search(rf'<Definition[^>]*name="{re.escape(nm)}".*?</Definition>', src, re.S)
    if m is None and nm in MODNAME: _PI[defn] = []; return []                    # the new subsystem blocks have no ports
    g = re.search(r'<graphics.*?</graphics>', m.group(0), re.S)
    out = []
    for blk in re.findall(r'<Port [^>]*>.*?</Port>', g.group(0) if g else "", re.S):
        x, y = (int(v) for v in re.search(r'x="(-?\d+)" y="(-?\d+)"', blk).groups()); P = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', blk))
        out.append((x, y, P.get("name", "?"), int(P.get("mode", 0)), P.get("dim", "1"), P.get("cond", "true").replace("&amp;", "&")))
    _PI[defn] = out; return out
def uports(u):
    return [(u["x"] + rx, u["y"] + ry, n, md, dm) for px_, py_, n, md, dm, c in pinfo(u["defn"]) if N.cond_ok(c, u["P"]) for rx, ry in [N.rot(px_, py_, u["orient"])]]
LABELS = ("master:datalabel", "master:radiolink")
# ---- groups -> pages --------------------------------------------------------------------------------------------------------
def is_elec(u): return u["defn"] in ("master:nodelabel", "master:ground") or any(md == 3 for *_, md, dm in uports(u))
BLOCKS = collections.OrderedDict()                                     # (module, panel, family) -> [groups]
pageof = {}                                                             # ("u"|"w", id) -> module
kept_main = 0
for mname, _, srcs in MODS:
    for z, fam in srcs:
        for g in J["groups"].get(z, []):
            if fam is not None and g["f"] != fam: continue
            its = [tuple(it) for it in g["items"]]; uu = [U[i] for k, i in its if k == "u"]
            if any(is_elec(u) for u in uu): kept_main += 1; continue
            tgt = "RECORDERS" if any(u["defn"] == "master:pgb" for u in uu) else mname
            BLOCKS.setdefault((tgt, z, fam if tgt != "RECORDERS" else None), []).append(its)
            for it in its: pageof[it] = tgt
for z in ("DC rail",):
    for g in J["groups"].get(z, []): pass                               # stays on Main
# recorder groups that sit outside the panels (none expected) are reported
stray_pgb = [u["id"] for u in users if u["defn"] == "master:pgb" and ("u", u["id"]) not in pageof]
def page_u(u): return pageof.get(("u", u["id"]), "Main")
print("moved items", len(pageof), "| groups kept on Main for electrical ports", kept_main, "| pgb left on Main", len(stray_pgb))
print("blocks per module", dict(collections.Counter(k[0] for k in BLOCKS)))
# ---- signals ------------------------------------------------------------------------------------------------------------------
uf, pl = N.connectivity(users, wires, T, M, names=False)                 # geometry only
netports = collections.defaultdict(list)
for u in users:
    for x, y, n, md, dm in uports(u): netports[uf.f((x, y))].append((u["id"], n, md, dm))
DLAB = [u for u in users if u["defn"] == "master:datalabel" and u["P"].get("Name")]
ALLN = {u["P"]["Name"] for u in DLAB}
def dimof(uid, dm):
    if dm not in ("0", "", None):
        try: return int(dm)
        except ValueError: pass
    P = U[uid]["P"]
    for k in ("Dim", "dim", "N", "Dimension"):
        if k in P:
            try: return int(float(P[k]))
            except ValueError: pass
    return 1
drv = collections.defaultdict(set); drvdim = {}; drvport = collections.defaultdict(set); labpages = collections.defaultdict(set)
for u in DLAB:
    n = u["P"]["Name"]; labpages[n].add(page_u(u))
    for uid, pn, md, dm in netports[uf.f((u["x"], u["y"]))]:
        if md == 2 and U[uid]["defn"] not in LABELS: drv[n].add(page_u(u)); drvport[n].add((uid, pn)); drvdim[n] = dimof(uid, dm)
SKIPP = {"master:datalabel": {"Name"}, "master:nodelabel": {"Name"}, "master:pgb": {"Name", "Group", "Display", "UseSignalName"},
         "master:annotation": {"AL1", "AL2"}}
refs = collections.defaultdict(set)                                     # name -> pages referencing it in a parameter
REFS_U = collections.defaultdict(set)                                   # uid -> referenced names
for u in users:
    if u["defn"] in LABELS: continue
    for k, v in u["P"].items():
        if k in SKIPP.get(u["defn"], ()) or k == "caption": continue
        for tok in set(re.findall(r"[A-Za-z_]\w*", v)) & ALLN: refs[tok].add(page_u(u)); REFS_U[u["id"]].add(tok)
problems = []
for n, ps in drv.items():
    if len(ps) > 1: problems.append(f"{n}: driven on several pages {sorted(ps)}")
links = collections.defaultdict(lambda: {"tx": set(), "rx": set()})     # page -> tx/rx names
src_of = {}
for n in ALLN:
    using = labpages[n] | refs[n]
    if len(using) <= 1 and not drv.get(n): continue
    D = next(iter(drv[n])) if drv.get(n) else ("Main" if "Main" in using else None)
    if D is None: problems.append(f"{n}: no driver found, used on {sorted(using)}"); continue
    others = using - {D}
    if not others: continue
    src_of[n] = D; links[D]["tx"].add(n)
    for p in others: links[p]["rx"].add(n)
print("crossing signals", len(src_of), "| per page tx/rx:", {p: (len(v["tx"]), len(v["rx"])) for p, v in links.items()})
print("signals without a port driver taken from Main:", sorted(n for n in src_of if not drv.get(n))[:40])
for p_ in problems[:30]: print("PROBLEM", p_)
if "--stats" in sys.argv: sys.exit(0)
if problems: raise SystemExit("unresolved signals: fix before writing")
INFX = os.environ.get("SLD_INFX")                                       # channel dims of a run of the same case (V_<bus> are 3-phase)
CHDIM = {}
if INFX:
    CHDIM = {re.sub(r"^Main\(0\)[:\\]", "", n): int(k) for n, k in re.findall(r'<Analog name="([^"]+)"[^>]*dim="(\d+)"', open(INFX).read())}
def sdim(n):                                                            # V_<bus> without a port driver are the 3-phase bus voltages
    return drvdim.get(n) if drv.get(n) else CHDIM.get(n, 3 if n.startswith("V_") else 1)
for n in src_of:
    if n in CHDIM and drv.get(n) and CHDIM[n] != drvdim.get(n): print(f"WARNING dim of {n}: driver port {drvdim.get(n)}, channel {CHDIM[n]}")
# ---- geometry helpers ---------------------------------------------------------------------------------------------------------
IDS = {u["id"] for u in users} | {w["id"] for w in wires}; _nid = [1700000000]
def newid():
    while True:
        _nid[0] += 7919; s_ = str(_nid[0])
        if s_ not in IDS and s_ not in T: IDS.add(s_); return s_
def item_pts(it):
    k, i = it
    if k == "w": return W[i]["v"]
    u = U[i]; return [(u["x"], u["y"])] + [(x, y) for x, y, *_ in uports(u)]
def bbox(items):
    ps = [p for it in items for p in item_pts(it)]
    return min(p[0] for p in ps), min(p[1] for p in ps), max(p[0] for p in ps), max(p[1] for p in ps)
def set_xy(raw, x, y):
    h = re.match(r'<(User|Wire) [^>]*>', raw).group(0); h2 = re.sub(r' x="-?\d+"', f' x="{x}"', h, 1); h2 = re.sub(r' y="-?\d+"', f' y="{y}"', h2, 1)
    return raw.replace(h, h2, 1)
def moved_xml(it, dx, dy):
    k, i = it
    if k == "u": u = U[i]; return set_xy(u["raw"], u["x"] + dx, u["y"] + dy)
    w = W[i]; return set_xy(w["raw"], w["v"][0][0] + dx, w["v"][0][1] + dy)
def wire_xml(pts):
    x0, y0 = pts[0]; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    vs = "".join(f'<vertex x="{p[0] - x0}" y="{p[1] - y0}" />' for p in pts)
    return f'<Wire classid="WireOrthogonal" id="{newid()}" name="" x="{x0}" y="{y0}" w="{max(xs) - min(xs) + 10}" h="{max(ys) - min(ys) + 10}" orient="0" disable="false">{vs}</Wire>'
DL_RAW = DLAB[0]["raw"]
def dlab_xml(x, y, n):
    r_ = re.sub(r' id="\d+"', f' id="{newid()}"', DL_RAW, 1); r_ = set_xy(r_, x, y)
    return re.sub(r'<param name="Name" value="[^"]*" />', f'<param name="Name" value="{n}" />', r_, 1)
def radio_xml(x, y, n, mode, source, dim):
    return (f'<User classid="UserCmp" name="" defn="master:radiolink" id="{newid()}" x="{x}" y="{y}" w="141" h="23" z="-1" orient="0" link="-1" '
            f'layer="" q="4" disable="false"><paramlist link="-1" name="" crc="0"><param name="Source" value="{source}" /><param name="Name" value="{n}" />'
            f'<param name="dim" value="{dim}" /><param name="Mode" value="{mode}" /><param name="Type" value="0" /><param name="Min" value="-1.0" />'
            f'<param name="Max" value="1.0" /><param name="rank" value="0" /><param name="rccon" value="0" /><param name="caption" value="$(Name) [$(Rank)]" />'
            f'</paramlist></User>')
ANN_RAW = next(u["raw"] for u in users if u["defn"] == "master:annotation")
def ann_xml(x, y, text):
    r_ = re.sub(r' id="\d+"', f' id="{newid()}"', ANN_RAW, 1); r_ = set_xy(r_, x, y); t_ = escape(text, {'"': "&quot;"})
    r_ = re.sub(r'<param name="AL1" value="[^"]*" />', lambda m_: f'<param name="AL1" value="{t_}" />', r_)
    return re.sub(r'<param name="AL2" value="[^"]*" />', '<param name="AL2" value="" />', r_)
STUB = 8 * G; DY = 3 * G
def stubs(names, x, y0, mode, page):
    """receivers (mode 0) or transmitters (mode 1) in a column from (x, y0); returns xml, height"""
    xml = []; y = y0
    for n in names:
        if mode == 0: xml += [radio_xml(x, y, n, 0, src_of[n], sdim(n)), wire_xml([(x, y), (x + STUB, y)]), dlab_xml(x + STUB, y, n)]
        else: xml += [dlab_xml(x, y, n), wire_xml([(x, y), (x + STUB, y)]), radio_xml(x + STUB, y, n, 1, "", sdim(n))]
        y += DY
    return xml, y - y0
# ---- module pages ----------------------------------------------------------------------------------------------------------------
heads = {z: U[i]["P"].get("AL1", z) for z, i in J["heads"].items() if i in U}
titles = {t[2]: t for t in J["titles"]}
FAMTXT = {f: next((t for t in titles if t.startswith(p)), f) for f, p in (("LFDD", "LFDD"), ("UNNAMED", "Table 3-1"), ("DRIVERS", "RES drivers"), ("misc", "other"))}
PAGES = {}; EXT = {}
for mname, desc, _ in MODS:
    xml = [ann_xml(180, 180, f"{mname}: {desc}")]
    rx_ = sorted(links[mname]["rx"], key=lambda n: (src_of[n], n)); tx_ = sorted(links[mname]["tx"])
    X0 = 180 + 12 * G + STUB + 10 * G; y = 180 + 6 * G; col_x = X0; col_w = 0; ymax = y
    for (m_, z, fam), groups in BLOCKS.items():
        if m_ != mname: continue
        its = [it for g in groups for it in g]; x0, y0, x1, y1 = bbox(its)
        head = (FAMTXT.get(fam, fam) if fam else heads.get(z, z)) if mname != "RECORDERS" else f"recorders from the {z} panel"
        h = (y1 - y0) + 6 * G
        if y + h > LIMY - 360 and y > 180 + 6 * G: col_x += col_w + 10 * G; col_w = 0; y = 180 + 6 * G
        xml.append(ann_xml(col_x, y, head))
        dx = (col_x + 2 * G - x0) // G * G; dy = (y + 4 * G - y0) // G * G
        xml += [moved_xml(it, dx, dy) for it in its]
        col_w = max(col_w, x1 - x0 + 2 * G); y += h + 2 * G; ymax = max(ymax, y)
    xin, hin = stubs(rx_, 180 + 10 * G, 180 + 6 * G, 0, mname)
    xr = col_x + col_w + 12 * G
    xout, hout = stubs(tx_, xr, 180 + 6 * G, 1, mname)
    if rx_: xml.append(ann_xml(180, 180 + 3 * G, "inputs (radio links from the page named in Source)"))
    if tx_: xml.append(ann_xml(xr, 180 + 3 * G, "outputs (radio links)"))
    PAGES[mname] = xml + xin + xout
    EXT[mname] = (xr + STUB + 12 * G, max(ymax, 180 + 6 * G + max(hin, hout)))
print("module page extents:", EXT)
over = {m: e for m, e in EXT.items() if e[0] > LIMX or e[1] > LIMY}
if over: raise SystemExit(f"module pages beyond {LIMX} x {LIMY}: {over}")
# ---- Main page -----------------------------------------------------------------------------------------------------------------
moved = set(pageof)
pan = [r for z, r in J["panel"].items() if z != "DC rail"]
def in_panel(u): return any(r[0] - 36 <= u["x"] <= r[0] + r[2] + 36 and r[1] - 36 <= u["y"] <= r[1] + r[3] + 36 for r in pan)
drop_ann = {u["id"] for u in users if u["defn"] == "master:annotation" and ("u", u["id"]) not in moved and in_panel(u)}
keep_u = [u for u in users if ("u", u["id"]) not in moved and u["id"] not in drop_ann]; keep_w = [w for w in wires if ("w", w["id"]) not in moved]
DCI = {tuple(it) for g in J["groups"].get("DC rail", []) for it in g["items"]} | ({("u", J["heads"]["DC rail"])} if "DC rail" in J["heads"] else set())      # DC rail group: electrical, stays on Main, goes under the diagram
diag_u = [u for u in keep_u if ("u", u["id"]) not in DCI]; diag_w = [w for w in keep_w if ("w", w["id"]) not in DCI]
mx = max([u["x"] for u in diag_u] + [v[0] for w in diag_w for v in w["v"]]); my = max([u["y"] for u in diag_u] + [v[1] for w in diag_w for v in w["v"]])
mn_x = min(u["x"] for u in diag_u)
dc_move = {}
if DCI:
    x0_, y0_, x1_, y1_ = bbox(list(DCI)); ddx, ddy = (mn_x - x0_) // G * G, (my + 8 * G - y0_) // G * G
    for it in DCI: dc_move[it] = (ddx, ddy)
    my = y1_ + ddy
rxm = sorted(links["Main"]["rx"], key=lambda n: (src_of[n], n)); txm = sorted(links["Main"]["tx"])
xs0 = mx + 10 * G
mxml = [ann_xml(xs0, 180, "Signals exchanged with the subsystems (radio links): receivers, then transmitters")]
COLW = 26 * G
mxml.append(ann_xml(xs0 + 8 * G, 180 + 2 * G, "receivers")); mxml.append(ann_xml(xs0 + 8 * G + COLW, 180 + 2 * G, "transmitters"))
a_, ha = stubs(rxm, xs0 + 8 * G, 180 + 5 * G, 0, "Main"); b_, hb = stubs(txm, xs0 + 8 * G + COLW, 180 + 5 * G, 1, "Main")
mxml += a_ + b_
by = my + 8 * G; bx = mn_x
inst = []
for k, (mname, desc, _) in enumerate(MODS):
    inst.append(f'<User classid="UserCmp" id="{newid()}" name="v2:{mname}" x="{bx + k * 26 * G}" y="{by}" w="150" h="80" z="-1" orient="0" defn="v2:{mname}" '
                f'link="-1" disable="false"><paramlist name="" link="-1" crc="0" /></User>')
mxml.append(ann_xml(bx, by - 4 * G, "Subsystems (double-click to open): scenario, defence plans, zone logic, ties, recorders"))
EXT["Main"] = (xs0 + 8 * G + COLW + STUB + 12 * G, max(my, by + 6 * G, 180 + 5 * G + max(ha, hb)))
print("Main extent", EXT["Main"], "diagram right edge", mx)
if EXT["Main"][0] > LIMX or EXT["Main"][1] > LIMY: raise SystemExit("Main beyond the canvas limit")
edits = [(U[i]["span"] if k == "u" else W[i]["span"], moved_xml((k, i), *dc_move[(k, i)])) for (k, i) in dc_move]
edits += [(U[i]["span"], "") for k, i in moved if k == "u"] + [(W[i]["span"], "") for k, i in moved if k == "w"] + [(U[i]["span"], "") for i in drop_ann]
newpage = page
for (s0, s1), txt in sorted(edits, key=lambda e: -e[0][0]): newpage = newpage[:s0] + txt + newpage[s1:]
i = newpage.rfind("</schematic>"); newpage = newpage[:i] + "".join(mxml + inst) + newpage[i:]
# ---- definitions ---------------------------------------------------------------------------------------------------------------
tp = T.index('name="PumpUnit"'); td = T.rfind("<Definition", 0, tp); te = T.index("</Definition>", tp) + len("</Definition>"); TPL = T[td:te]
sc0 = TPL.index("<schematic"); sch_head = TPL[sc0:TPL.index("</paramlist>", sc0) + len("</paramlist>")]
def defn_xml(mname, desc, body):
    w_ = max(150, 12 * len(mname) + 30)
    gfx = (f'<graphics><paramlist><param name="lock_style" value="3" /><param name="lock_cx" value="0" /><param name="lock_cy" value="0" /></paramlist>'
           f'<Gfx classid="Graphics.Rectangle" id="{newid()}" x="0" y="0" w="{w_}" h="72"><paramlist><param name="color" value="Navy" /><param name="dasharray" value="0" />'
           f'<param name="thickness" value="2" /><param name="port" value="" /><param name="fill_style" value="0" /><param name="fill_fg" value="Black" /><param name="fill_bg" value="Black" />'
           f'<param name="cond" value="true" /><param name="lock" value="false" /></paramlist></Gfx>'
           f'<Gfx classid="Graphics.Text" id="{newid()}" x="{w_ // 2}" y="40"><paramlist><param name="text" value="{mname}" /><param name="anchor" value="0" />'
           f'<param name="full_font" value="Tahoma, 13world" /><param name="angle" value="0" /><param name="color" value="Navy" /><param name="x" value="0" /><param name="y" value="0" />'
           f'<param name="cond" value="true" /><param name="lock" value="false" /></paramlist></Gfx></graphics>')
    return (f'<Definition classid="UserCmpDefn" name="{mname}" group="" url="" version="" build="" crc="0" instances="0" key="" view="false" date="0" id="{newid()}">'
            f'<paramlist><param name="Description" value="{escape(desc, {chr(34): "&quot;"})}" /></paramlist>'
            f'<form name="{mname}" w="320" h="400" splitter="60"><category name="Configuration" visible="true"><cond /></category></form>'
            f'<svg viewBox="-200 -200 200 200"><rect x="0" y="0" width="{w_}" height="72" stroke="Navy" stroke-width="0.6" /></svg>'
            f'{sch_head}{"".join(body)}</schematic><references><using namespace="master" /></references>{gfx}</Definition>')
defs = "".join(defn_xml(m, d, PAGES[m]) for m, d, _ in MODS)
T2 = T[:a0] + newpage + T[a1:]
k = T2.index(TPL) + len(TPL); T2 = T2[:k] + defs + T2[k:]
open(OUT, "w", encoding="utf-8").write(T2)
print("written", OUT, len(T2))
# ---- verification: flattened signal graph ------------------------------------------------------------------------------------
def page_of_def(Tx, name):
    m = re.search(rf'<Definition[^>]*name="{name}".*?</Definition>', Tx, re.S); return m.group(0)
def drivers_map(pages):
    """pages: {page: (users, wires)} -> ({(uid, port): frozenset(driver (uid, port))}, {(uid, name): frozenset(drivers)})"""
    uf_ = N.UF(); ports = []; lab = collections.defaultdict(list); rx, tx = [], {}
    for pg, (us, ws) in pages.items():
        for u in us:
            for x, y, n, md, dm in uports(u): ports.append((pg, u, n, md, (pg, x, y))); uf_.f((pg, x, y))
            if u["defn"] == "master:datalabel" and u["P"].get("Name"): lab[(pg, u["P"]["Name"])].append((pg, u["x"], u["y"]))
            if u["defn"] == "master:radiolink":
                (rx.append((u["P"]["Source"], u["P"]["Name"], (pg, u["x"], u["y"]))) if u["P"]["Mode"] == "0" else tx.__setitem__((pg, u["P"]["Name"]), (pg, u["x"], u["y"])))
        for w in ws:
            for a_, b_ in zip(w["v"], w["v"][1:]): uf_.u((pg, *a_), (pg, *b_))
        segs = [(a_, b_) for w in ws for a_, b_ in zip(w["v"], w["v"][1:])]
        pts = [p[1:] for p in list(uf_.p) if p[0] == pg]
        byx, byy = collections.defaultdict(list), collections.defaultdict(list)
        for a_, b_ in segs: (byx[a_[0]] if a_[0] == b_[0] else byy[a_[1]]).append((a_, b_))
        for p in pts:
            for a_, b_ in byx.get(p[0], []) + byy.get(p[1], []):
                if N.on_seg(p, a_, b_): uf_.u((pg, *p), (pg, *a_))
    for ps in lab.values():
        for q in ps[1:]: uf_.u(q, ps[0])
    miss = []
    for src, n, p in rx:
        if (src, n) in tx: uf_.u(p, tx[(src, n)])
        else: miss.append((src, n))
    drv_ = collections.defaultdict(set)
    for pg, u, n, md, p in ports:
        if md == 2 and u["defn"] not in LABELS: drv_[uf_.f(p)].add((u["id"], n))
    inp = {(u["id"], n): frozenset(drv_[uf_.f(p)]) for pg, u, n, md, p in ports if md == 1 and u["defn"] not in LABELS}
    pref = {}
    for pg, (us, ws) in pages.items():
        for u in us:
            if u["defn"] in LABELS: continue
            for nm in REFS_U.get(u["id"], ()):
                q = lab.get((pg, nm)); pref[(u["id"], nm)] = frozenset(drv_[uf_.f(q[0])]) if q else None
    return inp, pref, miss
I0, R0, _ = drivers_map({"Main": (users, wires)})
pages2 = {}
for nm in ["Main"] + MODNAME:
    us, ws = N.parse(page_of_def(T2, nm)); pages2[nm] = (us, ws)
I1, R1, miss = drivers_map(pages2)
bad = [k for k in I0 if I0[k] != I1.get(k)]; badr = [k for k in R0 if R0[k] != R1.get(k)]
print(f"data input ports {len(I0)}: {len(bad)} with a changed driver | parameter references {len(R0)}: {len(badr)} changed | receivers without a transmitter: {len(miss)}")
for k in bad[:12]: print("  input", U[k[0]]["defn"], U[k[0]]["P"].get("Name", ""), k[1], "was", sorted(I0[k])[:3], "now", sorted(I1.get(k) or [])[:3])
for k in badr[:12]: print("  ref", U[k[0]]["defn"], k[1], "was", R0[k] and sorted(R0[k])[:3], "now", R1.get(k) and sorted(R1[k])[:3])
for m_ in miss[:10]: print("  no transmitter:", m_)
undriven0 = sum(1 for v in I0.values() if not v); print("inputs without a driver in the input case (expected constants / unused):", undriven0)
cnt = collections.Counter(u["defn"] for us, ws in pages2.values() for u in us); print("components:", sum(cnt.values()), "radio links", cnt["master:radiolink"], "instances", {m: cnt["v2:" + m] for m in MODNAME})
sys.exit(1 if (bad or badr or miss) else 0)
