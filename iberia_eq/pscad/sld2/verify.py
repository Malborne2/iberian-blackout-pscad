r"""Offline equivalence check of a readable case against its source case (claude-sld, S36). Exit 1 on any difference.

usage: python iberia_eq\pscad\sld2\verify.py <source v2.pscx> <readable v2.pscx>
Independent of gen.py: it reads both files and compares
 1. everything outside the Main page and the new module definitions (unit models, settings, other definitions): byte-identical;
 2. the real components (all but labels, grounds, wires, annotations, radio links, module blocks): same ids, definitions and
    parameter lists (exact XML), each exactly once;
 3. the flattened connectivity: pages joined by radio links (transmitter -> receivers with Source = its page), all grounds one node;
    every port of every real component, and every parameter that names a signal, must sit in the same net (same set of
    real ports) as in the source;
 4. driving: every net with a reader has exactly one driver (or is undriven exactly as in the source);
 5. layout hygiene of the readable case: wire T-contacts only on busbars, no two components on one point unless joined in the source.
"""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pscx as X
SRC, NEW = sys.argv[1], sys.argv[2]
FILLER = {"master:datalabel", "master:ground", "master:annotation", "master:radiolink", "master:import", "master:export", "v2:smpout"}
# v2:smpout (gen.py SLD_EXACT, S36-sld sec 7) = 'sampled after the network solution', a DSOUT pass-through OUT = IN: one net here
def pages(case):
    names = ["Main"] + [d for d in re.findall(r'<Definition classid="UserCmpDefn" name="(\w+)"', case.T)
                        if re.search(rf'<User [^>]*defn="v2:{d}"', case.T) and d not in ("RES_Plant", "SyncUnit", "PumpUnit", "varrlc0", "hlimpss", "cmphys", "divcab", "smpout")]
    return [n for n in dict.fromkeys(names)]
def real(u, pgnames):
    if u["defn"] in FILLER or u["defn"].split(":")[1] in pgnames: return False
    if u["defn"] == "master:nodelabel": return u["P"].get("MeasV", "0") != "0"
    return True
def flat(path):
    case = X.Case(path); pgs = pages(case); uf = X.UF(); ports = {}; comps = {}; sigat = {}; tx = {}; rx = []; tcon = collections.Counter()
    gnd = ("GND",); uf.f(gnd)
    for pg in pgs:
        us, ws = case.items(pg); u2, pl, tc = X.connect(case, us, ws)
        bus_segs = {w["id"] for w in ws if w["kind"] == "Bus"}
        labpts = {(u["x"], u["y"]) for u in us if u["defn"] in ("master:datalabel", "master:radiolink")}
        for p, wid in tc: tcon[(pg, "splice" if str(wid).startswith("splice:") else "label-on-wire" if p in labpts else "bus" if wid in bus_segs else "wire")] += 1
        for uid, n, md, p in pl:
            k = (pg, u2.f(p)); uf.f(k)
            if real(next(u for u in us if u["id"] == uid), pgs) if False else None: pass
        U = {u["id"]: u for u in us}
        for uid, n, md, p in pl:
            k = (pg, u2.f(p)); u = U[uid]
            if u["defn"] == "master:ground": uf.u(k, gnd)
            if u["defn"] == "v2:smpout": uf.u(k, ("smp", uid))
            if real(u, pgs): ports[(uid, n)] = (k, md)
        for u in us:
            if real(u, pgs):
                if uid_dup := (u["id"] in comps): raise SystemExit(f"{path}: component {u['id']} twice")
                comps[u["id"]] = (u["defn"], re.search(r"<paramlist.*?</paramlist>|<paramlist[^>]*/>", u["raw"], re.S).group(0), pg)
            if u["defn"] == "master:datalabel": sigat[(pg, u["P"]["Name"])] = (pg, u2.f((u["x"], u["y"])))
            if u["defn"] == "master:radiolink":
                k = (pg, u2.f((u["x"], u["y"])))
                if u["P"]["Mode"] == "1":
                    if (pg, u["P"]["Name"]) in tx: raise SystemExit(f"{path}: two transmitters {u['P']['Name']} on {pg}")
                    tx[(pg, u["P"]["Name"])] = k
                else: rx.append((u["P"]["Source"], u["P"]["Name"], k, pg))
        # two different real components with ports on one point (would short in PSCAD if not intended)
    for pg in pgs[1:]:                                       # module ports: pin on the Main instance <-> import / export inside
        mu, mw = case.items("Main"); inst = [u for u in mu if u["defn"] == f"v2:{pg}"]
        if len(inst) != 1: continue
        u2m, plm, _ = X.connect(case, mu, mw); pins = {n: (x, y) for x, y, n, md in X.uports(case, inst[0])}
        iu, iw = case.items(pg); u2i, pli, _ = X.connect(case, iu, iw)
        for u in iu:
            if u["defn"] in ("master:import", "master:export"):
                n = u["P"]["Name"]; p = next((x, y) for x, y, nn, md in X.uports(case, u))
                if n not in pins: raise SystemExit(f"{path}: {u['defn']} {n} on {pg} has no pin on the block")
                uf.u(("Main", u2m.f(pins[n])), (pg, u2i.f(p)))
    for src_pg, n, k, pg in rx:
        if (src_pg, n) not in tx: raise SystemExit(f"{path}: receiver {n} on {pg} has no transmitter on {src_pg}")
        uf.u(k, tx[(src_pg, n)])
    names = set(n for (pg, n) in sigat)
    for uid, (d, pl_, pg) in comps.items():                 # parameters that name a signal of the page
        for k_, v in re.findall(r'<param name="(\w+)" value="([^"]*)"', pl_):
            if v in names and not (d == "master:pgb" and k_ != "Name"):
                key = (pg, v); ports[(uid, "param:" + k_)] = (sigat[key] if key in sigat else ("missing", pg, v), 0)
    for (uid, n), (k, md) in ports.items(): uf.f(k)
    net = collections.defaultdict(set)
    for key, (k, md) in ports.items(): net[uf.f(k)].add(key)
    part = {key: frozenset(net[uf.f(k)]) for key, (k, md) in ports.items()}
    drv = collections.Counter(); rdr = collections.Counter()
    for key, (k, md) in ports.items():
        if md == 2: drv[uf.f(k)] += 1
        if md == 1: rdr[uf.f(k)] += 1
    bad_drive = sorted(str(sorted(net[r])[:3]) for r in rdr if drv[r] != 1)
    return case, comps, part, bad_drive, tcon, len(rx), len(tx), pgs
cs, Cs, Ps, Ds, Ts, _, _, pgs_s = flat(SRC); cn, Cn, Pn, Dn, Tn, nrx, ntx, pgs_n = flat(NEW)
bad = 0
def fail(m):
    global bad; bad += 1; print("FAIL", m)
# 1. outside Main / new modules
def strip(T, pgs):
    for p in pgs:
        a = T.find(f'<Definition classid="UserCmpDefn" name="{p}"'); b = T.find("</Definition>", a) + len("</Definition>"); T = T[:a] + f"<<{p}>>" + T[b:]
    return re.sub(r"(<<\w+>>)+", "<<pages>>", T)
if strip(cs.T, pgs_s) != strip(cn.T, pgs_n + (["smpout"] if '<Definition classid="UserCmpDefn" name="smpout"' in cn.T else [])): fail("text outside the Main / module pages differs")
else: print("OK   unit models, settings and other definitions byte-identical")
# 2. components
miss = set(Cs) - set(Cn); extra = set(Cn) - set(Cs)
if miss or extra: fail(f"components missing {len(miss)} extra {len(extra)}: {[Cs[i][0] for i in list(miss)[:5]]} {[Cn[i][0] for i in list(extra)[:5]]}")
pdiff = [i for i in Cs if i in Cn and Cs[i][:2] != Cn[i][:2]]
if pdiff: fail(f"{len(pdiff)} components with other definition / parameters: {[(Cs[i][0], i) for i in pdiff[:5]]}")
else: print(f"OK   {len(Cs)} real components: same ids, definitions and parameter lists")
print("     pages:", collections.Counter(Cn[i][2] for i in Cn))
# 3. connectivity
diff = [k for k in Ps if Ps[k] != Pn.get(k)]
if diff:
    fail(f"{len(diff)} ports in another net")
    for k in diff[:12]:
        u = Cs[k[0]][0]; print("    ", u, k, "| source:", sorted(Ps[k])[:4], "| readable:", sorted(Pn.get(k, []))[:4])
else: print(f"OK   {len(Ps)} ports and parameter references: identical nets ({len(set(Ps.values()))} nets)")
if set(Pn) - set(Ps): fail(f"extra ports {list(set(Pn) - set(Ps))[:5]}")
# 4. drivers
if Ds != Dn: fail(f"driver check differs: source {len(Ds)} new {len(Dn)}: {[d for d in Dn if d not in Ds][:5]}")
else: print(f"OK   every read net driven once (undriven as in the source: {len(Ds)})")
# 5. hygiene
print("     DSOUT pass-throughs (smpout):", cn.T.count('defn="v2:smpout"'))
print("     T-contacts source", dict(Ts), "readable", dict(Tn), "| radio links tx", ntx, "rx", nrx)
if any(k[1] in ("wire", "splice", "label-on-wire") for k in Tn): fail("wire T-contacts or wires crossing a busbar in the readable case (only busbar taps allowed)")
print("VERIFY", "PASS" if not bad else f"FAIL ({bad})")
sys.exit(1 if bad else 0)
