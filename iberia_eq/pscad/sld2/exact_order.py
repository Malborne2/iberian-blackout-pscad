r"""Main page XML order of a readable case that gives EMTDC the source's network exactly (claude-sld, S36-sld sec 7).

EMTDC writes the branches of Main.dta in the XML order of the electrical components, and numbers the nodes in the order in
which items of the page (busbars, wires, node labels, components) first touch them. Both orders set the summation order of
the network matrix: with another order the network is the same only to round-off (Main.dta equal after renumbering), and the
switching converters amplify that round-off within a second. This script reorders the items of the readable Main page
(positions untouched: nothing visible changes):
  1. for every node of the source build's node order (node_order.py), one busbar / wire / node label of that net: the nodes
     get the source's numbers;
  2. the electrical components in the source page's XML order: the branches come in the source's order;
  3. everything else in its old order.
(The source page's own XML order does not give its numbering: PSCAD numbers a loaded case in its internal item order.)

usage: python exact_order.py <source v2.pscx> <readable v2.pscx> <node order file> <source build dir> [<out .pscx>]
       Nodes the source numbers without a busbar (unit-chain nodes P_M, the DC rail, unnamed NT_k) get a 36 px busbar stub
       of the same name at a free side of one of their terminals: only busbars and components number nodes in a readable case.
Check: build both and compare Main.dta byte for byte (cmp).
"""
import sys, os, re, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X


def page_items(case):
    """Main items in XML order: [(kind 'u'|'w', item, nets touched)], net names, page text"""
    us, ws = case.items("Main"); uf, pl, tc = X.connect(case, us, ws)
    a, b, pg = case.page("Main")
    pos = {it["id"]: pg.find(it["raw"]) for it in us + ws}
    if any(v < 0 for v in pos.values()): raise SystemExit("item text not found on the page")
    elec = {uf.f(p) for uid, n, md, p in pl if md == 3}
    eports = {}
    for uid, n, md, p in pl:
        if md == 3: eports.setdefault(uid, []).append(uf.f(p))
    items = []
    for u in us:
        nets = [uf.f((u["x"], u["y"]))] if u["defn"] in ("master:nodelabel", "master:ground") else eports.get(u["id"], [])
        items.append((pos[u["id"]], "u", u, [n for n in nets if n in elec]))
    for w in ws:
        r = uf.f(w["v"][0]); items.append((pos[w["id"]], "w", w, [r] if r in elec else []))
    items.sort(key=lambda t: t[0])
    name = {}
    for w in ws:
        if w["kind"] == "Bus" and w["name"]: name.setdefault(uf.f(w["v"][0]), w["name"])
    for u in us:
        if u["defn"] == "master:nodelabel": name.setdefault(uf.f((u["x"], u["y"])), u["P"]["Name"])
        if u["defn"] == "master:ground": name[uf.f((u["x"], u["y"]))] = "GND"
    return [(k, it, nets) for _, k, it, nets in items], name, pg


def nt_names(src_build):
    """unnamed source nodes NT_k -> the set of named nodes they share a branch with (from the source build's Main.dta)"""
    nb = {}
    for l in open(os.path.join(src_build, "Main.dta"), encoding="utf-8", errors="replace"):
        if "//" not in l: continue
        c = [x.split("(")[0] for x in l.split("//")[1].split()[1:]]
        for i, x in enumerate(c):
            if x.startswith("NT_"): nb.setdefault(x, set()).update(y for y in c if y != x and not y.startswith("NT_"))
    return nb


def main():
    src, rd, nof, sb = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]; out = sys.argv[5] if len(sys.argv) > 5 else rd
    S = X.Case(src); si, _, _ = page_items(S); R = X.Case(rd); ri, rname, rpg = page_items(R)
    order = [l.strip() for l in open(nof) if l.strip() and l.strip() != "GND"]
    us, ws = R.items("Main"); uf, pl, tc = X.connect(R, us, ws)
    byname = {}
    for n, nm in rname.items(): byname.setdefault(nm, n)
    # unnamed nodes: the readable net with no name whose components also touch the named neighbours of NT_k
    nb = nt_names(sb); comp_nets = {}
    for uid, n, md, p in pl:
        if md == 3: comp_nets.setdefault(uid, set()).add(uf.f(p))
    for nt, nbs in nb.items():
        want = {byname[x] for x in nbs if x in byname}
        cand = {n for nets in comp_nets.values() if nets & want for n in nets if n not in rname}
        cand = {n for n in cand if any(want <= comp_nets[u] | {n} or (want & comp_nets[u]) for u in comp_nets if n in comp_nets[u])}
        if len(cand) != 1: raise SystemExit(f"{nt}: {len(cand)} unnamed readable nets next to {sorted(nbs)}")
        byname[nt] = cand.pop(); rname[byname[nt]] = nt
    bus = {}
    for k, it, nets in ri:
        if k == "w" and it["kind"] == "Bus" and len(nets) == 1: bus.setdefault(nets[0], (k, it, nets))
    tmpl = next(it["raw"] for k, it, nets in ri if k == "w" and it["kind"] == "Bus")
    pts = {p for uid, n, md, p in pl} | {q for w in ws for q in w["v"]} | {(u["x"], u["y"]) for u in us}
    segs = [(a_, b_) for w in ws for a_, b_ in zip(w["v"], w["v"][1:])]
    def free(a_, b_):
        for q in pts:
            if q != a_ and X.inside(q, a_, b_): return False
        for c1, c2 in segs:                                  # the new end on a wire, or the stub along a wire
            if X.inside(b_, c1, c2) or b_ in (c1, c2): return False
            if (a_[0] == b_[0] == c1[0] == c2[0] and min(c1[1], c2[1]) < max(a_[1], b_[1]) and min(a_[1], b_[1]) < max(c1[1], c2[1])
                    or a_[1] == b_[1] == c1[1] == c2[1] and min(c1[0], c2[0]) < max(a_[0], b_[0]) and min(a_[0], b_[0]) < max(c1[0], c2[0])): return False
        for c1, c2 in segs:                                  # no crossing or overlap with any wire
            if (a_[1] == b_[1] and c1[0] == c2[0] and min(a_[0], b_[0]) <= c1[0] <= max(a_[0], b_[0]) and min(c1[1], c2[1]) <= a_[1] <= max(c1[1], c2[1])
                    or a_[0] == b_[0] and c1[1] == c2[1] and min(a_[1], b_[1]) <= c1[1] <= max(a_[1], b_[1]) and min(c1[0], c2[0]) <= a_[0] <= max(c1[0], c2[0])):
                if a_ not in (c1, c2) and not X.inside(a_, c1, c2): return False
        return True
    ids = set(re.findall(r' id="(\d+)"', R.T)); rnd = random.Random(20261224)
    U = {u["id"]: u for u in us}
    def spots(n):
        """points of net n where a stub may start: breaker / transformer terminals, then wire ends and labels (a stub on a unit
        model's or a source's terminal does not number the node: found in the S36-sld builds)"""
        c = [(0, p) for uid, pn, md, p in pl if md == 3 and uf.f(p) == n and U[uid]["defn"] in ("master:breaker3", "master:xfmr-3p2w")]
        c += [(1, q) for w in ws if w["kind"] != "Bus" for q in (w["v"][0], w["v"][-1]) if uf.f(q) == n]
        if not c and os.environ.get("EXO_RAILSTUB"):          # test: stub on a terminal of the net itself
            c = [(3, p) for uid, pn, md, p in pl if md == 3 and uf.f(p) == n]
        return [p for k, p in sorted(set(c))]
    def stub(nm, n):
        for p in spots(n):
            for d in ((36, 0), (-36, 0), (0, 36), (0, -36)):
                q = (p[0] + d[0], p[1] + d[1]); a_, b_ = p, q
                if free(p, q):
                    while True:
                        i = str(rnd.randint(100000000, 2147000000))
                        if i not in ids: ids.add(i); break
                    raw = re.sub(r'<Wire classid="Bus" id="\d+" name="" x="-?\d+" y="-?\d+" w="\d+" h="\d+"',
                                 f'<Wire classid="Bus" id="{i}" name="" x="{a_[0]}" y="{a_[1]}" w="{abs(d[0]) + 10}" h="{abs(d[1]) + 10}"', tmpl, count=1)
                    print(f"  stub {nm}: from {a_} by {d}")
                    raw = re.sub(r'<vertex x="-?\d+" y="-?\d+" /><vertex x="-?\d+" y="-?\d+" />', f'<vertex x="0" y="0" /><vertex x="{b_[0] - a_[0]}" y="{b_[1] - a_[1]}" />', raw, count=1)
                    raw = re.sub(r'<param name="Name" value="[^"]*" />', f'<param name="Name" value="{nm}" />', raw, count=1)
                    segs.append((a_, b_)); pts.add(q)
                    return ("w", dict(raw=raw, id=i, kind="Bus", v=[a_, b_], name=nm), [n])
        raise SystemExit(f"no free place for a busbar stub on {nm}")
    seq, used, stubs = [], set(), []
    def emit(x):
        if x[1]["id"] not in used: used.add(x[1]["id"]); seq.append(x)
    numbered = set()
    rcomp0 = [(k, it, nets) for k, it, nets in ri if k == "u" and it["defn"] not in ("master:nodelabel", "master:ground") and nets]
    gnd = byname.get("GND")
    for i, nm in enumerate(order):                           # 1. every node in the source's numbering: its busbar or a stub
        n = byname.get(nm)
        if n is None: raise SystemExit(f"node {nm} not found in the readable case")
        if n in numbered: continue
        if os.environ.get("EXO_LABEL") and n not in bus and not spots(n):   # sec 13 probe: a node label of the net numbers it
            lab = [x for x in ri if x[0] == "u" and x[1]["defn"] == "master:nodelabel" and n in x[2] and x[1]["id"] not in used]
            if lab: emit(lab[0]); numbered.add(n); stubs.append(f"{nm} by node label {lab[0][1]['id']}"); continue
        if n not in bus and spots(n): bus[n] = stub(nm, n); stubs.append(nm)
        if n in bus: emit(bus[n]); numbered.add(n); continue
        # no busbar and no place for one (single-phase DC rail; a busbar stub does not number a single-phase node): a component
        # whose terminals in port order bring exactly the next nodes of the source's numbering (master components first: unit
        # models do not number their terminals; single-phase branches stay at the end of the branch list anyway)
        nxt = [byname.get(x) for x in order[i:]]
        def new_of(x): return list(dict.fromkeys(m for m in x[2] if m not in numbered and m != gnd))
        sidx = {it["id"]: j for j, (k, it, nets) in enumerate(si)}
        cand = sorted([x for x in rcomp0 if x[1]["id"] not in used and new_of(x) and new_of(x) == nxt[:len(new_of(x))]],
                      key=lambda x: (not x[1]["defn"].startswith("master:"), sidx.get(x[1]["id"], 10 ** 9)))
        if not cand: raise SystemExit(f"node {nm}: no busbar, no stub place, no component that numbers it in order")
        emit(cand[0]); numbered.update(new_of(cand[0])); stubs.append(f"{nm} by {cand[0][1]['defn']} {cand[0][1]['id']}")
    rcomp = {it["id"]: (k, it, nets) for k, it, nets in ri if k == "u" and it["defn"] not in ("master:nodelabel", "master:ground")}
    for k, it, nets in si:                                   # 2. components in the source's XML order
        if k == "u" and it["id"] in rcomp and rcomp[it["id"]][2]: emit(rcomp[it["id"]])
    for x in ri: emit(x)                                     # 3. the rest
    print(f"busbar stubs added (nodes the source numbers without a busbar): {stubs}")
    first = min(rpg.find(it["raw"]) for k, it, nets in ri); last = max(rpg.find(it["raw"]) + len(it["raw"]) for k, it, nets in ri)
    left = rpg[first:last]
    for k, it, nets in ri: left = left.replace(it["raw"], "", 1)
    if left.strip(): raise SystemExit(f"unexpected text between the Main items: {left.strip()[:200]}")
    newpg = rpg[:first] + "".join(it["raw"] for k, it, nets in seq) + rpg[last:]
    open(out, "w", encoding="utf-8").write(R.T.replace(rpg, newpg, 1)); print("written", out)


if __name__ == "__main__":
    main()
