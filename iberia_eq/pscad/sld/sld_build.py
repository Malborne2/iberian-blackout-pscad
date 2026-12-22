r"""Rebuild the Main page of a v2 case as a readable single-line diagram (readable-SLD tool, S35 sec 22, claude-mac).

usage: python sld_build.py <in.pscx> <master.pslx> <pf_coords.json> <out.pscx>
- keeps every component (id, parameters, XML order); moves them; regenerates only the wires of the routed bus nets
  (400 kV busbars B_*, France / CE chain FR_S, CEW, CEE, Morocco tie MA_TIE);
- electrical "clusters" (a component with the datalabels, grounds, local wires and same-name node labels at its ports) move
  rigidly: equipment hangs under (or over) its busbar on a feeder comb, branches sit on the PowerFactory-style route;
- the control layer (blocks, meters, annotations, DC rail) keeps its arrangement and moves below the network diagram;
- ends with the net-partition check: every (component, port) must sit in the same net as in the input, or it exits 1."""
import sys, os, re, json, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pscx_net as N
IN, MASTER, COORDS, OUT = sys.argv[1:5]
T, M, a0, a1, page = N.load(IN, MASTER); users, wires = N.parse(page); C = json.load(open(COORDS))
CELL = int(os.environ.get('SLD_CELL', 54)); G = 18; LIMIT = 16200; LIMX, LIMY = 14200, 14100          # PSCAD pulls components beyond ~17.7 k px back onto the canvas (S35 sec 22)
def px(v): return int(round(v * CELL / G)) * G
BUS = {b: (px(x), px(y), px(l)) for b, (x, y, l) in C["bus"].items()}
ROUTED = {("B_" + b if not b in ("FR_S", "CEW", "CEE", "MA_TIE") else b): b for b in BUS}
ELEC = {"master:pi_section", "master:varrlc", "v2:varrlc0", "v2:RES_Plant", "v2:SyncUnit", "v2:PumpUnit", "master:breaker3",
        "master:xfmr-3p2w", "master:source3", "master:ground", "master:nodelabel"}
U = {u["id"]: u for u in users}
# ---- nets of the input ----------------------------------------------------------------------------------------------------
uf, pl = N.connectivity(users, wires, T, M); PL0 = list(pl)
netname = {}
for w in wires:
    if w["kind"] == "Bus" and w["name"] in ROUTED: netname[uf.f(w["v"][0])] = w["name"]
for u in users:
    if u["defn"] == "master:nodelabel" and u["P"].get("Name") in ROUTED: netname[uf.f((u["x"], u["y"]))] = u["P"]["Name"]
def routed_net(p): return netname.get(uf.f(p))
# wires of routed nets are dropped; routed node labels go onto their busbar
drop_w = {w["id"] for w in wires if any(routed_net(v) for v in w["v"])}
rlab = [u for u in users if u["defn"] == "master:nodelabel" and routed_net((u["x"], u["y"]))]   # incl. aliases (DSO_x) on a bus net
# ---- clusters: items joined by shared points outside routed nets (geometry only) + same-name node labels (local nets) -----
cu = N.UF(); ptown = collections.defaultdict(list)
for u in users:
    if u in rlab: continue
    for x, y, n, e in N.uports(u, T, M):
        if not routed_net((x, y)): ptown[(x, y)].append(("u", u["id"]))
for w in wires:
    if w["id"] in drop_w: continue
    for v in w["v"]: ptown[v].append(("w", w["id"]))
    for a, b in zip(w["v"], w["v"][1:]):
        for p in list(ptown):
            pass
# wire interior T-points
segidx = collections.defaultdict(list)
for w in wires:
    if w["id"] in drop_w: continue
    for a, b in zip(w["v"], w["v"][1:]): segidx[a[0] if a[0] == b[0] else ("y", a[1])].append((a, b, w["id"]))
for p, own in list(ptown.items()):
    for a, b, wid in segidx.get(p[0], []) + segidx.get(("y", p[1]), []):
        if N.on_seg(p, a, b): own.append(("w", wid))
for own in ptown.values():
    for o in own[1:]: cu.u(o, own[0])
LOCAL = collections.defaultdict(list)
for u in users:
    if u["defn"] == "master:nodelabel" and u["P"].get("Name") not in ROUTED and u["P"].get("Name") not in ("RAILP", "RAILN", "GND", ""):
        LOCAL[u["P"]["Name"]].append(("u", u["id"]))
for v in LOCAL.values():
    for o in v[1:]: cu.u(o, v[0])
groups = collections.defaultdict(set)
for u in users:
    if u not in rlab: groups[cu.f(("u", u["id"]))].add(("u", u["id"]))
for w in wires:
    if w["id"] not in drop_w: groups[cu.f(("w", w["id"]))].add(("w", w["id"]))
TERM = {"master:pi_section": ("N1:Dim", "N2:Dim"), "master:breaker3": ("N1", "N2"), "master:xfmr-3p2w": ("N1", "N2"), "master:source3": ("N3",),
        "v2:SyncUnit": ("T",), "v2:RES_Plant": ("AC",), "v2:PumpUnit": ("T",), "master:varrlc": ("A",), "v2:varrlc0": ("A",)}
CORE = {"master:pi_section", "master:varrlc", "v2:varrlc0", "v2:RES_Plant", "v2:SyncUnit", "v2:PumpUnit", "master:breaker3", "master:xfmr-3p2w", "master:source3"}
METER = {u["id"] for u in users if u["defn"] not in CORE and u["defn"] not in ("master:nodelabel", "master:datalabel", "master:ground")
         and any(routed_net((x, y)) for x, y, n, e in N.uports(u, T, M))}      # freq-meas etc.: electrical input on a bus net
print("meters on bus nets:", collections.Counter(U[i]["defn"] for i in METER))
clusters = []
for g in groups.values():
    core = [U[i] for k, i in g if k == "u" and (U[i]["defn"] in CORE or U[i]["id"] in METER)]
    if not core: continue
    rp = []
    for u in core:
        for k, (x, y, n, e) in enumerate(N.uports(u, T, M)):
            r = routed_net((x, y))
            if u["id"] in METER:
                if not r or any(q[2] == (x, y) for q in rp): continue
            elif n not in TERM.get(u["defn"], ()): continue
            if r and (u["id"], n) not in [(q[0]["id"], q[1]) for q in rp]: rp.append((u, n, (x, y), ROUTED[r]))
    clusters.append(dict(items=g, core=core, rp=rp))
big = sorted(clusters, key=lambda c: -len(c["items"]))[:3]
print("clusters", len(clusters), "largest", [len(c["items"]) for c in big], "by routed ports", collections.Counter(len(c["rp"]) for c in clusters))
for c in clusters:
    if len(c["rp"]) > 2 or len(c["items"]) > 60: print("  odd cluster", len(c["items"]), [(u["defn"], u["P"].get("Name", "")[:10], n, b) for u, n, p, b in c["rp"]][:6])
if "--survey" in sys.argv:
    for c in clusters[:400]:
        if c["core"][0]["defn"] == "master:pi_section": print("pi cluster", [(k, U[i]["defn"] if k == "u" else "wire") for k, i in c["items"]]); break
    print("buses without Bus wire", sorted(set(BUS) - {ROUTED[w["name"]] for w in wires if w["kind"] == "Bus" and w["name"] in ROUTED}))
    sys.exit(0)
# ---- placement -------------------------------------------------------------------------------------------------------------
IDS = {u["id"] for u in users} | {w["id"] for w in wires}; rnd = random.Random(20261222)
def newid():
    while True:
        i = str(rnd.randint(100000000, 2147483000))
        if i not in IDS: IDS.add(i); return i
W = {w["id"]: w for w in wires}
move = {}                                                              # ("u"|"w", id) -> (dx, dy)
orient = {}
newwires = []                                                          # (kind, name, [points])
_cnt = collections.Counter(uf.f(p) for (_, _, _, p) in PL0)
for w in wires:
    for v in w["v"]: _cnt[uf.f(v)] += 2
ACTIVE = {p for (_, _, _, p) in PL0 if _cnt[uf.f(p)] > 1}                # port positions that connect to something in the input
def item_pts(it):
    k, i = it
    if k == "u": return [(p[0], p[1]) for p in N.uports(U[i], T, M) if (p[0], p[1]) in ACTIVE] + [(U[i]["x"], U[i]["y"])]
    return W[i]["v"]
def bbox(c):
    ps = [p for it in c["items"] for p in item_pts(it)]
    return min(p[0] for p in ps) - 36, min(p[1] for p in ps) - 36, max(p[0] for p in ps) + 36, max(p[1] for p in ps) + 36
def forb(c, dx, dy, keep):
    return {(p[0] + dx, p[1] + dy) for it in c["items"] for p in item_pts(it)} - {keep}
def seg_ok(a, b, bad): return not any(N.on_seg(q, a, b) for q in bad)
def link(p, q, bad):
    """orthogonal path p -> q avoiding the points in bad: straight, L (two ways), or Z detours"""
    if p == q: return [p]
    if p[0] == q[0] or p[1] == q[1]:
        if seg_ok(p, q, bad): return [p, q]
    for m in ((p[0], q[1]), (q[0], p[1])):
        if seg_ok(p, m, bad) and seg_ok(m, q, bad): return [p, m, q]
    for d in range(1, 12):
        for s in (1, -1):
            for pth in ([p, (p[0] + s * d * G, p[1]), (p[0] + s * d * G, q[1]), q], [p, (p[0], p[1] + s * d * G), (q[0], p[1] + s * d * G), q],
                        [p, (p[0], q[1] + s * d * G), (q[0], q[1] + s * d * G), q], [p, (q[0] + s * d * G, p[1]), (q[0] + s * d * G, q[1]), q]):
                if all(seg_ok(a, b, bad) for a, b in zip(pth, pth[1:])): return pth
    raise SystemExit(f"no clean path {p} -> {q}")
# routes in px
ROUTES = [(nm, d, [(px(x), px(y)) for x, y in pl]) for nm, d, pl in C["routes"]]
def busof(pt):
    for b, (x, y, l) in BUS.items():
        if pt[1] == y and x <= pt[0] <= x + l: return b
taps_side = collections.defaultdict(lambda: [0, 0]); taps_x = collections.defaultdict(list)
for nm, d, pl in ROUTES:
    for e, nx in ((pl[0], pl[1]), (pl[-1], pl[-2])):
        b = busof(e); taps_x[b].append(e[0]); taps_side[b][0 if nx[1] < e[1] else 1] += 1
# branches: match cluster -> route by bus pair (+ name)
eqc, brc = collections.defaultdict(list), []
for c in clusters:
    bs = sorted({b for _, _, _, b in c["rp"]})
    (eqc[bs[0]].append(c) if len(bs) == 1 else brc.append(c))
for c in brc:
    u = c["core"][0]; pair = {b for _, _, _, b in c["rp"]}
    nm = u["P"].get("Name") or u["P"].get("NAME") or ""
    cand = [r for r in ROUTES if {busof(r[2][0]), busof(r[2][-1])} == pair]
    r = [q for q in cand if q[0] == nm] or [q for q in cand if not q[0].startswith("L") or q[0] == nm] or cand
    if not r: raise SystemExit(f"no route for {nm} {pair}")
    nmr, d, pl = r[0]; ROUTES.remove(r[0])
    if busof(pl[0]) != [b for (uu, n, p, b) in c["rp"] if n in ("N1:Dim", "N1")][0]: pl = pl[::-1]
    k = max(range(len(pl) - 1), key=lambda i: abs(pl[i][0] - pl[i + 1][0]) + abs(pl[i][1] - pl[i + 1][1]))
    A, B = pl[k], pl[k + 1]; Mx = (A[0] + B[0]) // 2 // G * G; My = (A[1] + B[1]) // 2 // G * G
    vert = A[0] == B[0]; Mp = (A[0], My) if vert else (Mx, A[1])
    pa = [p for (uu, n, p, b) in c["rp"] if n in ("N1:Dim", "N1")][0]; pb = [p for (uu, n, p, b) in c["rp"] if n in ("N2:Dim", "N2")][0]
    if u["defn"] == "master:pi_section" and len(c["items"]) == 1:
        sgn = (1 if (B[1] - A[1] if vert else B[0] - A[0]) > 0 else -1)
        for o in ((1, 3) if vert else (0, 2)):                         # N1 (-18, 0) must face the a side of the run
            e1 = N.rot(-18, 0, o)
            if (e1[1] if vert else e1[0]) * sgn < 0: break
        orient[u["id"]] = o; e2 = N.rot(18, 0, o)
        dx, dy = Mp[0] - u["x"], Mp[1] - u["y"]; move[("u", u["id"])] = (dx, dy)
        P1, P2 = (Mp[0] + e1[0], Mp[1] + e1[1]), (Mp[0] + e2[0], Mp[1] + e2[1])
        newwires.append(("w", "", pl[:k + 1] + [P1])); newwires.append(("w", "", [P2] + pl[k + 1:]))
    else:                                                              # xfmr / breaker: orient 0, link both ports off the run
        cx, cy = (pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2
        dx, dy = (Mp[0] - cx) // G * G, (Mp[1] - cy) // G * G
        for it in c["items"]: move[it] = (dx, dy)
        x0, y0, x1, y1 = bbox(c); h = (max(y1 - cy, cy - y0) if vert else max(x1 - cx, cx - x0)) // G * G + 2 * G
        sgn = 1 if (B[1] - A[1] if vert else B[0] - A[0]) > 0 else -1
        M1 = (Mp[0], Mp[1] - sgn * h) if vert else (Mp[0] - sgn * h, Mp[1]); M2 = (Mp[0], Mp[1] + sgn * h) if vert else (Mp[0] + sgn * h, Mp[1])
        PA, PB = (pa[0] + dx, pa[1] + dy), (pb[0] + dx, pb[1] + dy)
        bad = forb(c, dx, dy, None)
        newwires.append(("w", "", pl[:k + 1] + link(M1, PA, bad - {PA})[0:] if False else pl[:k + 1] + [M1]))
        w1 = link(M1, PA, (bad | {PB}) - {PA})
        along = {(a[0] + (b[0] - a[0]) * t // max(1, abs(b[0] - a[0]) + abs(b[1] - a[1])) * 1, a[1]) for a, b in [] for t in []}
        for a_, b_ in zip(w1, w1[1:]):                                 # the second wire must not touch the first
            n_ = max(abs(b_[0] - a_[0]), abs(b_[1] - a_[1])) // G
            for t in range(n_ + 1): along.add((a_[0] + (b_[0] - a_[0]) // max(1, n_) * t, a_[1] + (b_[1] - a_[1]) // max(1, n_) * t))
        w2 = link(PB, M2, (bad | along) - {PB})
        newwires.append(("w", "", w1)); newwires.append(("w", "", w2))
        newwires.append(("w", "", [M2] + pl[k + 1:]))
for nm, d, pl in ROUTES: print("route without a cluster:", nm)
# equipment: hang on the busbar side with fewer branch taps; widen the bar if needed
ORDER = {"master:source3": 0, "v2:SyncUnit": 1, "master:breaker3": 2, "v2:PumpUnit": 2, "v2:RES_Plant": 3, "master:varrlc": 5, "v2:varrlc0": 6}
D = 4 * CELL
NEED, GROW, SIDE = {}, [], {}
for b, lst in eqc.items():
    x, y, l = BUS[b]; up, dn = taps_side[b]; sg = 1 if dn <= up else -1
    hmax = max(max(-(bbox(c)[1] - c["rp"][0][2][1]), bbox(c)[3] - c["rp"][0][2][1]) for c in lst) + D + 2 * G
    def clear(sgn):                                                    # free height on one side: other bars / horizontal route runs
        ys = [yy for bb, (xx, yy, ll) in BUS.items() if bb != b and min(x + l, xx + ll) > x - 4 * G and max(x, xx) < x + l + 4 * G and (yy - y) * sgn > 0]
        ys += [p_[1] for nm_, d_, pl_ in [(a_, b_, [(px(q[0]), px(q[1])) for q in q_]) for a_, b_, q_ in C["routes"]] for p_, q2 in zip(pl_, pl_[1:])
               if p_[1] == q2[1] and (p_[1] - y) * sgn > 0 and min(max(p_[0], q2[0]), x + l) > max(min(p_[0], q2[0]), x)]
        return min([abs(v - y) for v in ys] + [99999])
    if clear(sg) < hmax and clear(-sg) > clear(sg): sg = -sg
    SIDE[b] = (sg, clear(sg), hmax)
    lst.sort(key=lambda c: (ORDER.get(c["rp"][0][0]["defn"], 9), c["rp"][0][0]["P"].get("Name", "")))
    side_taps = sorted(tx for nm, d, pl in [(a, bb, [(px(p[0]), px(p[1])) for p in q]) for a, bb, q in C["routes"]]
                       for e, nx in ((pl[0], pl[1]), (pl[-1], pl[-2])) if busof(e) == b and (nx[1] - e[1]) * sg > 0 for tx in [e[0]])
    need = []
    for c in lst:
        (uu, n, p, bb) = c["rp"][0]; x0, y0, x1, y1 = bbox(c); need.append((c, p, x0 - p[0], x1 - p[0], y0 - p[1], y1 - p[1]))
    cur = x + 2 * G; placed = []
    for c, p, l0, l1, t0, t1 in need:
        ax_ = cur - l0
        while any(l0 - 2 * G <= tx - ax_ <= l1 + 2 * G for tx in side_taps): ax_ += G
        ax_ = ax_ // G * G; placed.append((c, p, ax_, t0, t1)); cur = ax_ + l1 + G
    right = max(cur, x + l); NEED[b] = (sum(l1 - l0 + G for c, p, l0, l1, t0, t1 in need) + (4 + 3 * len(side_taps)) * G) / CELL
    if right > x + l: GROW.append((b, (right - x - l) / CELL))
    BUS[b] = (x, y, right - x)
    for c, p, ax_, t0, t1 in placed:
        depth = D + (-t0 if sg > 0 else t1) // G * G if False else D
        ay = y + sg * (D + (max(0, -t0) if sg > 0 else max(0, t1)))
        ay = ay // G * G
        dx, dy = ax_ - p[0], ay - p[1]
        for it in c["items"]: move[it] = (dx, dy)
        bad = forb(c, dx, dy, (ax_, ay))
        newwires.append(("w", "", link((ax_, y), (ax_, ay), bad)))
json.dump(NEED, open(os.path.join(os.path.dirname(os.path.abspath(COORDS)), "bus_need.json"), "w"), indent=0)
if GROW and "--allow-grow" not in sys.argv:
    raise SystemExit(f"busbars too short for their equipment (cells): {[(b, round(g, 1)) for b, g in GROW]}; bus_need.json written: rerun pf_sld.py")
# busbars and routed labels
busw = {}
for w in wires:
    if w["kind"] == "Bus" and w["name"] in ROUTED and ROUTED[w["name"]] not in busw: busw[ROUTED[w["name"]]] = w["id"]
for b, (x, y, l) in BUS.items():
    if b in busw: move[("w", busw[b])] = ("abs", x, y, l)
    else: newwires.append(("bus", [k for k, v in ROUTED.items() if v == b][0], [(x, y), (x + l, y)]))
lab_i = collections.Counter()
for u in rlab:
    b = ROUTED[routed_net((u["x"], u["y"]))]; x, y, l = BUS[b]; lab_i[b] += 1
    move[("u", u["id"])] = (x + G * lab_i[b] - u["x"], y - u["y"])
# control layer: blocks talk through datalabels only, so each block + its port labels is a free group; pack them into one
# titled panel per zone (nearest electrical cluster in the input) beside the diagram, in the input's reading order
rest_u = [u for u in users if ("u", u["id"]) not in move]; rest_w = [w for w in wires if ("w", w["id"]) not in move and w["id"] not in drop_w]
cg = N.UF(); own = collections.defaultdict(list)
for u in rest_u:
    for x_, y_, n_, e_ in N.uports(u, T, M): own[(x_, y_)].append(("u", u["id"]))
    own[(u["x"], u["y"])].append(("u", u["id"]))
for w in rest_w:
    for v in w["v"]: own[v].append(("w", w["id"]))
for o in own.values():
    for q in o[1:]: cg.u(q, o[0])
CG = collections.defaultdict(list)
for u in rest_u: CG[cg.f(("u", u["id"]))].append(("u", u["id"]))
for w in rest_w: CG[cg.f(("w", w["id"]))].append(("w", w["id"]))
anchors = []                                                           # electrical components in the input, with their zone
for c in clusters:
    for u in c["core"]: anchors.append((u["x"], u["y"], C["zone"][c["rp"][0][3]]))
ann = {u["id"]: u["P"].get("AL1", "") for u in rest_u if u["defn"] == "master:annotation"}
def zone_of_ann(t):
    k = t.split()[0] if t.split() else ""
    for z in sorted(set(C["zone"].values())):
        code = z.replace("Zone ", "")
        if k == code or (k == "FR" and z.startswith("France")) or (k == "MA" and z == "Morocco"): return z
    return None
# signal tracing: a control group belongs to the electrical cluster its datalabel signals reach first (multi-source BFS over
# shared datalabel names; names used by more than HUB groups, e.g. time, are global and not followed)
def dl_names(its): return {U[i]["P"].get("Name") for k_, i in its if k_ == "u" and U[i]["defn"] == "master:datalabel" and U[i]["P"].get("Name")}
GN = {key: dl_names(its) for key, its in CG.items()}
CLN = {ci: dl_names(c["items"]) for ci, c in enumerate(clusters)}
users_of = collections.defaultdict(set)
for key, ns in GN.items():
    for n_ in ns: users_of[n_].add(("g", key))
for ci, ns in CLN.items():
    for n_ in ns: users_of[n_].add(("c", ci))
HUB = 8
OWNER, DIST = {}, {}
frontier = [("c", ci) for ci in CLN]; seen = set(frontier); src = {f: f[1] for f in frontier}; d = 0
while frontier:
    d += 1; nxt = []
    for node in frontier:
        ns = GN[node[1]] if node[0] == "g" else CLN[node[1]]
        for n_ in ns:
            if len(users_of[n_]) > HUB: continue
            for v in users_of[n_]:
                if v not in seen and v[0] == "g": seen.add(v); src[v] = src[node]; OWNER[v[1]] = src[node]; DIST[v[1]] = d; nxt.append(v)
    frontier = nxt
REACH = collections.defaultdict(dict)                                  # group -> {cluster: depth} within DEPTH steps
DEPTH = int(os.environ.get("SLD_DEPTH", 6))
for ci0 in CLN:
    fr = [("c", ci0)]; sn = set(fr)
    for dd in range(1, DEPTH + 1):
        nx_ = []
        for node in fr:
            for n_ in (GN[node[1]] if node[0] == "g" else CLN[node[1]]):
                if len(users_of[n_]) > HUB: continue
                for v in users_of[n_]:
                    if v[0] == "g" and v not in sn: sn.add(v); REACH[v[1]][ci0] = dd; nx_.append(v)
        fr = nx_
def fam(names):                                                        # signal family of a shared group, e.g. RF_, DSA, EN
    c = collections.Counter(re.match(r"[A-Za-z]+_?", n_).group(0) for n_ in names if re.match(r"[A-Za-z]", n_) and len(users_of[n_]) <= HUB)
    f_ = c.most_common(1)[0][0] if c else "misc"
    for grp, pre in (("FRTIE", ("HVB", "MHV", "BRKFR", "AMC", "OOS", "PFR", "QFR")), ("LFDD", ("M_", "SPT", "SES", "SMA")),
                     ("UNNAMED", ("UN",)), ("DRIVERS", ("RF_", "DSG", "DSA", "DGR", "EN", "ES", "DS", "DR", "RRAMP", "PR"))):
        if f_.startswith(pre): return grp
    return "misc"
def cl_name(ci):
    u = clusters[ci]["core"][0]; return (u["P"].get("Name") or u["P"].get("NAME") or u["defn"].split(":")[1]) + "@" + clusters[ci]["rp"][0][3]
print("control groups traced to an element:", len(OWNER), "of", len(CG), "; max depth", max(DIST.values()) if DIST else 0)
panels = collections.defaultdict(list); header = {}; spare_ann = []; SHARED = {}
BUSKEYS = sorted(BUS, key=len, reverse=True)
for key, its in CG.items():
    pts = [p for it in its for p in item_pts(it)]
    cx_, cy_ = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    if len(its) == 1 and its[0][0] == "u" and its[0][1] in ann:
        z = zone_of_ann(ann[its[0][1]]); t = ann[its[0][1]]
        if z and z not in header: header[z] = its[0]; continue
        if t.startswith("REPLAY"): header["System"] = its[0]; continue
        if t.startswith("Shared DC"): header["DC rail"] = its[0]; continue
        spare_ann.append((its[0], t)); continue
    is_dc = any(U[i]["defn"] == "master:source1" for k_, i in its if k_ == "u")
    sfx = collections.Counter(b for n_ in GN[key] if len(users_of[n_]) <= HUB for b in BUSKEYS if n_.endswith("_" + b))
    zs = {C["zone"][clusters[ci]["rp"][0][3]] for ci in REACH.get(key, {})}
    if sfx and not is_dc:                                              # per-bus logic (PV*_<bus>, DSQ*_<bus>, V_<bus> ...)
        b = sfx.most_common(1)[0][0]; panels[C["zone"][b]].append(((b, "logic@" + b), (0, cy_ // 200, cx_), its))
    elif len(zs) == 1:                                                   # one zone: with the element it drives / reads, deepest first
        ci = min(REACH[key], key=REACH[key].get); z = zs.pop(); DIST[key] = REACH[key][ci]
        panels["DC rail" if is_dc else z].append(((clusters[ci]["rp"][0][3], cl_name(ci)), (-DIST[key], cy_ // 200, cx_), its))
    elif is_dc: panels["DC rail"].append((("~", "~"), (0, cy_ // 200, cx_), its))
    else:                                                              # shared by several zones: system function panel by signal family
        SHARED[key] = fam(GN[key])
        if SHARED[key] == "FRTIE": panels["France / CE"].append((("FR", "France tie / HVDC / out-of-step"), (0, cy_ // 200, cx_), its))
        else: panels["System"].append(((["LFDD", "UNNAMED", "DRIVERS", "misc"].index(SHARED[key]), SHARED[key]), (0, cy_ // 200, cx_), its))
sld_x1 = max(x + l for (x, y, l) in BUS.values()) + 8 * G
zorder = sorted({z for z in panels if z not in ("System", "DC rail")}, key=lambda z: min((BUS[b][1], BUS[b][0]) for b in BUS if C["zone"][b] == z)) + ["DC rail", "System"]
_ey = [U[i]["y"] + move[(k_, i)][1] for (k_, i) in move if k_ == "u" and isinstance(move[(k_, i)][0], int)] + [v[1] for k_, n_, pts in newwires for v in pts]
_ex = [U[i]["x"] + move[(k_, i)][0] for (k_, i) in move if k_ == "u" and isinstance(move[(k_, i)][0], int)] + [v[0] for k_, n_, pts in newwires for v in pts]
sld_y1 = max(_ey) + 10 * G; sld_x0 = min(_ex); TOPY = min(_ey)   # panels in columns right of the diagram (canvas is landscape)
TITLES = []
FAMDESC = {"LFDD": "LFDD under-frequency load shedding: stages S<country><j> and country factors M_ES / M_PT / M_MA",
           "UNNAMED": "Table 3-1 unnamed generation losses: timers UN<j>, weights UNw<j>, sums UNs<j> (scheduled, r 77.5-81.5)",
           "DRIVERS": "RES drivers: group factors RF_<group>, shape steps DSG<k> / DSA<k>, ramps, references PR<k> (old EN / ES steps parked at t 1000)",
           "misc": "other system signals","UN": "Table 3-1 unnamed generation losses: timers UN<j> (scheduled, r 77.5-81.5)", "UNs": "Table 3-1 unnamed losses: running sums UNs<j>",
           "UNw": "Table 3-1 unnamed losses: weights UNw<j>", "RF_": "RES driver factors per group RF_<group>", "DSG": "DG / driver shape: timers DSG<k>",
           "DSA": "DG / driver shape: steps DSA<k>", "M_": "LFDD load shedding per country M_<ES|PT|MA>", "EN": "old RES driver steps EN<k> (parked at t 1000)",
           "ES": "old RES driver steps ES<k> (parked at t 1000)", "BRKM": "pump shedding (defence plan): breakers BRKM<k>", "PR": "RES plant references PR<k>",
           "SPT": "SPT logic", "V_": "bus voltage signals V_<bus>", "misc": "other system logic"}
GROUPS = collections.defaultdict(list); HEADS = {}
ELEM = {}; PW = int(os.environ.get("SLD_PANEL_W", 3600)); col_x = max(_ex) + 12 * G; cur_y = TOPY; col_w = PW; PANEL = {}
def gbox(its):
    ps = [p for it in its for p in item_pts(it)]
    return min(p[0] for p in ps) - 36, min(p[1] for p in ps) - 36, max(p[0] for p in ps) + 36, max(p[1] for p in ps) + 36
for z in zorder:
    lst = sorted(panels.get(z, []), key=lambda t: (t[0], t[1]))
    ELEM[z] = sorted({t[0][1] for t in lst})
    if not lst: continue
    rows, rx, rh, row = [], 0, 0, []
    lastf = None
    for t_, _, its in lst:
        x0, y0, x1, y1 = gbox(its); w_, h_ = x1 - x0, y1 - y0
        if z == "System" and t_[1] != lastf:
            if row: rows.append((row, rh))
            rows.append(([("TITLE", t_[1])], 3 * G)); row, rx, rh = [], 0, 0; lastf = t_[1]
        if rx + w_ > PW and row: rows.append((row, rh)); row, rx, rh = [], 0, 0
        row.append((its, rx, x0, y0, t_[1])); rx += w_ + G; rh = max(rh, h_)
    rows.append((row, rh)); ph = 4 * G + sum(h + G for _, h in rows)
    if cur_y + ph > LIMY + min(_ey) - 180: col_x += col_w + 6 * G; cur_y = TOPY
    top = cur_y + 4 * G
    if z in header:
        hit = header.pop(z); move[hit] = (col_x - U[hit[1]]["x"], cur_y + G - U[hit[1]]["y"]); HEADS[z] = hit[1]
    yy = top
    for row, rh in rows:
        if row and row[0][0] == "TITLE":
            TITLES.append((col_x, yy, FAMDESC.get(row[0][1], str(row[0][1]) + " logic"), z)); yy += rh + G; continue
        for its, rx, x0, y0, fam_ in row:
            GROUPS[z].append({"f": fam_, "items": [list(it) for it in its]})
            dx, dy = (col_x + rx - x0) // G * G, (yy - y0) // G * G
            for it in its: move[it] = (dx, dy)
        yy += rh + G
    PANEL[z] = (col_x, cur_y, PW, ph); cur_y += ph + 4 * G
ly = min(_ey) + 2 * G                                                  # area titles without blocks: legend in the empty top-left corner
for z, hit in list(header.items()) + [(None, h) for h, t in spare_ann]:
    move[hit] = (sld_x0 - U[hit[1]]["x"], ly - U[hit[1]]["y"]); ly += 5 * G
print("control panels (groups):", {z: len(panels[z]) for z in PANEL}, "right edge", col_x + PW)
if "--owners" in sys.argv:
    print("zone panels", {z: len(v) for z, v in panels.items()}); print("system families", collections.Counter(SHARED.values()).most_common(30))
    cnt = collections.Counter(cl_name(OWNER[k]) for k in OWNER); print(cnt.most_common(5))
    big = cnt.most_common(1)[0][0]
    ns = collections.Counter(n_ for k in OWNER if cl_name(OWNER[k]) == big for n_ in GN[k]); print("signals in", big, ns.most_common(40))
    sys.exit(0)
# shift everything so the canvas starts near (180, 180)
allx = [u["x"] + move[("u", u["id"])][0] for u in users] ; ally = [u["y"] + move[("u", u["id"])][1] for u in users]
gx, gy = (180 - min(allx)) // G * G, (180 - min(ally)) // G * G
ext = (max(allx) + gx, max(ally) + gy, max(v[0] + gx for k_, n_, pts in newwires for v in pts), max(v[1] + gy for k_, n_, pts in newwires for v in pts))
print("canvas extent (x, y; wires x, y):", ext)
if not os.environ.get("SLD_MODULAR") and (max(ext[0], ext[2]) > LIMX or max(ext[1], ext[3]) > LIMY): raise SystemExit(f"canvas larger than {LIMX} x {LIMY} px: lower SLD_CELL or SLD_PANEL_W")
# ---- write --------------------------------------------------------------------------------------------------------------------
def set_xy(raw, x, y, extra=None):
    h = re.match(r'<(User|Wire) [^>]*>', raw).group(0); h2 = re.sub(r' x="-?\d+"', f' x="{x}"', h, 1); h2 = re.sub(r' y="-?\d+"', f' y="{y}"', h2, 1)
    if extra: h2 = re.sub(r' orient="\d+"', f' orient="{extra}"', h2, 1)
    return raw.replace(h, h2, 1)
def wire_xml(kind, name, pts):
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    x0, y0 = pts[0]; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    vs = "".join(f'<vertex x="{p[0] - x0}" y="{p[1] - y0}" />' for p in pts)
    if kind == "bus":
        return (f'<Wire classid="Bus" id="{newid()}" name="" x="{x0}" y="{y0}" w="{max(xs) - min(xs) + 10}" h="24" orient="0" disable="false">{vs}'
                f'<paramlist link="-1"><param name="Name" value="{name}" /><param name="BaseKV" value="0.0" /><param name="Vrms" value="0" /><param name="VA" value="0.0" />'
                f'<param name="VM" value="1.0" /><param name="type" value="0" /><param name="VRMS" value="0" /></paramlist></Wire>')
    return f'<Wire classid="WireOrthogonal" id="{newid()}" name="" x="{x0}" y="{y0}" w="{max(xs) - min(xs) + 10}" h="{max(ys) - min(ys) + 10}" orient="0" disable="false">{vs}</Wire>'
edits = []
for u in users:
    dx, dy = move[("u", u["id"])]; edits.append((u["span"], set_xy(u["raw"], u["x"] + dx + gx, u["y"] + dy + gy, orient.get(u["id"]))))
for w in wires:
    if w["id"] in drop_w and ("w", w["id"]) not in move: edits.append((w["span"], "")); continue
    mv = move.get(("w", w["id"]))
    if mv is None: edits.append((w["span"], "")); continue
    if mv[0] == "abs":
        _, x, y, l = mv; raw = re.sub(r'<vertex x="-?\d+" y="-?\d+" /><vertex x="-?\d+" y="-?\d+" />', f'<vertex x="0" y="0" /><vertex x="{l}" y="0" />', w["raw"], 1)
        raw = re.sub(r' w="\d+"', f' w="{l + 10}"', raw, 1); edits.append((w["span"], set_xy(raw, x + gx, y + gy)))
    else: edits.append((w["span"], set_xy(w["raw"], w["v"][0][0] + mv[0] + gx, w["v"][0][1] + mv[1] + gy)))
ann_raw = next(u["raw"] for u in users if u["defn"] == "master:annotation")
def ann_xml(x, y, text):
    r_ = re.sub(r' id="\d+"', f' id="{newid()}"', ann_raw, 1); r_ = set_xy(r_, x, y)
    from xml.sax.saxutils import escape; text = escape(text, {'"': "&quot;"})
    r_ = re.sub(r'<param name="AL1" value="[^"]*" />', lambda m_: f'<param name="AL1" value="{text}" />', r_); return re.sub(r'<param name="AL2" value="[^"]*" />', '<param name="AL2" value="" />', r_)
newpage = page; 
for (s0, s1), txt in sorted(edits, key=lambda e: -e[0][0]): newpage = newpage[:s0] + txt + newpage[s1:]
add = "".join(wire_xml(k, n, [(x + gx, y + gy) for x, y in pts]) for k, n, pts in newwires)
add += "".join(ann_xml(x + gx, y + gy, t) for x, y, t, _z in TITLES)
i = newpage.rfind("</schematic>"); newpage = newpage[:i] + add + newpage[i:]
open(OUT, "w", encoding="utf-8").write(T[:a0] + newpage + T[a1:])
json.dump({"groups": GROUPS, "heads": HEADS, "panel": {z: [r[0] + gx, r[1] + gy, r[2], r[3]] for z, r in PANEL.items()},
           "titles": [[x + gx, y + gy, t, z] for x, y, t, z in TITLES], "sld_box": [min(_ex) + gx, min(_ey) + gy, max(_ex) + gx, max(_ey) + gy]},
          open(OUT + ".panels.json", "w"), indent=0)
# ---- verification: same nets for every port position that is connected in the input ----------------------------------------
T2, M2_, b0, b1, page2 = N.load(OUT, MASTER); u2, w2 = N.parse(page2)
def sig(us, ws, T_, M_):
    uf_, pl_ = N.connectivity(us, ws, T_, M_); UU = {u["id"]: u for u in us}; g = collections.defaultdict(set); key = {}
    for uid, k, n, p in pl_:
        u = UU[uid]; r0 = N.rot(p[0] - u["x"], p[1] - u["y"], (4 - u["orient"] % 4) % 4); key[(uid, r0)] = uf_.f(p); g[uf_.f(p)].add((uid, r0))
    return key, g
K0, G0 = sig(users, wires, T, M); K1, G1 = sig(u2, w2, T2, M2_)
ACT = {(uid, N.rot(p[0] - U[uid]["x"], p[1] - U[uid]["y"], (4 - U[uid]["orient"] % 4) % 4)) for uid, k, n, p in PL0 if p in ACTIVE}
def nm_(k): u = U[k[0]]; return f'{u["defn"].split(":")[1]}:{(u["P"].get("Name") or u["P"].get("NAME") or u["id"])[:14]}@{k[1]}'
bad, warn = [], []
for k in K0:
    a = {q for q in G0[K0[k]] if q in ACT}; b = {q for q in G1[K1[k]] if q in ACT}
    if k in ACT and a != b: bad.append((k, a - b, b - a))
    if k not in ACT and len({q[0] for q in G1[K1[k]]} - {k[0]}) and len({q[0] for q in G0[K0[k]]} - {k[0]}) == 0: warn.append(k)
print(f"active ports {len(ACT)}: {len(bad)} with a changed net; {len(warn)} idle ports newly touching another component")
seen = set()
for k, lo, ga in bad:
    sk = (frozenset(lo), frozenset(ga))
    if sk in seen: continue
    seen.add(sk); print("  ", nm_(k), "| lost:", sorted(nm_(q) for q in lo)[:5], "| gained:", sorted(nm_(q) for q in ga)[:5])
for k in warn[:15]: print("  idle port touches:", nm_(k), sorted({nm_(q) for q in G1[K1[k]] if q[0] != k[0]})[:4])
sys.exit(1 if bad else 0)
