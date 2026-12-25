r"""Readable single-line-diagram (SLD) version of a v2 case (claude-sld, S36).

usage: python iberia_eq\pscad\sld2\gen.py <source v2.pscx> <out v2.pscx> [--png preview.png]
- Main = the network as a single-line diagram on the geographic busbar anchors of sld2/geo.json: busbars, branches on
  orthogonal routes (few crossings), equipment hanging under its busbar, data ports named by datalabels, DC rail by node labels,
  plus one block per subsystem module placed near what it acts on;
- every control block moves, with its parameters and id, into one of the modules of classify.py, laid out in titled rows in
  signal-flow order; signals that cross pages use radio links (transmitter on the driving page, receivers where used);
- every component keeps its id, definition and parameters; the module definitions (RES_Plant, SyncUnit, ...) are untouched.
The equivalence of the result is checked by verify.py (separate code path), not here."""
import sys, os, re, json, random, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pscx as X, model as Mo, classify as CL
G = 18
def sn(v): return int(round(v / G)) * G
SRC, OUT = sys.argv[1], sys.argv[2]
case = X.Case(SRC); P = Mo.Page(case); U = P.U; ORDER = {u["id"]: k for k, u in enumerate(P.us)}
rnd = random.Random(20261223); IDS = set(re.findall(r' id="(\d+)"', case.T))
def newid():
    while True:
        i = str(rnd.randint(100000000, 2147000000))
        if i not in IDS: IDS.add(i); return i
# ---------------------------------------------------------------------------------------------------------------------------
# 1. nets of the source page
# ---------------------------------------------------------------------------------------------------------------------------
DL = collections.defaultdict(set)
for u in P.us:
    if u["defn"] == "master:datalabel": DL[P.uf.f((u["x"], u["y"]))].add(u["P"]["Name"])
alias = [sorted(v) for v in DL.values() if len(v) > 1]
if alias: raise SystemExit(f"data nets with several names (not handled): {alias[:5]}")
PORTS = collections.defaultdict(list)                     # uid -> [(port, mode, dx, dy, root)]
for uid, n, md, p in P.pl:
    u = U[uid]; PORTS[uid].append((n, md, p[0] - u["x"], p[1] - u["y"], P.uf.f(p)))
def sig(root): v = DL.get(root); return min(v) if v else None
NODELAB = collections.defaultdict(set); BUSW = {}
for u in P.us:
    if u["defn"] == "master:nodelabel": NODELAB[P.uf.f((u["x"], u["y"]))].add(u["P"]["Name"])
for w in P.ws:
    if w["kind"] == "Bus": BUSW[P.uf.f(w["v"][0])] = w
GEO = json.load(open(os.path.join(HERE, "geo.json")))["bus"]
GND = {P.uf.f((u["x"], u["y"])) for u in P.us if u["defn"] == "master:ground"}
def enet(root):
    """name of an electrical net: bus (geo.json key), GND, RAILP / RAILN, or an internal name"""
    if root in GND: return "GND"
    names = ({BUSW[root]["name"]} if root in BUSW else set()) | NODELAB.get(root, set())
    for n in sorted(names):
        k = n[2:] if n.startswith("B_") else n
        if k in GEO: return k
    for n in ("RAILP", "RAILN"):
        if n in names: return n
    return "int:" + (min(names) if names else str(root))
MEMB = collections.defaultdict(list)                       # electrical net -> [(uid, port)]
for uid, n, md, p in P.pl:
    if md == 3 and U[uid]["defn"] not in ("master:ground", "master:nodelabel"): MEMB[enet(P.uf.f(p))].append((uid, n))
KEEPNL = [u for u in P.us if u["defn"] == "master:nodelabel" and u["P"].get("MeasV", "0") != "0"]   # bus voltage meters (VName)
for u in KEEPNL:
    if enet(P.uf.f((u["x"], u["y"]))) not in GEO: raise SystemExit(f"measuring node label {u['P']['Name']} not on a bus")
# ---------------------------------------------------------------------------------------------------------------------------
# 2. roles: electrical components on Main, control blocks to modules
# ---------------------------------------------------------------------------------------------------------------------------
if any(u["orient"] not in (0, 1, 2, 3) for u in P.us): raise SystemExit("mirrored component on Main (not handled)")
ELEC = [u for u in P.us if u["id"] in P.E and u["defn"] not in ("master:ground", "master:nodelabel")]
CTRL = [u for u in P.us if u["id"] not in P.E and u["defn"] not in Mo.LBL and u["defn"] != "master:annotation"]
MOD = {}; SEC = {}
for u in CTRL:
    outs = [sig(r) for n, md, dx, dy, r in PORTS[u["id"]] if md == 2 and sig(r)]
    MOD[u["id"]], SEC[u["id"]], _ = CL.classify(outs, u["defn"]); SEC[u["id"]] = (SEC[u["id"]], _)
def eports(uid): return [(n, enet(r)) for n, md, dx, dy, r in PORTS[uid] if md == 3]
# SLD_EXACT (S36-sld sec 7): PSCAD puts a block in DSOUT (after the network solution) when a DSOUT-only block (the meters) feeds it
# on the same page. A load voltage-dependence chain whose input arrives through a module pin would run in DSDYN, a step earlier
# than in the source. Each such pin therefore feeds a one-line DSOUT pass-through ('sampled after the network solution', smpout)
# and the chain reads its output <name>_s: the chain is in DSOUT again, as on the source page.
EXACT = os.environ.get("SLD_EXACT") == "1"
_drv0 = {sig(r): u["id"] for u in CTRL for n, md, dx, dy, r in PORTS[u["id"]] if md == 2 and sig(r)}
OUTPASS = collections.defaultdict(set)                     # module -> input names sampled after the network solution
if EXACT:
    for u in CTRL:
        m = MOD[u["id"]]; row = SEC[u["id"]][1]
        if row in ("load voltage dependence", "HVDC voltage dependence", "load"):
            for n, md, dx, dy, r in PORTS[u["id"]]:
                if md == 1 and sig(r) and sig(r).startswith(("VPU_", "VF_")) and (sig(r) not in _drv0 or MOD[_drv0[sig(r)]] != m):
                    OUTPASS[m].add(sig(r))                  # meter outputs and their filters (DSOUT in the source); not M_ factors
print("sampled after the network solution:", {m: sorted(v) for m, v in OUTPASS.items()})
BRANCH, HANG, FREE = [], collections.defaultdict(list), []
CHAIN = {}                                                 # breaker id -> unit id hanging behind it
inner = collections.defaultdict(list)
for u in ELEC:
    for n, e in eports(u["id"]):
        if e.startswith("int:"): inner[e].append((u["id"], n))
for e, mem in inner.items():
    if len(mem) == 1: continue                             # dangling port (transformer G2 in the source): left open
    if len(mem) != 2: raise SystemExit(f"internal net {e} with {len(mem)} members")
    (a, na), (b, nb) = mem
    brk, unit = (a, b) if U[a]["defn"] == "master:breaker3" else (b, a)
    if U[brk]["defn"] != "master:breaker3": raise SystemExit(f"internal net {e} without a breaker")
    CHAIN[brk] = unit
for u in ELEC:
    if u["id"] in CHAIN.values(): continue
    buses = [e for n, e in eports(u["id"]) if e in GEO]
    if len(set(buses)) >= 2: BRANCH.append(u)
    elif len(buses) == 1: HANG[buses[0]].append(u)
    else: FREE.append(u)
SHUNT = {}                                                  # sec 18: SLD_SHUNTROW puts the bus shunts (varrlc: pump loads, shunt
if os.environ.get("SLD_SHUNTROW"):                          # capacitors) in one row at the top, in the source's order (it changes the
    for b in list(HANG):                                    # arithmetic, and PSCAD orders them by position), each tied to its bus by a
        for u in [v for v in HANG[b] if v["defn"] == "master:varrlc"]: HANG[b].remove(u); SHUNT[u["id"]] = (u, b)   # node label
print("branches", len(BRANCH), "hangers", sum(map(len, HANG.values())), "chains", len(CHAIN), "free", [u["defn"] for u in FREE])
# ---------------------------------------------------------------------------------------------------------------------------
# 3. Main layout: busbars, equipment, branch routes
# ---------------------------------------------------------------------------------------------------------------------------
KIND = {"master:varrlc": "v", "v2:varrlc0": "v"}           # v = vertical two-terminal; others by terminal side
EQORD = {"v2:SyncUnit": 0, "master:breaker3": 1, "v2:RES_Plant": 2, "master:source3": 3, "v2:varrlc0": 4, "master:varrlc": 5, "master:freq-meas": 9}
def term(u, bus):
    return next((n, dx, dy) for n, md, dx, dy, r in PORTS[u["id"]] if md == 3 and enet(r) == bus)
def hang_w(u):
    if u["defn"] in KIND: return 108
    if u["defn"] == "master:breaker3": return 216
    if u["defn"] == "master:freq-meas": return 342
    return 306
DEPTH = 432                                                # equipment zone under a busbar [px]
def eq_list(b): return sorted(HANG[b], key=lambda u: (EQORD.get(u["defn"], 8), (u["x"] + 9.92 * u["y"]) if (u["defn"] == "master:varrlc" and os.environ.get("SLD_ORDERKEY")) else 0, u["P"].get("Name", ""), ORDER[u["id"]]))
SPAN = {b: sum(hang_w(u) for u in eq_list(b)) for b in GEO}
nbr = collections.defaultdict(list)
for u in BRANCH:
    bs = [e for n, e in eports(u["id"]) if e in GEO]; nbr[bs[0]].append(bs[1]); nbr[bs[1]].append(bs[0])
# radio links of Main grouped by substation (owner, S36): a signal read on Main gets its receiver under the substation of the
# first equipment that reads it (one receiver per signal and page); a signal sent from Main gets its transmitter under the
# substation of the equipment that drives it. Stub cell CW x 54 px; groups sit under the equipment row (EQD).
P_IN = {("v2:varrlc0", k) for k in ("R", "L", "CV", "CF")} | {("master:breaker3", "NAME"), ("v2:divcab", "W")}
P_OUT = {("master:breaker3", "BP"), ("master:breaker3", "BQ")}
ALLS = set().union(*DL.values())
DRIVER = {}                                                 # name -> uid of the driver
for u in P.us:
    for n, md, dx, dy, r in PORTS[u["id"]]:
        if md == 2 and sig(r): DRIVER[sig(r)] = u["id"]
    for k, v in u["P"].items():
        if v in ALLS and (u["defn"], k) in P_OUT: DRIVER[v] = u["id"]
    if u["defn"] == "master:nodelabel" and u["P"].get("MeasV") == "1" and u["P"].get("VName") in ALLS: DRIVER[u["P"]["VName"]] = u["id"]
READERS = collections.defaultdict(list)                     # name -> uids reading it (ports or parameters)
for u in P.us:
    for n, md, dx, dy, r in PORTS[u["id"]]:
        if md == 1 and sig(r) and u["defn"] not in Mo.LBL: READERS[sig(r)].append(u["id"])
    for k, v in u["P"].items():
        if v in ALLS and (u["defn"], k) in P_IN: READERS[v].append(u["id"])
ONMAIN = {u["id"] for u in ELEC} | {u["id"] for u in KEEPNL}
def station(uid):
    if uid in SHUNT: return SHUNT[uid][1]
    for b in GEO:
        if any(v["id"] == uid for v in HANG[b]): return b
    for brk, unit in CHAIN.items():
        if uid in (brk, unit): return next(b for b in GEO if any(v["id"] == brk for v in HANG[b]))
    u = U[uid]
    if u["defn"] == "master:nodelabel": return enet(P.uf.f((u["x"], u["y"])))
    bs = [e for n, e in eports(uid) if e in GEO]
    return bs[0] if bs else "DC"
_eo = {u["id"]: (list(GEO).index(b), k) for b in GEO for k, u in enumerate(eq_list(b))}
LINKS_UNION = json.load(open(os.environ["SLD_LINKS"])) if os.environ.get("SLD_LINKS") else []
MRX = {n for n in ALLS if DRIVER.get(n) not in ONMAIN and DRIVER.get(n) and any(r in ONMAIN for r in READERS[n])} | {n for p, n in LINKS_UNION if p == "Main"}
MTX = {n for n in ALLS if DRIVER.get(n) in ONMAIN and any(r not in ONMAIN for r in READERS[n])} | {n for p, n in LINKS_UNION if p != "Main" and DRIVER.get(n) in ONMAIN}
LINKMODE = os.environ.get("SLD_LINKMODE", "ports")        # ports: module pins (PSCAD orders the calls by data flow); radio: radio links
GROUP = collections.defaultdict(list)                       # station -> [("rx"|"tx", name)] (radio mode)
for n in sorted(MRX) if LINKMODE == "radio" else []: GROUP[station(min((r for r in READERS[n] if r in ONMAIN), key=lambda r: _eo.get(r, (99, 0))))].append(("rx", n))
for n in sorted(MTX) if LINKMODE == "radio" else []: GROUP[station(DRIVER[n])].append(("tx", n))
CW, EQD = 360, 414
NCOL = {b: max(1, min(len(GROUP[b]), SPAN[b] // CW)) for b in GEO}
ZW = {b: max(SPAN[b], NCOL[b] * CW if GROUP[b] else 0) for b in GEO}
DEP = {b: EQD + ((len(GROUP[b]) + NCOL[b] - 1) // NCOL[b]) * 54 + 72 if GROUP[b] else (EQD if SPAN[b] else 144) for b in GEO}
KX = float(os.environ.get("SLD_KX", os.environ.get("SLD_K", 32))); KY = float(os.environ.get("SLD_KY", os.environ.get("SLD_K", 42)))   # px per geo unit
BX = {}
SRCPOS = {}                                                 # S36-sld sec 17 (owner: option 2): SLD_ANCHOR=src puts each busbar where the
if os.environ.get("SLD_ANCHOR") == "src":                   # source draws its bus (its voltage-measuring node label, else its first label)
    for b in GEO:
        L_ = [v for v in P.us if v["defn"] == "master:nodelabel" and v["P"].get("Name") in (b, "B_" + b)]
        L_ = sorted(L_, key=lambda v: (v["P"].get("MeasV") != "1", v["y"], v["x"]))
        if L_: SRCPOS[b] = (L_[0]["x"], L_[0]["y"])
    print("SLD_ANCHOR=src: busbars without a source label (geographic):", [b for b in GEO if b not in SRCPOS])
SAX, SAY = float(os.environ.get("SLD_SAX", 0.75)), float(os.environ.get("SLD_SAY", 1.5))
for b, g in GEO.items():
    x, y = sn(g["x"] * KX) + 360, sn(g["y"] * KY) + 1080
    if b in SRCPOS: x, y = sn(SRCPOS[b][0] * SAX) + 360, sn(SRCPOS[b][1] * SAY) + 360
    nb_dn = sum(GEO[o]["y"] > g["y"] for o in nbr[b]); nb_up = len(nbr[b]) - nb_dn
    L = max(36 + ZW[b] + 54 + 108 * max(nb_dn, 1) + 36, 108 * (nb_up + 1) + 36, 252)
    BX[b] = [x, y, sn(L)]
for _ in range(20):                                         # same-row busbars (with their zones) must not overlap
    moved = False
    for a in BX:
        for b in BX:
            if a == b: continue
            xa, ya, la = BX[a]; xb, yb, lb = BX[b]
            if xa <= xb and (ya - 90 < yb + DEP[b] and yb - 90 < ya + DEP[a]) and xb < xa + la + 144:
                BX[b][0] = sn(xa + la + 162); moved = True
    if not moved: break
# routing grid
def bar_hit(s, ends):
    (x1, y1), (x2, y2) = s; n = 0
    for b, (x, y, l) in BX.items():
        if x1 == x2 and x - 18 <= x1 <= x + l + 18 and min(y1, y2) < y < max(y1, y2): n += 1
        if y1 == y2 and y1 == y and min(x2, x + l) > max(x1, x) - 18 and b not in ends: n += 1
        if y1 == y2 and b not in ends and abs(y1 - y) < 36 and min(max(x1, x2), x + l) > max(min(x1, x2), x): n += 1
    return n
def zone_hit(s):
    (x1, y1), (x2, y2) = s; n = 0
    for b, (x, y, l) in BX.items():
        if not SPAN[b]: continue                            # equipment row only (link groups dodge the routes instead)
        zx0, zx1, zy0, zy1 = x, x + 36 + SPAN[b] + 36, y + 9, y + EQD
        if max(min(x1, x2), zx0) <= min(max(x1, x2), zx1) and max(min(y1, y2), zy0) <= min(max(y1, y2), zy1): n += 1
    return n
def cross(s, t):
    (a, b), (c, d) = s, t
    if a[0] == b[0] and c[1] == d[1]: return min(c[0], d[0]) <= a[0] <= max(c[0], d[0]) and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])
    if a[1] == b[1] and c[0] == d[0]: return cross(t, s)
    if a[0] == b[0] == c[0] == d[0]: return 50 * (max(min(a[1], b[1]), min(c[1], d[1])) <= min(max(a[1], b[1]), max(c[1], d[1])))
    if a[1] == b[1] == c[1] == d[1]: return 50 * (max(min(a[0], b[0]), min(c[0], d[0])) <= min(max(a[0], b[0]), max(c[0], d[0])))
    return False
def taps(b, down):
    x, y, l = BX[b]; lo = x + 36 + ZW[b] + 54 if down else x + 54
    return list(range(sn(lo), sn(x + l - 36) + 1, 36))
used = collections.defaultdict(set)
def side(q, k): return (q[1][1] > q[0][1]) if k == 0 else (q[-2][1] > q[-1][1])
def ok_tap(b, xx, dn): return all(abs(xx - v) >= 72 for v in used[(b, dn)])
def cands(a, c, need_h):
    xa_, ya, la = BX[a]; xc_, yc, lc = BX[c]; out = []
    if ya == yc:
        l_, r_ = sorted((a, c), key=lambda k: BX[k][0])
        if not need_h: out.append([(BX[l_][0] + BX[l_][2], ya), (BX[r_][0], ya)][::1 if l_ == a else -1])
        for h in (-3, -4, -6, -8):
            for xa in taps(a, False)[::2]:
                for xc in taps(c, False)[::2]: out.append([(xa, ya), (xa, ya + h * G * 3), (xc, ya + h * G * 3), (xc, yc)])
        return out
    dn = yc > ya; lo, hi = sorted((ya, yc))
    combos = [(dn, not dn, [sn(ya + (yc - ya) * k) for k in (0.25, 0.4, 0.5, 0.6, 0.75)])]
    if hi - lo < 400:                                       # close rows: also around the outside of both bars
        combos += [(True, True, [hi + h for h in (108, 162, 216)]), (False, False, [lo - h for h in (108, 162, 216)])]
    for sa, sc, levels in combos:
        for xa in taps(a, sa):
            for xc in taps(c, sc):
                if xa == xc and not need_h and sa == dn and sc != dn: out.append([(xa, ya), (xc, yc)])
                elif abs(xa - xc) >= (216 if need_h else 36):
                    for ym in levels:
                        if (ym - ya > 90 if sa else ya - ym > 90) and (ym - yc > 90 if sc else yc - ym > 90): out.append([(xa, ya), (xa, ym), (xc, ym), (xc, yc)])
    return out
ROUTES = {}
def segs(pl): return list(zip(pl, pl[1:]))
def cost(pl, others, a, c):
    k = 0
    for s in segs(pl):
        k += 12 * sum(bool(cross(s, t)) + (cross(s, t) if cross(s, t) is not True else 0) for t in others)
        k += 1000 * bar_hit(s, (a, c)) + 400 * zone_hit(s) + (abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1])) / 60
    return k + 6 * (len(pl) - 2)
BRA = []
for u in sorted(BRANCH, key=lambda u: ORDER[u["id"]]):
    e = dict(eports(u["id"])); n1, n2 = ("N1", "N2") if "N1" in e else ("N1:Dim", "N2:Dim")
    BRA.append((u, e[n1], e[n2]))
def ov(a, c): return min(BX[a][0] + BX[a][2], BX[c][0] + BX[c][2]) - max(BX[a][0], BX[c][0])
BRA.sort(key=lambda t: (ov(t[1], t[2]) < 72, -abs(BX[t[1]][1] - BX[t[2]][1])))
if os.environ.get("SLD_BUSMOVE"):                            # S36-sld sec 17 (owner: option 2): move busbars vertically until every
    _SU = {v["id"]: v for v in P.us}                          # branch element can sit on its route in the source's x + K*y order
    _T = sorted(BRA, key=lambda t: _SU[t[0]["id"]]["x"] + 9.92 * _SU[t[0]["id"]]["y"])
    def _iv(a, c):                                            # key range of an element on an orthogonal route between two busbars
        (xa, ya, la), (xc, yc, lc) = BX[a], BX[c]
        return min(xa, xc) + 72 + 9.92 * min(ya, yc), max(xa + la, xc + lc) - 72 + 9.92 * max(ya, yc)
    def _fails():
        prev, bad = -1e18, []
        for i, (u, a, c) in enumerate(_T):
            lo, hi = _iv(a, c); v = max(lo, prev + 400)
            if v > hi: bad.append(i)
            else: prev = v
        return bad
    def _free(b, y):
        x, _, l = BX[b]
        return all(not (x - 144 < xo + lo_ and xo - 144 < x + l and y - 144 < yo + DEP[o] and yo - 144 < y + DEP[b]) for o, (xo, yo, lo_) in BX.items() if o != b)
    y0 = {b: BX[b][1] for b in BX}; moves = 0
    if os.environ.get("SLD_ORDERKEY") == "dump":
        for u, a, c in _T: print(f"  {u['P'].get('Name') or u['defn']:8s} src {_SU[u['id']]['x']:5d},{_SU[u['id']]['y']:5d}  {a:12s} y {BX[a][1]:5d} x {BX[a][0]:5d}  {c:12s} y {BX[c][1]:5d} x {BX[c][0]:5d}")
        sys.exit(3)
    for it in range(400):
        bad = _fails()
        if not bad: break
        u, a, c = _T[bad[0]]; best = None
        for b in (a, c):
            for k in range(1, 80):
                for sgn in (-1, 1):
                    y = BX[b][1] + sgn * 54 * k
                    if y < 360 or not _free(b, y): continue
                    old = BX[b][1]; BX[b][1] = y; nb = _fails(); BX[b][1] = old
                    sc = (len(nb), (nb[0] if nb else 10 ** 6) * -1, k)
                    if best is None or sc < best[0]: best = (sc, b, y)
        if best is None or best[0][0] >= len(bad) and -best[0][1] <= bad[0]: print(f"SLD_ORDERKEY: busbar search stuck at {u['P'].get('Name')} ({len(bad)} left)"); break
        BX[best[1]][1] = best[2]; moves += 1
    print(f"SLD_ORDERKEY: busbar moves {moves}; branches out of order (route model): {len(_fails())}; "
          + ", ".join(f"{b} {BX[b][1] - y0[b]:+d}" for b in BX if BX[b][1] != y0[b]))
CAND = {}
for u, a, c in BRA:
    CAND[u["id"]] = [q for q in cands(a, c, u["defn"] == "master:xfmr-3p2w") if not any(bar_hit(s_, (a, c)) for s_ in segs(q))]   # never across a busbar (PSCAD splices)
    if not CAND[u["id"]] and BX[a][1] != BX[c][1]:          # a busbar lies between: detour around its end (5 segments)
        ya, yc = BX[a][1], BX[c][1]; dn = yc > ya; det = []
        for b, (x, y, l) in BX.items():
            if b in (a, c) or not (min(ya, yc) < y < max(ya, yc)): continue
            for xd in (x + l + 108, x - 108):
                for xa in taps(a, dn)[::2]:
                    for xc in taps(c, not dn)[::2]:
                        y1 = sn((ya + y) / 2); y2 = sn((y + yc) / 2)
                        if dn and y + DEP[b] + 72 < yc - 90: y2 = sn(max(y2, y + DEP[b] + 72))   # below the bar's equipment
                        det.append([(xa, ya), (xa, y1), (xd, y1), (xd, y2), (xc, y2), (xc, yc)])
        CAND[u["id"]] = [q for q in det if not any(bar_hit(s_, (a, c)) for s_ in segs(q))]
    clean = [q for q in CAND[u["id"]] if not any(zone_hit(s_) for s_ in segs(q))]   # never through an equipment / link zone
    if not clean:                                           # wider detours: down / up to free levels, across at free x
        ya, yc = BX[a][1], BX[c][1]; lo_, hi_ = min(ya, yc), max(ya, yc)
        xs_ = sorted({sn(v) for b_, (x_, y_, l_) in BX.items() for v in (x_ - 108, x_ + l_ + 108, x_ - 216, x_ + l_ + 216)})
        lv = [sn(v) for v in range(int(lo_ - 900), int(hi_ + 900), 54)]
        for sa in (True, False):
            for sc in (True, False):
                for xa in taps(a, sa)[::3]:
                    for xc in taps(c, sc)[::3]:
                        for y1 in lv:
                            if not ((y1 - ya > 90) if sa else (ya - y1 > 90)): continue
                            for y2 in lv:
                                if not ((y2 - yc > 90) if sc else (yc - y2 > 90)): continue
                                for xd in xs_:
                                    q = [(xa, ya), (xa, y1), (xd, y1), (xd, y2), (xc, y2), (xc, yc)]
                                    if not any(bar_hit(s_, (a, c)) or zone_hit(s_) for s_ in segs(q)): clean.append(q)
                        if len(clean) > 400: break
                    if len(clean) > 400: break
    if clean: CAND[u["id"]] = clean
    else: print("note: no zone-free route for", u["P"].get("Name") or u["P"].get("NAME"), a, c)
    if not CAND[u["id"]]: raise SystemExit(f"no route candidate for {u['P'].get('Name')} {a}-{c}")
for it in range(4):
    for u, a, c in BRA:
        if u["id"] in ROUTES:
            pl = ROUTES.pop(u["id"]); used[(a, side(pl, 0))].discard(pl[0][0]); used[(c, side(pl, 1))].discard(pl[-1][0])
        others = [s for q in ROUTES.values() for s in segs(q)]
        okc = [q for q in CAND[u["id"]] if (q[0][1] == q[1][1] and len(q) == 2) or (ok_tap(a, q[0][0], side(q, 0)) and ok_tap(c, q[-1][0], side(q, 1)))]
        if not okc:                                         # crowded bar: allow taps one grid pair apart
            okc = [q for q in CAND[u["id"]] if (q[0][1] == q[1][1] and len(q) == 2) or (all(abs(q[0][0] - v) >= 36 for v in used[(a, side(q, 0))]) and all(abs(q[-1][0] - v) >= 36 for v in used[(c, side(q, 1))]))]
        if not okc: raise SystemExit(f"no free taps for {u['P'].get('Name')} {a}-{c}")
        best = min(okc, key=lambda q: cost(q, others, a, c)); ROUTES[u["id"]] = best; used[(a, side(best, 0))].add(best[0][0]); used[(c, side(best, 1))].add(best[-1][0])
ncross = sum(bool(cross(s, t)) for i, (k1, q1) in enumerate(ROUTES.items()) for k2, q2 in list(ROUTES.items())[i + 1:] for s in segs(q1) for t in segs(q2))
print("routes", len(ROUTES), "crossings", ncross, "bar hits", sum(bar_hit(s, ()) for q in ROUTES.values() for s in segs(q)) - 2 * len(ROUTES) * 0)
# ---------------------------------------------------------------------------------------------------------------------------
# 4. emit Main
# ---------------------------------------------------------------------------------------------------------------------------
TPL = {d: next(u["raw"] for u in P.us if u["defn"] == d) for d in ("master:datalabel", "master:ground", "master:annotation")}
TPL["nodelabel"] = next(u["raw"] for u in P.us if u["defn"] == "master:nodelabel" and u["P"].get("MeasV") == "0")
BUSRAW = next(w["raw"] for w in P.ws if w["kind"] == "Bus")
def set_hdr(raw, x, y, orient=None, newid_=False):
    h = re.match(r"<(User|Wire) [^>]*>", raw).group(0); h2 = re.sub(r' x="-?\d+"', f' x="{x}"', h, count=1); h2 = re.sub(r' y="-?\d+"', f' y="{y}"', h2, count=1)
    if orient is not None: h2 = re.sub(r' orient="\d+"', f' orient="{orient}"', h2, count=1)
    if newid_: h2 = re.sub(r' id="\d+"', f' id="{newid()}"', h2, count=1)
    return raw.replace(h, h2, 1)
def setp(raw, k, v): return re.sub(rf'<param name="{k}" value="[^"]*" />', f'<param name="{k}" value="{v}" />', raw, count=1)
def esc(t): return t.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
KEY = [10 ** 6]                                            # node-order key of the Main items being emitted (SLD_NODEORDER)
class KList(list):
    def append(s, x): super().append((KEY[0], len(s), x))
    def texts(s, keyed): return [x for k, i, x in (sorted(s) if keyed else s)]
class Pg:
    def __init__(s, name): s.name = name; s.xml = KList(); s.occ = []; s.xmax = 0; s.segs = []
    def user(s, raw, x, y, orient=None): s.xml.append(set_hdr(raw, x, y, orient))
    def dl(s, name, x, y): s.xml.append(setp(set_hdr(TPL["master:datalabel"], x, y, newid_=True), "Name", name))
    def nl(s, name, x, y): s.xml.append(setp(set_hdr(TPL["nodelabel"], x, y, newid_=True), "Name", name))
    def gnd(s, x, y): s.xml.append(set_hdr(TPL["master:ground"], x, y, newid_=True))
    def ann(s, x, y, t1, t2=""):
        r = setp(setp(set_hdr(TPL["master:annotation"], x, y, newid_=True), "AL1", esc(t1)), "AL2", esc(t2)); s.xml.append(r)
    def wire(s, pts):
        pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if len(pts) < 2: return
        x0, y0 = pts[0]; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; s.segs += list(zip(pts, pts[1:]))
        vs = "".join(f'<vertex x="{p[0] - x0}" y="{p[1] - y0}" />' for p in pts)
        s.xml.append(f'<Wire classid="WireOrthogonal" id="{newid()}" name="" x="{x0}" y="{y0}" w="{max(xs) - min(xs) + 10}" h="{max(ys) - min(ys) + 10}" orient="0" disable="false">{vs}</Wire>')
    def bus(s, name, x, y, l, raw=None):
        r = raw or re.sub(r' id="\d+"', f' id="{newid()}"', BUSRAW, count=1)
        r = re.sub(r'<vertex x="-?\d+" y="-?\d+" /><vertex x="-?\d+" y="-?\d+" />', f'<vertex x="0" y="0" /><vertex x="{l}" y="0" />', r, count=1)
        r = re.sub(r' w="\d+"', f' w="{l + 10}"', r, count=1); s.xml.append(setp(set_hdr(r, x, y), "Name", name)); s.segs.append(((x, y), (x + l, y)))
    def radio(s, name, x, y, tx, source=""):
        s.xml.append(f'<User classid="UserCmp" name="" defn="master:radiolink" id="{newid()}" x="{x}" y="{y}" w="141" h="23" z="-1" orient="0" link="-1" layer="" q="4" disable="false">'
                     f'<paramlist link="-1" name="" crc="0"><param name="Source" value="{"" if tx else source}" /><param name="Name" value="{name}" /><param name="dim" value="{DIM.get(name, 1)}" />'
                     f'<param name="Mode" value="{1 if tx else 0}" /><param name="Type" value="0" /><param name="Min" value="-1.0" /><param name="Max" value="1.0" /><param name="rank" value="0" />'
                     f'<param name="rccon" value="0" /><param name="caption" value="$(Name) [$(Rank)]" /></paramlist></User>')
DIM = {u["P"]["VName"]: 3 for u in KEEPNL if u["P"].get("MeasV") == "1"}   # bus voltage meters give 3 phases
MAIN = Pg("Main"); PAGES = {m: Pg(m) for m in CL.MODULES}
USED = collections.defaultdict(set)                         # page -> signal names used (read) there
DRV = {}                                                    # signal name -> page that drives it
PARAM_IN = {("v2:varrlc0", k) for k in ("R", "L", "CV", "CF")} | {("master:breaker3", "NAME"), ("v2:divcab", "W")}
PARAM_OUT = {("master:breaker3", "BP"), ("master:breaker3", "BQ")}
ALLSIG = set().union(*DL.values())
def param_refs(pg, u):
    for k, v in u["P"].items():
        if v in ALLSIG and (u["defn"], k) in PARAM_IN: USED[pg.name].add(v)
        if v in ALLSIG and (u["defn"], k) in PARAM_OUT: DRV[v] = pg.name
    if u["defn"] == "master:nodelabel" and u["P"].get("MeasV") == "1" and u["P"].get("VName") in ALLSIG: DRV[u["P"]["VName"]] = pg.name
def raw_ports(u):
    """port offsets of the definition at orient 0 (PORTS are stored with the source orientation)"""
    return [(n, md, *X.xform(*(dx, dy), (4 - U[u["id"]]["orient"]) % 4), r) if U[u["id"]]["orient"] in (1, 2, 3) else (n, md, dx, dy, r) for n, md, dx, dy, r in PORTS[u["id"]]]
STUB = int(os.environ.get("SLD_STUB", 72))                 # PSCAD centres a datalabel's text on its point: the label sits at the end
def place(pg, u, x, y, o, skip=(), nostub=()):              # of a stub pointing away from the block, so the text clears the symbol
    """component at (x, y) with orientation o; grounds, rail labels and datalabels (on stubs) on its other ports"""
    pg.user(u["raw"], x, y, o)
    for n, md, dx, dy, r in raw_ports(u):
        if n in skip: continue
        px, py = X.xform(dx, dy, o); qx, qy = px, py; px += x; py += y
        if md == 3:
            e = enet(r)
            if e == "GND": pg.gnd(px, py)
            elif e in ("RAILP", "RAILN"): pg.nl(e, px, py)
        elif sig(r):
            if STUB and n not in nostub and (qx or qy):
                sx, sy = ((STUB if qx > 0 else -STUB), 0) if abs(qx) >= abs(qy) else (0, (36 if qy > 0 else -36))
                pg.wire([(px, py), (px + sx, py + sy)]); pg.dl(sig(r), px + sx, py + sy)
            else: pg.dl(sig(r), px, py)
            (DRV.__setitem__(sig(r), pg.name) if md == 2 else USED[pg.name].add(sig(r)))
            if md == 1 and sig(r) in OUTPASS.get(pg.name, ()): pg.xml[-1] = pg.xml[-1][:2] + (setp(pg.xml[-1][2], "Name", sig(r) + "_s"),)
    param_refs(pg, u)
TITLES = {b: g["title"] for b, g in GEO.items()}
if os.environ.get("SLD_KEEPMAIN"):                         # diagnostic variant (S36 speed test): source Main electrical layer verbatim
    EP = {(x, y) for uid in P.E for x, y, n, md in X.uports(case, U[uid])}
    for u in P.us:
        if u["id"] in P.E or (u["defn"] == "master:datalabel" and (u["x"], u["y"]) in EP):
            MAIN.xml.append(u["raw"])
            if u["id"] in P.E:
                param_refs(MAIN, u)
                for n, md, dx, dy, r in PORTS[u["id"]]:
                    if md in (1, 2) and sig(r): (DRV.__setitem__(sig(r), "Main") if md == 2 else USED["Main"].add(sig(r)))
    for w in P.ws: MAIN.xml.append(w["raw"])
    ROUTES = {}; EQPOS = {}; NODEORD = []
else:
    BUSNAME = {}
    for r, w in BUSW.items(): BUSNAME[enet(r)] = (w["name"], w["raw"])
    for r, ns in NODELAB.items():
        e = enet(r)
        if e in GEO and e not in BUSNAME: BUSNAME[e] = (next(n for n in sorted(ns) if (n[2:] if n.startswith("B_") else n) == e), None)
    # EMTDC numbers the network nodes in the XML order of the items that first touch them, and the numbering sets the fill-in of
    # the network matrix (refactorised at every converter switching). SLD_NODEORDER = the node order of the source build (from its
    # Main.dta, node_order.py): Main items are written in that order, so the readable case gets the source's numbering.
    NODEORD = [l.strip() for l in open(os.environ["SLD_NODEORDER"]) if l.strip()] if os.environ.get("SLD_NODEORDER") else []
    def nname(e, uid=None):
        if e in GEO: return BUSNAME[e][0]
        if e.startswith("int:"):
            r = next((r for nn, md, dx, dy, r in PORTS[uid] if md == 3 and enet(r) == e), None) if uid else None
            ns = sorted(NODELAB.get(r, set())) if r is not None else []
            return ns[0] if ns else "NT"
        return e
    def rank(names):
        rs = [NODEORD.index(n) for n in names if n in NODEORD and n != "GND"]
        return min(rs) if rs else 10 ** 5
    def setkey(uids):
        KEY[0] = rank([nname(e, uid) for uid in uids for n, e in eports(uid)]) if NODEORD else 10 ** 6
    for b in BX:                                                # busbars with their titles
        x, y, l = BX[b]; KEY[0] = rank([BUSNAME[b][0]]) if NODEORD else 10 ** 6
        MAIN.bus(BUSNAME[b][0], x, y, l, BUSNAME[b][1]); MAIN.ann(x, y - 90, TITLES[b])     # title clear of the bus-voltage tags
    nl_i = collections.Counter()
    for u in sorted(KEEPNL, key=lambda u: ORDER[u["id"]]):      # measuring node labels sit on their busbar (left end)
        b = enet(P.uf.f((u["x"], u["y"]))); nl_i[b] += 1; x, y, l = BX[b]
        KEY[0] = rank([BUSNAME[b][0]]) if NODEORD else 10 ** 6; MAIN.user(u["raw"], x + 18 * nl_i[b], y, 0); param_refs(MAIN, u)
    EQPOS = {}; VDROP = {}
    if os.environ.get("SLD_ORDERKEY"):                          # sec 18: varrlc order changes the arithmetic; PSCAD orders them by x + K*y
        base = {}
        for b in BX:
            x, y, l = BX[b]; cx = x + 36
            for u in eq_list(b):
                if u["defn"] == "master:varrlc" and u["defn"] in KIND:
                    n, dx, dy = term(u, b); base[u["id"]] = (cx + 54, y + 72 if n == "A" else y + 108)
                cx += hang_w(u)
        prev = None
        for uid in sorted(base, key=lambda v: U[v]["x"] + 9.92 * U[v]["y"]):
            bx_, by_ = base[uid]; e = 0
            while prev is not None and not all(bx_ + K_ * (by_ + e) > p_ + 18 for K_, p_ in zip((9.86, 9.92, 9.99), prev)): e += 18
            VDROP[uid] = e; prev = [bx_ + K_ * (by_ + e) for K_ in (9.86, 9.92, 9.99)]
        print("SLD_ORDERKEY: varrlc extra drops:", {U[k]["P"].get("Name"): v for k, v in VDROP.items() if v})
    for b, lst in ((b, eq_list(b)) for b in BX):
        x, y, l = BX[b]; cx = x + 36
        for u in lst:
            w = hang_w(u); d = u["defn"]; setkey([u["id"]] + ([CHAIN[u["id"]]] if u["id"] in CHAIN else []))
            if d in KIND:                                       # vertical two-terminal: A on the drop, B below (orient 1)
                xt = cx + 54; n, dx, dy = term(u, b); o = 1 if n == "A" else 3
                ox, oy = xt, y + 72
                if n != "A": oy = y + 108
                oy += VDROP.get(u["id"], 0)
                MAIN.wire([(xt, y), (xt, oy if n == "A" else oy - 36)]); place(MAIN, u, ox, oy, o)
            elif d == "master:breaker3":                        # chain: breaker (vertical) + unit behind it
                xt = cx + w - 36; unit = U[CHAIN[u["id"]]]; n, dx, dy = term(u, b)
                o = 3 if n == "N1" else 1                       # bus-side port on top
                by = y + 108; MAIN.wire([(xt, y), (xt, by - 36)]); place(MAIN, u, xt, by, o)
                un, udx, udy = next((nn, dx_, dy_) for nn, md, dx_, dy_, r in raw_ports(unit) if md == 3)
                ux, uy = xt - 36 - udx, by + 144 - udy
                MAIN.wire([(xt, by + 36), (xt, by + 144), (xt - 36, by + 144)]); place(MAIN, unit, ux, uy, 0)
                ie = next(e for nn, e in eports(u["id"]) if e.startswith("int:"))           # keep the source's node name (P_M1 ..)
                nm_ = sorted(NODELAB.get(next(r for nn, md, dx_, dy_, r in PORTS[u["id"]] if md == 3 and enet(r) == ie), set()))
                if nm_: MAIN.nl(nm_[0], xt, by + 144)
            else:
                n, dx, dy = next((nn, dx_, dy_) for nn, md, dx_, dy_, r in raw_ports(u) if md == 3 and enet(r) == b)
                if dx > 0:                                      # terminal on the right: body left of the drop
                    xt = cx + w - 36; py = y + 144; ox, oy = xt - 36 - dx, py - dy
                    MAIN.wire([(xt, y), (xt, py), (xt - 36, py)])
                else:                                           # terminal on the left (meter): body right of the drop
                    xt = cx + 18; py = y + 108; ox, oy = xt + 36 - dx, py - dy
                    MAIN.wire([(xt, y), (xt, py), (xt + 36, py)])
                place(MAIN, u, ox, oy, 0, skip=(n,))
            EQPOS[u["id"]] = (cx, y); cx += w
    def br_at(u, pl, k, cpos=None):                            # element of branch u on straight run k of its route, centred at cpos
        e = dict(eports(u["id"])); A, B = pl[k], pl[k + 1]; hor = A[1] == B[1]
        n1 = "N1" if "N1" in e else "N1:Dim"; n2 = "N2" if n1 == "N1" else "N2:Dim"
        fwd = (B[0] > A[0]) if hor else (B[1] > A[1])           # route runs from the N1 bus (a) to the N2 bus (c)
        p1 = dict((n, (dx, dy)) for n, md, dx, dy, r in raw_ports(u))
        if hor: o = 0 if (p1[n1][0] < p1[n2][0]) == fwd else 2
        else:
            o = 1 if (X.xform(*p1[n1], 1)[1] < X.xform(*p1[n2], 1)[1]) == fwd else 3
            if u["defn"] == "master:xfmr-3p2w": return None
        q1, q2 = X.xform(*p1[n1], o), X.xform(*p1[n2], o)
        c0 = cpos if cpos is not None else ((A[0] + B[0]) / 2 if hor else (A[1] + B[1]) / 2)
        if hor: mx = sn(c0 - (q1[0] + q2[0]) / 2); my = A[1] - q1[1]
        else: mx = A[0] - q1[0]; my = sn(c0 - (q1[1] + q2[1]) / 2)
        P1, P2 = (mx + q1[0], my + q1[1]), (mx + q2[0], my + q2[1])
        lo, hi = (min(A[0], B[0]), max(A[0], B[0])) if hor else (min(A[1], B[1]), max(A[1], B[1]))
        for P_ in ((P1, P2) if cpos is not None else ()):    # both terminals inside the run, clear of its corners
            v = P_[0] if hor else P_[1]
            if not (lo + 36 <= v <= hi - 36 or (v in (lo, hi) and (P_ == A or P_ == B))): return None
        return mx, my, o, n1, n2, P1, P2
    PICK = {}; REMWIN = {}; XROW = []
    ORDTYPES = os.environ.get("SLD_ORDTYPES", "master:xfmr-3p2w").split(",")   # sec 18: pi_section order does not change the arithmetic
    if os.environ.get("SLD_ORDERKEY") and not SHUNT:            # S36-sld sec 15: PSCAD orders these blocks by x + K*y
        KK = (9.86, 9.92, 9.99); SU = {v["id"]: v for v in P.us}
        def kk(x, y): return [x + K_ * y for K_ in KK]
        tgt = sorted([u for u, a, c in BRA if u["defn"] in ORDTYPES], key=lambda u: SU[u["id"]]["x"] + 9.92 * SU[u["id"]]["y"])
        prev, boxes = None, []
        RNG = {}                                                # key range of each branch over every route candidate (diagnostic)
        for u in tgt:
            ks = [br_at(u, q, k, cp) for q in CAND[u["id"]] for k in range(len(q) - 1)
                  for cp in range(int(min(q[k][0] if q[k][1] == q[k + 1][1] else q[k][1], q[k + 1][0] if q[k][1] == q[k + 1][1] else q[k + 1][1])),
                                  int(max(q[k][0] if q[k][1] == q[k + 1][1] else q[k][1], q[k + 1][0] if q[k][1] == q[k + 1][1] else q[k + 1][1])) + 1, 54)]
            ks = [r[0] + 9.92 * r[1] for r in ks if r]; RNG[u["id"]] = (min(ks), max(ks)) if ks else None
        best_end = []                                           # longest chain in target order with increasing picks (DP on min end key)
        for i, u in enumerate(tgt):
            lo, hi = RNG[u["id"]]; e = lo; prv = [j for j in range(i) if best_end[j][1] is not None and best_end[j][1] + 18 < hi]
            if prv: j = max(prv, key=lambda j: (best_end[j][0], -best_end[j][1])); best_end.append((best_end[j][0] + 1, max(lo, best_end[j][1] + 18)))
            else: best_end.append((1, lo))
        print(f"SLD_ORDERKEY diagnostic: {len(tgt)} branches, longest orderable chain over all route candidates: {max(c for c, e in best_end)}")
        print("  target order with key ranges:", " ".join(f"{u['P'].get('Name')}[{RNG[u['id']][0]:.0f},{RNG[u['id']][1]:.0f}]" for u in tgt))
        if os.environ.get("SLD_ORDERKEY") == "diag": sys.exit(3)
        CANDS = []                                              # per branch in target order: [(keys at K = 9.8 / 9.92 / 10.05, k, cp, r)]
        for u in tgt:
            pl = ROUTES[u["id"]]; cand = []
            for k in range(len(pl) - 1):
                A, B = pl[k], pl[k + 1]; hor = A[1] == B[1]; lo, hi = sorted((A[0], B[0]) if hor else (A[1], B[1]))
                for cp in range(int(lo), int(hi) + 1, G):
                    r = br_at(u, pl, k, cp)
                    if r: cand.append((kk(r[0], r[1]), k, cp, r))
            CANDS.append(sorted(cand, key=lambda c: c[0][1]))
        def after(c, prev): return prev is None or all(x > y + 18 for x, y in zip(c[0], prev))
        best = []                                               # longest chain: best[i] = (length, end candidate, back pointer)
        for i, cs in enumerate(CANDS):
            bi = None
            for c in cs:
                if any(abs(c[3][0] - CANDS[j][0][3][0]) < 0 for j in ()): continue
                L, back = 1, None
                for j in range(i):
                    if best[j] and after(c, best[j][1][0]) and best[j][0] + 1 > L: L, back = best[j][0] + 1, j
                if bi is None or L > bi[0] or (L == bi[0] and c[0][1] < bi[1][0][1]): bi = (L, c, back)
            best.append(bi)
        i = max(range(len(best)), key=lambda j: best[j][0] if best[j] else 0); chain = {}
        while i is not None: chain[i] = best[i][1]; i = best[i][2]
        boxes = []
        for i, u in enumerate(tgt):
            if i in chain:
                c = chain[i]; PICK[u["id"]] = c[1:]; boxes.append(c[3][:2])
        REMOTE = [(i, u) for i, u in enumerate(tgt) if i not in chain]
        print(f"SLD_ORDERKEY: {len(chain)} of {len(tgt)} branch elements on their route; {len(REMOTE)} placed apart: "
              + ", ".join(u["P"].get("Name") or u["defn"] for i, u in REMOTE))
        REMWIN = {}                                             # key window of each apart element (between its chain neighbours)
        for i, u in REMOTE:
            lo_ = max([chain[j][0][1] for j in chain if j < i] + [-1e18]); hi_ = min([chain[j][0][1] for j in chain if j > i] + [1e18])
            REMWIN[u["id"]] = (i, lo_, hi_)
    for u, a, c in BRA:                                         # branches: element in the longest straight run of its route
        pl = ROUTES[u["id"]]; setkey([u["id"]])
        if SHUNT and u["defn"] == "master:xfmr-3p2w":           # sec 18: transformers join the shunt row (their order matters too)
            XROW.append(u); REMWIN[u["id"]] = None
        if u["id"] in REMWIN:                                   # placed apart: a tagged stub at each busbar, element below
            for q in (pl[:2], pl[::-1][:2]):
                (x0, y0), (x1, y1) = q; d = max(abs(x1 - x0), abs(y1 - y0)) or 1; L_ = min(72, d)
                ex, ey = x0 + (x1 - x0) * L_ // d, y0 + (y1 - y0) * L_ // d
                MAIN.wire([(x0, y0), (ex, ey)]); MAIN.ann(ex, ey + 18, f"{'transformer' if u['defn'] == 'master:xfmr-3p2w' else 'line'} {u['P'].get('Name') or ''}", "model in the top row (node labels)" if REMWIN[u["id"]] is None else "model placed apart (same name)")
            continue
        if u["id"] in PICK: k, cp, r = PICK[u["id"]]
        else:
            k = max(range(len(pl) - 1), key=lambda i: (u["defn"] != "master:xfmr-3p2w" or pl[i][1] == pl[i + 1][1], abs(pl[i][0] - pl[i + 1][0]) + abs(pl[i][1] - pl[i + 1][1])))
            r = br_at(u, pl, k)
            if r is None: raise SystemExit(f"no element place for {u['P'].get('Name')}")
        mx, my, o, n1, n2, P1, P2 = r
        MAIN.wire(pl[:k + 1] + [P1]); MAIN.wire([P2] + pl[k + 1:]); place(MAIN, u, mx, my, o, skip=(n1, n2))
    # DC rail and other free components: a box at the top left
    fx, fy = 360, 360
    MAIN.ann(fx, fy - 54, "Shared DC rail of all RES plants (node labels RAILP / RAILN)")
    for u in FREE: setkey([u["id"]]); place(MAIN, u, fx + 90, fy + 36, 0); fx += 270
    def tie(nm, x, y, d, vert):                                 # sec 19: a short named busbar stub, not a node label: a label away from
        if vert: MAIN.wire([(x, y), (x, y + 36 * d)]); y += 36 * d   # the busbar makes EMTDC number the net in a later pass
        MAIN.bus(nm, x if d > 0 else x - 54, y, 54) if not vert else MAIN.bus(nm, x - 27, y, 54)
    if SHUNT:                                                   # sec 18: shunt row (same y: PSCAD orders them left to right)
        sx, sy = fx + 360, 216
        MAIN.ann(sx, sy - 126, "Bus shunts (pump loads RPump_*, shunt capacitors CSH_*), tied to their busbars by node labels;",
                 "kept in one row in the source's order: PSCAD orders their code by position, and that order is part of the arithmetic")
        for uid in sorted(SHUNT, key=lambda v: U[v]["x"] + 9.92 * U[v]["y"]):
            u, b = SHUNT[uid]; setkey([uid]); n, dx, dy = term(u, b)
            o = 1 if n == "A" else 3; px, py = X.xform(dx, dy, o)
            place(MAIN, u, sx, sy, o, skip=(n,)); tie(nname(b), sx + px, sy + py, 1 if py > 0 else -1, True)
            MAIN.ann(sx - 18, sy + 90, u["P"].get("Name", "")); sx += 162
        sx += 108
        for u in sorted(XROW, key=lambda v: U[v["id"]]["x"] + 9.92 * U[v["id"]]["y"]):   # transformers, same row, source order
            setkey([u["id"]]); e = dict(eports(u["id"])); p1 = dict((n, (dx, dy)) for n, md, dx, dy, r in raw_ports(u))
            n1 = "N1" if "N1" in e else "N1:Dim"; n2 = "N2" if n1 == "N1" else "N2:Dim"
            place(MAIN, u, sx, sy, 0, skip=(n1, n2))
            for n_ in (n1, n2): tie(nname(e[n_]), sx + p1[n_][0], sy + p1[n_][1], 1 if p1[n_][0] > 0 else -1, False)
            MAIN.ann(sx - 36, sy + 90, f"{nname(e[n1])} / {nname(e[n2])}"); sx += 270
    if any(v is not None for v in REMWIN.values()):              # sec 17: branch elements placed apart, at a free spot with their key
        pts_, segs_ = [], []
        for t_ in MAIN.xml.texts(False):
            h_ = re.match(r"<(User|Wire) [^>]*>", t_)
            if not h_: continue
            x_, y_ = int(X.attr(h_.group(0), "x")), int(X.attr(h_.group(0), "y")); pts_.append((x_, y_))
            vv = [(x_ + int(a_), y_ + int(b_)) for a_, b_ in re.findall(r'<vertex x="(-?\d+)" y="(-?\d+)"', t_)]
            segs_ += list(zip(vv, vv[1:]))
        W_ = max(p_[0] for p_ in pts_) + 360
        def clear(x, y):
            if any(abs(px - x) < 162 and abs(py - y) < 90 for px, py in pts_): return False
            for (a_, b_), (c_, d_) in segs_:
                if max(min(a_, c_), x - 162) <= min(max(a_, c_), x + 162) and max(min(b_, d_), y - 90) <= min(max(b_, d_), y + 90): return False
            return True
        last = None
        for uid in sorted([v for v in REMWIN if REMWIN[v] is not None], key=lambda v: REMWIN[v][0]):
            i_, lo_, hi_ = REMWIN[uid]; u = next(t[0] for t in BRA if t[0]["id"] == uid); pl = ROUTES[uid]
            lo_ = max(lo_, last if last is not None else -1e18); mid = pl[len(pl) // 2]; spot = None
            for y in range(360, 30000, 18):
                for x in range(360, W_, 54):
                    ks = kk(x, y)
                    if not all(lo_ + 18 * (1 + abs(9.92 - K_)) < k_ < hi_ - 18 for k_, K_ in zip(ks, KK)): continue
                    if all(k_ > l_ + 18 for k_, l_ in zip(ks, [lo_] * 3)) and clear(x, y):
                        d_ = abs(x - mid[0]) + abs(y - mid[1])
                        if spot is None or d_ < spot[0]: spot = (d_, x, y)
                if spot and y > spot[2] + 2000: break
            if spot is None: raise SystemExit(f"SLD_ORDERKEY: no free spot for {u['P'].get('Name')} in key window ({lo_:.0f}, {hi_:.0f})")
            _, x, y = spot; e = dict(eports(uid)); n1 = "N1" if "N1" in e else "N1:Dim"; n2 = "N2" if n1 == "N1" else "N2:Dim"
            place(MAIN, u, x, y, 0, skip=(n1, n2)); p1 = dict((n, (dx, dy)) for n, md, dx, dy, r in raw_ports(u))
            for n_ in (n1, n2): MAIN.nl(nname(e[n_]), x + p1[n_][0], y + p1[n_][1])
            MAIN.ann(x - 36, y - 54, f"line {u['P'].get('Name') or ''} (placed apart)"); pts_.append((x, y)); last = max(kk(x, y))
        print(f"SLD_ORDERKEY: {len(REMWIN)} branch elements placed apart")
    KEY[0] = 10 ** 6
json.dump({"bus": BX, "routes": ROUTES, "eq": EQPOS}, open(OUT + ".layout.json", "w"))
print("Main laid out; canvas", max(x + l for x, y, l in BX.values()), max(y + DEP[b] for b, (x, y, l) in BX.items()))
# ---------------------------------------------------------------------------------------------------------------------------
# 5. module pages: titled rows in signal-flow order
# ---------------------------------------------------------------------------------------------------------------------------
INS = {u["id"]: [sig(r) for n, md, dx, dy, r in PORTS[u["id"]] if md == 1 and sig(r)] for u in CTRL}
OUTS = {u["id"]: [sig(r) for n, md, dx, dy, r in PORTS[u["id"]] if md == 2 and sig(r)] for u in CTRL}
drv_of = {n: uid for uid, os_ in OUTS.items() for n in os_}
LEVEL = {}
def level(uid, stack=()):
    if uid in LEVEL: return LEVEL[uid]
    lv = 0
    for n in INS[uid]:
        d = drv_of.get(n)
        if d and d not in stack and d != uid: lv = max(lv, level(d, stack + (uid,)) + 1)
    LEVEL[uid] = lv; return lv
sys.setrecursionlimit(10000)
for u in CTRL: level(u["id"])
ROWORD = ["load voltage dependence", "DSO shedding", "rooftop PV band"]
def sections(m):
    blk = [u for u in CTRL if MOD[u["id"]] == m]
    if m in CL.ZONES:
        out = []
        for b in CL.ZONES[m][1]:
            rows = [(f"{TITLES.get(b, b)}: {r}", [u for u in blk if SEC[u["id"]] == (b, r)]) for r in ROWORD]
            out += [r for r in rows if r[1]]
        return out
    keys = list(dict.fromkeys(SEC[u["id"]][0] for u in sorted(blk, key=lambda u: ORDER[u["id"]])))
    return [(k, [u for u in blk if SEC[u["id"]][0] == k]) for k in keys]
def chain_order(blk):
    """chains in signal-flow order: from each block not fed by the section, follow its first consumer in the section"""
    ids = {u["id"] for u in blk}; done = set(); out = []
    cons = collections.defaultdict(list)
    for u in blk:
        for n in INS[u["id"]]:
            d = drv_of.get(n)
            if d in ids and d != u["id"]: cons[d].append(u)
    for u in blk:                                           # blk is sorted by level: sources first
        if u["id"] in done: continue
        ch = []; v = u
        while v is not None and v["id"] not in done:
            ch.append(v); done.add(v["id"]); v = next((w for w in cons[v["id"]] if w["id"] not in done), None)
        out.append(ch)
    return out
def extent(u):
    ps = [(dx, dy) for n, md, dx, dy, r in raw_ports(u)] or [(0, 0)]
    return min(p[0] for p in ps), max(p[0] for p in ps), min(p[1] for p in ps), max(p[1] for p in ps)
PAGEW = 4680; X0 = 720
for m in CL.MODULES:
    pg = PAGES[m]; y = 216
    pg.ann(X0, 90, m + ": " + CL.TITLE[m])
    for title, blk in sections(m):
        blk.sort(key=lambda u: (LEVEL[u["id"]], (OUTS[u["id"]] or [u["P"].get("Name", "")])[0], ORDER[u["id"]]))
        chains = chain_order(blk)
        pg.ann(X0, y + 18, title); y += 72; x = X0; rowh = 0; line = []
        def flush(line, y):
            h = max([e[3] - e[2] for u, e in line] + [36]) + 144
            xx = X0; pos = []
            for u, e in line:
                w = max(288, e[1] - e[0] + 252); pos.append((u, sn(xx + 108 - e[0]), sn(y + 54 - e[2]))); xx += w
            skip = collections.defaultdict(set); nost = collections.defaultdict(set)
            for (u1, x1, y1), (u2, x2, y2) in zip(pos, pos[1:]):   # signal flow to the next block at the same height: a wire
                outs_ = {sig(r): (dx, dy) for n, md, dx, dy, r in raw_ports(u1) if md == 2 and sig(r)}
                for n, md, dx, dy, r in raw_ports(u2):
                    if md == 1 and dx < 0 and sig(r) in outs_ and y1 + outs_[sig(r)][1] == y2 + dy:
                        pg.wire([(x1 + outs_[sig(r)][0], y1 + outs_[sig(r)][1]), (x2 + dx, y2 + dy)]); skip[u2["id"]].add(n); USED[pg.name].add(sig(r))
                        nost[u1["id"]] |= {nn for nn, md_, dx_, dy_, r_ in raw_ports(u1) if md_ == 2 and sig(r_) == sig(r)}; break
            for u, ox, oy in pos: place(pg, u, ox, oy, U[u["id"]]["orient"], skip=tuple(skip[u["id"]]), nostub=tuple(nost[u["id"]])); pg.xmax = max(pg.xmax, ox + 180)
            return y + sn(h)
        for ch in chains:                                   # one signal chain per line; short chains share a line
            wch = sum(max(288, extent(u)[1] - extent(u)[0] + 252) for u in ch)
            if line and (len(ch) >= 3 or x + wch > X0 + PAGEW): y = flush(line, y); line = []; x = X0
            for u in ch:
                e = extent(u); w = max(288, e[1] - e[0] + 252)
                if x + w > X0 + PAGEW and line: y = flush(line, y); line = []; x = X0
                line.append((u, e)); x += w
            if len(ch) >= 3: y = flush(line, y); line = []; x = X0
        if line: y = flush(line, y)
        y += 54
    pg.h = y
# ---------------------------------------------------------------------------------------------------------------------------
# 6. radio links between pages
# ---------------------------------------------------------------------------------------------------------------------------
ALLP = {"Main": MAIN, **PAGES}
undriven = sorted({n for p in ALLP for n in USED[p] if n not in DRV})
if undriven: print("names read but driven on no page (left as in the source):", undriven)
LINKS = os.environ.get("SLD_LINKS")                        # union of the radio links of all stages of a chain (make_stages.py)
if LINKS:
    for p, n in json.load(open(LINKS)):
        if n in DRV: USED[p].add(n)
        else: raise SystemExit(f"union link {n} on {p} has no driver in this stage")
TX = collections.defaultdict(set); RX = collections.defaultdict(set)
for p in ALLP:
    for n in USED[p]:
        if n in DRV and DRV[n] != p: RX[p].add((n, DRV[n])); TX[DRV[n]].add(n)
def rx_cell(pg, n, src, x, y):                             # [source page] name  ---  name   (wire under the caption)
    pg.radio(n, x, y, False, src); pg.wire([(x, y), (x, y + 18), (x + 234, y + 18), (x + 234, y)]); pg.dl(n, x + 234, y)
def tx_cell(pg, n, x, y):                                   # name  ---  [antenna] name
    pg.dl(n, x, y); pg.wire([(x, y), (x, y + 18), (x + 144, y + 18), (x + 144, y)]); pg.radio(n, x + 144, y, True)
def stubs(pg, x0, y0, rx, tx):
    y = y0
    if rx:
        pg.ann(x0, y, "inputs from other pages (radio links)"); y += 54
        for n, src in sorted(rx, key=lambda t: (t[1], t[0])): rx_cell(pg, n, src, x0, y); y += 54
    if tx:
        pg.ann(x0, y, "outputs to other pages (radio links)"); y += 54
        for n in sorted(tx): tx_cell(pg, n, x0, y); y += 54
    return y
TPL["import"] = re.search(r'<User [^>]*defn="master:import".*?</User>', case.T, re.S).group(0)
TPL["export"] = re.search(r'<User [^>]*defn="master:export".*?</User>', case.T, re.S).group(0)
def _port(n, x, mode):
    return (f'<Port id="{newid()}" classid="Port" x="{x}" y="0"><paramlist><param name="name" value="{n}" /><param name="internal" value="false" />'
            f'<param name="cond" value="true" /><param name="mode" value="{mode}" /><param name="datatype" value="3" /><param name="electype" value="0" />'
            f'<param name="dim" value="1" /></paramlist></Port>')
SMP_DEF = ('<Definition classid="UserCmpDefn" name="smpout" url="" view="false" instances="0" date="0" crc="0" id="1200000990" group="">'
           '<paramlist><param name="Description" value="Sampled after the network solution (DSOUT pass-through)" /></paramlist>'
           '<form name="Sampled after the network solution" w="280" h="200" splitter="50" commentlines="4"><category name="Configuration" visible="true">'
           '<parameter name="Name" desc="Name for Identification" type="Text" group="" helpmode="Overwrite" allowemptystr="true"><value /><cond type="Enable">true</cond>'
           '<help>Enter a name for identification</help><regex /><error_msg /></parameter><cond>true</cond></category></form>'
           '<script><segment name="Dsout" id="1072449990" classid="CoreSegment">      $OUT = $IN\n</segment>'
           '<segment name="FlyBy" id="1072449991" classid="CoreSegment">Sampled after the network solution\n\n:IN\nInput\n:OUT\nOutput (DSOUT)</segment></script>'
           '<graphics size="4">' + _port("IN", -36, 1) + _port("OUT", 36, 2) +
           '<Gfx classid="Graphics.Rectangle" id="1200000991" x="-27" y="-14" w="54" h="28"><paramlist><param name="color" value="Black" /><param name="dasharray" value="0" />'
           '<param name="thickness" value="0" /><param name="port" value="" /><param name="fill_style" value="0" /><param name="fill_fg" value="Black" /><param name="fill_bg" value="Black" />'
           '<param name="cond" value="true" /><param name="lock" value="false" /></paramlist></Gfx>'
           '<Gfx classid="Graphics.Line" id="1200000992" x="-36" y="0"><vertex x="0" y="0" /><vertex x="9" y="0" /><paramlist><param name="color" value="Black" /><param name="dasharray" value="0" /><param name="thickness" value="0" /><param name="port" value="" /><param name="cond" value="true" /><param name="lock" value="false" /></paramlist></Gfx>'
           '<Gfx classid="Graphics.Line" id="1200000993" x="27" y="0"><vertex x="0" y="0" /><vertex x="9" y="0" /><paramlist><param name="color" value="Black" /><param name="dasharray" value="0" /><param name="thickness" value="0" /><param name="port" value="" /><param name="cond" value="true" /><param name="lock" value="false" /></paramlist></Gfx>'
           '<Gfx classid="Graphics.Text" id="1200000994" x="0" y="4"><paramlist><param name="color" value="Black" /><param name="font_size" value="0" /><param name="anchor" value="0" />'
           '<param name="cond" value="true" /><param name="text" value="DSOUT" /><param name="full_font" value="Tahoma, 10world" /><param name="angle" value="0" /><param name="lock" value="false" /></paramlist></Gfx>'
           '<paramlist><param name="auto_sequence" value="1" /><param name="show_border" value="0" /><param name="monitor_bus_voltage" value="0" /><param name="show_grid" value="0" />'
           '<param name="show_signal" value="0" /><param name="show_terminals" value="0" /><param name="show_sequence" value="0" /><param name="show_virtual" value="0" /><param name="size" value="0" />'
           '<param name="orient" value="1" /><param name="layers" value="*" /><param name="virtual_filter" value="" /><param name="lock_style" value="3" /><param name="lock_cx" value="0" /><param name="lock_cy" value="0" /></paramlist>'
           '</graphics></Definition>')
def SMP_INST(x, y):
    return (f'<User classid="UserCmp" id="{newid()}" name="v2:smpout" x="{x}" y="{y}" w="54" h="28" z="-1" orient="0" defn="v2:smpout" link="-1" disable="false">'
            f'<paramlist name="" link="-1" crc="0"><param name="Name" value="" /></paramlist></User>')
def ie(pg, kind, n, x, y):                                  # module port inside the page: import (input) / export (output)
    pg.xml.append(setp(set_hdr(TPL[kind], x, y, newid_=True), "Name", n))
PIN_IN = {m: sorted({n for n, src in RX[m]}) for m in CL.MODULES}; PIN_OUT = {m: sorted(TX[m]) for m in CL.MODULES}
OUTTX = collections.defaultdict(set)                       # page -> names it transmits for the DSOUT radio feeds
if LINKMODE == "ports":
    for m in CL.MODULES:
        pg = PAGES[m]; y = 216
        if PIN_IN[m]:
            pg.ann(90, y, "inputs (module ports)"); y += 54
            for n in PIN_IN[m]:
                ie(pg, "import", n, 90, y); pg.wire([(126, y), (234, y)]); pg.dl(n, 234, y); y += 54
                if n in OUTPASS[m]:
                    # A module's DSOUT code gets its pin inputs as copied at its DSDYN call, one step old (PSCAD module rule,
                    # S36-sld sec 7). The DSOUT chain therefore reads the current value through a radio link (a global),
                    # sampled after the network solution: [radio from the driving page] -> smpout -> n_s.
                    pg.radio(n, 90, y, False, DRV[n]); pg.wire([(90, y), (90, y + 18), (306, y + 18), (306, y)])
                    pg.xml.append(SMP_INST(342, y)); pg.wire([(378, y), (450, y)]); pg.dl(n + "_s", 450, y)
                    OUTTX[DRV[n]].add(n); y += 72
        x = sn(pg.xmax + 216); y = 216
        if PIN_OUT[m]:
            pg.ann(x, y, "outputs (module ports)"); y += 54
            for n in PIN_OUT[m]: pg.dl(n, x, y); pg.wire([(x, y), (x + 108, y)]); ie(pg, "export", n, x + 72, y); y += 54
    for m in CL.MODULES:                                    # transmitters on a module page for the DSOUT radio feeds
        pg = PAGES[m]
        if OUTTX.get(m):
            x = sn(pg.xmax + 216) + 360; y = 216; pg.ann(x, y, "outputs read after the network solution (radio links)"); y += 54
            for n in sorted(OUTTX[m]): tx_cell(pg, n, x, y); y += 54
    TX = collections.defaultdict(set); RX = collections.defaultdict(set)
else:
    for m in CL.MODULES:
        stubs(PAGES[m], 90, 216, RX[m], set()); stubs(PAGES[m], sn(PAGES[m].xmax + 216), 216, set(), TX[m])
json.dump(sorted([p, n] for p in RX for n, src in RX[p]) + sorted([m, n] for m in CL.MODULES for n in PIN_IN[m]) + sorted(["Main", n] for m in CL.MODULES for n in PIN_OUT[m]), open(OUT + ".links.json", "w"))
print("radio links: tx", sum(map(len, TX.values())), "rx", sum(map(len, RX.values())), "| module pins in / out", {m: (len(PIN_IN[m]), len(PIN_OUT[m])) for m in CL.MODULES})
# Main: the radio links of each substation in a titled group under its equipment row
src_of = dict(RX["Main"]); have = {("rx", n) for n in src_of} | {("tx", n) for n in TX["Main"]}
grouped = {x for g in GROUP.values() for x in g}
if LINKMODE == "radio" and have != grouped: raise SystemExit(f"Main links not grouped as planned: missing {sorted(have - grouped)[:6]} extra {sorted(grouped - have)[:6]}")
for b, g in [(b, g) for b, g in GROUP.items() if g]:
    if b == "DC": x0, y0, nc = 360, 594, 3
    else: x0, y0, nc = BX[b][0] + 36, BX[b][1] + EQD, NCOL[b]
    pg = MAIN; pg.ann(x0, y0, f"radio links {TITLES[b].split('  ')[0] if b in TITLES else 'DC rail'}: inputs [from page] / outputs")
    RS = [s_ for q in ROUTES.values() for s_ in segs(q)] + MAIN.segs   # routes, busbars, drops and all other Main wires
    def free_cell(x, y):                                    # no route through the cell box
        return not any(max(min(a_[0], b_[0]), x - 18) <= min(max(a_[0], b_[0]), x + CW - 18) and max(min(a_[1], b_[1]), y - 18) <= min(max(a_[1], b_[1]), y + 36) for a_, b_ in RS)
    k = 0
    for kind, n in sorted(g, key=lambda t: (t[0] != "rx", t[1])):
        while True:
            x = x0 + (k % nc) * CW; y = y0 + 54 + (k // nc) * 54; k += 1
            if free_cell(x, y): break
        (rx_cell(pg, n, src_of[n], x, y) if kind == "rx" else tx_cell(pg, n, x, y))
def busbox(bs):
    xs = [BX[b][0] for b in bs if b in BX] + [BX[b][0] + BX[b][2] for b in bs if b in BX]; ys = [BX[b][1] for b in bs if b in BX]
    return min(xs), max(xs), min(ys), max(ys)
OCC = [(x - 36, y - 90, x + l + 36, y + DEP[b]) for b, (x, y, l) in BX.items()] + [(180, 180, 1600, 900)]
for q in ROUTES.values():
    for (a, b) in segs(q): OCC.append((min(a[0], b[0]) - 36, min(a[1], b[1]) - 36, max(a[0], b[0]) + 36, max(a[1], b[1]) + 36))
PINS = LINKMODE == "ports"; PP = 36; PTOP = 90                 # pin pitch, first pin below the title
def bsize(m):
    if not PINS: return 324, 126
    li = max([len(n) for n in PIN_IN[m]] + [0]); lo = max([len(n) for n in PIN_OUT[m]] + [0])
    return sn(max(324, 8 * (li + lo) + 90)), sn(PTOP + PP * max(len(PIN_IN[m]), len(PIN_OUT[m]), 1) + 18)
def free_spot(tx, ty, BW=324, BH=126, mx=0):
    for r in range(0, 6000, 36):
        for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, r), (r, -r), (-r, -r)):
            x, y = sn(tx + dx), sn(ty + dy)
            if x - mx < 180 or y < 180: continue
            if not any(x - mx < c and x + BW + mx > a and y < d and y + BH > b for a, b, c, d in OCC) and not any(
                    max(min(a_[0], b_[0]), x - mx - 36) <= min(max(a_[0], b_[0]), x + BW + mx + 36) and max(min(a_[1], b_[1]), y - 36) <= min(max(a_[1], b_[1]), y + BH + 36) for a_, b_ in MAIN.segs):
                OCC.append((x - mx - 36, y - 36, x + BW + mx + 36, y + BH + 36)); return x, y
    raise SystemExit("no free spot for a module block")
MPOS = {}
anchor = {m: busbox(CL.ZONES[m][1]) for m in CL.ZONES}
anchor.update({"FRANCE_TIE": busbox(["FR", "FR_S", "CAT"]), "MOROCCO_TIE": busbox(["MA_B", "MA", "MA_TIE"])})
for m in CL.MODULES:
    if m in anchor: a = anchor[m]; MPOS[m] = free_spot((a[0] + a[1]) / 2, (a[2] + a[3]) / 2, *bsize(m), mx=108 if PINS else 0)
sy = 900
for m in ("SCENARIO", "DEFENCE_PLAN", "RECORDERS"): MPOS[m] = free_spot(360, sy, *bsize(m), mx=108 if PINS else 0); sy = MPOS[m][1] + bsize(m)[1] + 108
if OUTTX.get("Main"):                                       # Main transmitters of the meter outputs read in module DSOUT code
    for m in CL.MODULES:
        ns_ = sorted(n for n in OUTPASS.get(m, ()) if DRV.get(n) == "Main")
        if not ns_: continue
        GW, GH = 360, 54 * len(ns_) + 72
        gx, gy = free_spot(MPOS[m][0] - GW - 144, MPOS[m][1], GW, GH)
        MAIN.ann(gx, gy, f"to {m} (read after the network solution)")
        for k, n in enumerate(ns_): tx_cell(MAIN, n, gx, gy + 54 + 54 * k)
# ---------------------------------------------------------------------------------------------------------------------------
# 7. write the case
# ---------------------------------------------------------------------------------------------------------------------------
def gfx_rect(x, y, w, h, color="Navy"):
    return (f'<Gfx classid="Graphics.Rectangle" id="{newid()}" x="{x}" y="{y}" w="{w}" h="{h}"><paramlist><param name="color" value="{color}" /><param name="dasharray" value="0" />'
            f'<param name="thickness" value="2" /><param name="port" value="" /><param name="fill_style" value="0" /><param name="fill_fg" value="Black" /><param name="fill_bg" value="Black" />'
            f'<param name="cond" value="true" /><param name="x" value="{x}" /><param name="y" value="{y}" /><param name="w" value="{w}" /><param name="h" value="{h}" /><param name="lock" value="false" /></paramlist></Gfx>')
def gfx_text(x, y, t, size=13, bold=False):
    return (f'<Gfx classid="Graphics.Text" id="{newid()}" x="{x}" y="{y}"><paramlist><param name="text" value="{esc(t)}" /><param name="anchor" value="-1" />'
            f'<param name="full_font" value="Tahoma, {size}world{", style=Bold" if bold else ""}" /><param name="angle" value="0" /><param name="color" value="Navy" /><param name="x" value="{x}" /><param name="y" value="{y}" />'
            f'<param name="cond" value="true" /><param name="lock" value="false" /></paramlist></Gfx>')
a0 = case.T.find('<Definition classid="UserCmpDefn" name="Main"'); a1 = case.T.find("</Definition>", a0)
mdef = case.T[a0:a1]; s0 = mdef.find("<schematic"); sp = mdef.find("</paramlist>", s0) + len("</paramlist>"); s1 = mdef.rfind("</schematic>")
CANVAS = mdef[s0:sp].replace('<param name="size" value="0" />', f'<param name="size" value="{os.environ.get("SLD_MODSIZE", "5")}" />', 1)
def wrap(t, n=46):
    out, cur = [], ""
    for w_ in t.split():
        if len(cur) + len(w_) + 1 > n and cur: out.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    return out + ([cur] if cur else [])
defs = []
if EXACT: defs.append(SMP_DEF)
SEQ = {}                                                   # SLD_SEQ = source case saved by PSCAD after a build: its sequence numbers z
if os.environ.get("SLD_SEQ"):
    _S = open(os.environ["SLD_SEQ"], encoding="utf-8").read()
    _M = re.search(r'<Definition [^>]*name="Main"[^>]*>.*?</Definition>', _S, re.S).group(0)
    SEQ = {i: int(z) for i, z in re.findall(r'<User [^>]*? id="(\d+)"[^>]*? z="(-?\d+)"', _M) if z != "-1"}
    CANVAS = CANVAS.replace('<param name="auto_sequence" value="1" />', '<param name="auto_sequence" value="0" />', 1)
def zseq(txt):
    """manual sequence: module inputs and their pass-throughs first (page order), the moved blocks in the source's order, outputs
    last; renumbered 10, 20, .. so every number in the module is unique (PSCAD: duplicates give an undefined order)"""
    if not SEQ: return txt
    heads = list(re.finditer(r'<User [^>]*>', txt)); rank = {}
    for k, mm in enumerate(heads):
        h = mm.group(0); i = re.search(r' id="(\d+)"', h).group(1); d = (re.search(r' defn="([^"]+)"', h) or [None, ""])[1]
        if i in SEQ: rank[k] = (2, SEQ[i], k)
        elif d == "master:import": rank[k] = (0, 0, k)
        elif d == "v2:smpout": rank[k] = (1, 0, k)
        elif d == "master:export": rank[k] = (3, 0, k)
        elif d == "master:radiolink": rank[k] = (0, 0, k) if 'name="Mode" value="0"' in h + txt[mm.end():mm.end() + 600].split("</User>")[0] else (3, 0, k)
        elif d not in ("master:datalabel", "master:annotation", "master:ground"): raise SystemExit(f"no sequence number for {d} {i}")
    znew = {k: 10 * (n + 1) for n, k in enumerate(sorted(rank, key=rank.get))}
    out, last = [], 0
    for k, mm in enumerate(heads):
        out.append(txt[last:mm.start()]); h = mm.group(0)
        out.append(re.sub(r' z="-?\d+"', f' z="{znew[k]}"', h, count=1) if k in znew else h); last = mm.end()
    return "".join(out) + txt[last:]
for m in CL.MODULES:
    BW, BH = bsize(m); lines = wrap(CL.TITLE[m], max(30, BW // 8))[:2 if PINS else 4]
    g = gfx_rect(0, 0, BW, BH) + gfx_text(9, 22, m, 15, True) + "".join(gfx_text(9, 46 + 20 * k, ln, 12) for k, ln in enumerate(lines))
    if PINS:
        for side, names in ((0, PIN_IN[m]), (BW, PIN_OUT[m])):
            for k, n in enumerate(names):
                py = PTOP + PP * k
                g += (f'<Port id="{newid()}" classid="Port" x="{side}" y="{py}"><paramlist><param name="name" value="{n}" /><param name="internal" value="false" />'
                      f'<param name="cond" value="true" /><param name="mode" value="{1 if side == 0 else 2}" /><param name="datatype" value="3" /><param name="electype" value="0" />'
                      f'<param name="dim" value="{DIM.get(n, 1)}" /></paramlist></Port>')
                X0_, Y0_ = MPOS[m]
                if side == 0: MAIN.wire([(X0_, Y0_ + py), (X0_ - 72, Y0_ + py)]); MAIN.dl(n, X0_ - 72, Y0_ + py)
                else: MAIN.wire([(X0_ + BW, Y0_ + py), (X0_ + BW + 72, Y0_ + py)]); MAIN.dl(n, X0_ + BW + 72, Y0_ + py)
    defs.append(f'<Definition classid="UserCmpDefn" name="{m}" id="{newid()}" group="" url="" version="" build="" crc="0" view="false" date="0">'
                f'<paramlist name=""><param name="Description" value="{esc(CL.TITLE[m])}" /></paramlist><form name="" w="320" h="400" splitter="60" />'
                f'<graphics viewBox="-200 -200 200 200" size="2">{g}<paramlist><param name="lock_style" value="3" /><param name="lock_cx" value="0" /><param name="lock_cy" value="0" /></paramlist></graphics>'
                f'{CANVAS}{zseq("".join(PAGES[m].xml.texts(False)))}</schematic></Definition>')
    MAIN.xml.append(f'<User classid="UserCmp" id="{newid()}" name="v2:{m}" x="{MPOS[m][0]}" y="{MPOS[m][1]}" w="40" h="40" z="-1" orient="0" defn="v2:{m}" link="-1" disable="false"><paramlist name="" link="-1" crc="0" /></User>')
_mx = MAIN.xml.texts(bool(NODEORD))
if os.environ.get("SLD_SRCORDER"):                         # real components in the source's XML order, before everything else
    def _k(ix):
        m_ = re.match(r'<User [^>]*? id="(\d+)"', ix[1]); return (0, ORDER[m_.group(1)]) if m_ and m_.group(1) in ORDER else (1, ix[0])
    _mx = [x for i, x in sorted(enumerate(_mx), key=_k)]
if os.environ.get("SLD_MAINSEQ"):
    # Main in manual sequence (S36-sld sec 7): the numbers PSCAD gave this readable case in an automatic build (saved with
    # build_probe.py --save), except that each DSOUT radio transmitter follows its meter directly (automatic sequencing moves
    # sinks to the bottom, after the module calls that read them).
    _R = open(os.environ["SLD_MAINSEQ"], encoding="utf-8").read()
    _RM = re.search(r'<Definition [^>]*name="Main"[^>]*>.*?</Definition>', _R, re.S).group(0)
    _ZM = {i: int(z) for i, z in re.findall(r'<User [^>]*? id="(\d+)"[^>]*? z="(-?\d+)"', _RM) if z != "-1"}
    _meter = {sig(r): u["id"] for u in ELEC for n_, md, dx, dy, r in PORTS[u["id"]] if md == 2 and sig(r)}
    def _mz(txt):
        h = re.match(r'<User [^>]*>', txt)
        if not h: return txt
        h = h.group(0); i = re.search(r' id="(\d+)"', h).group(1); z = _ZM.get(i)
        if 'defn="master:radiolink"' in h and 'name="Mode" value="1"' in txt:
            n_ = re.search(r'name="Name" value="([^"]*)"', txt).group(1)
            if _meter.get(n_) not in _ZM: raise SystemExit(f"no sequence number for the meter of transmitter {n_}")
            z = _ZM[_meter[n_]] + 1
        return txt.replace(h, re.sub(r' z="-?\d+"', f' z="{z}"', h, count=1), 1) if z is not None else txt
    _mx = [_mz(x) for x in _mx]
    _hd = mdef[:sp].replace('<param name="auto_sequence" value="1" />', '<param name="auto_sequence" value="0" />')
    if _hd == mdef[:sp]: raise SystemExit("Main canvas: auto_sequence not found")
    mdef = _hd + mdef[sp:]
newmain = mdef[:sp] + "".join(_mx) + mdef[s1:]
T2 = case.T[:a0] + newmain + "</Definition>" + "".join(defs) + case.T[a1 + len("</Definition>"):]
if os.environ.get("SLD_MAINSIZE") or os.environ.get("SLD_ORDERKEY"):   # sec 18: Main page size 5 (as PSCAD saves the source): on a smaller
    _a = T2.find('<Definition classid="UserCmpDefn" name="Main"'); _s = T2.find("<schematic", _a); _e = T2.find("</paramlist>", _s)   # page,
    _h = re.sub(r'<param name="size" value="\d+" />', f'<param name="size" value="{os.environ.get("SLD_MAINSIZE", "5")}" />', T2[_s:_e], count=1)
    T2 = T2[:_s] + _h + T2[_e:]                                # items past its edge wrap in PSCAD's electrical code order
open(OUT, "w", encoding="utf-8").write(T2)
print("written", OUT, "pages", 1 + len(CL.MODULES), "module heights", {m: PAGES[m].h for m in CL.MODULES})
# ---------------------------------------------------------------------------------------------------------------------------
# 8. hygiene of the written Main (S36): only busbar taps may touch inside a wire; no splice, no label on a wire
# ---------------------------------------------------------------------------------------------------------------------------
_c = X.Case(OUT); _us, _ws = _c.items("Main"); _uf, _pl, _tc = X.connect(_c, _us, _ws)
_bus = {w["id"] for w in _ws if w["kind"] == "Bus"}; _lab = {(u["x"], u["y"]) for u in _us if u["defn"] in ("master:datalabel", "master:radiolink")}
_bad = [(p, w) for p, w in _tc if str(w).startswith("splice:") or p in _lab or w not in _bus]
if _bad: os.replace(OUT, OUT + ".rejected"); raise SystemExit(f"layout hygiene: {len(_bad)} contacts on Main (e.g. {_bad[:3]}): written to {OUT}.rejected, change SLD_KX / SLD_KY")
print("layout hygiene OK")
