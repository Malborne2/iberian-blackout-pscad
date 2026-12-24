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

usage: python exact_order.py <source v2.pscx> <readable v2.pscx> <node order file> [<out .pscx>]   (out defaults to the readable)
Check: build both and compare Main.dta byte for byte (cmp).
"""
import sys, os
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


def main():
    src, rd, nof = sys.argv[1], sys.argv[2], sys.argv[3]; out = sys.argv[4] if len(sys.argv) > 4 else rd
    si, _, _ = page_items(X.Case(src)); R = X.Case(rd); ri, rname, rpg = page_items(R)
    order = [l.strip() for l in open(nof) if l.strip()]
    byname = {}
    for n, nm in rname.items(): byname.setdefault(nm, n)
    LBL = os.environ.get("EXO_LABELS", "1") == "1"         # node labels touch (number) nodes too
    bus = {}                                                 # net -> its busbar, else a node label
    for k, it, nets in ri:
        if k == "w" and it["kind"] == "Bus" and len(nets) == 1: bus[nets[0]] = (k, it, nets)
    for k, it, nets in ri:
        if LBL and k == "u" and it["defn"] == "master:nodelabel" and len(nets) == 1: bus.setdefault(nets[0], (k, it, nets))
    rcomp = {it["id"]: (k, it, nets) for k, it, nets in ri if k == "u" and it["defn"] not in ("master:nodelabel", "master:ground")}
    comps = [rcomp[it["id"]] for k, it, nets in si if k == "u" and it["id"] in rcomp and rcomp[it["id"]][2]]
    seq, used, claimed = [], set(), set()
    def emit(x):
        if x[1]["id"] not in used: used.add(x[1]["id"]); seq.append(x); claimed.update(x[2])
    ci = 0; missing = []
    for nm in order:                                         # merge: busbars where the numbering needs them, components in order
        if nm == "GND": continue
        n = byname.get(nm)
        if n is not None and n in claimed: continue
        if n is not None and n in bus: emit(bus[n]); continue
        while ci < len(comps) and (n is None or n not in claimed):
            c = comps[ci]; ci += 1; emit(c)
            if n is None and nm.startswith("NT_"): break     # unnamed internal node: claimed by the next component
        if n is not None and n not in claimed: missing.append(nm)
    for c in comps: emit(c)                                  # remaining components in the source's order
    for x in ri: emit(x)                                     # the rest (wires, labels, controls) in the old order
    seen, ft = set(), []
    for k, it, nets in seq:
        if k == "w" and it["kind"] != "Bus": continue
        if k == "u" and it["defn"] == "master:ground": continue
        if k == "u" and it["defn"] == "master:nodelabel" and not LBL: continue
        for n in nets:
            if n not in seen: seen.add(n); ft.append(rname.get(n, "?"))
    cs = [x[1]["id"] for x in comps]; cr = [x[1]["id"] for x in seq if x[1]["id"] in set(cs)]
    print(f"components in the source's order: {cs == cr}; nodes not reached: {missing}")
    print("expected numbering (busbars + components, labels and plain wires do not number):", ft[:16])
    first = min(rpg.find(it["raw"]) for k, it, nets in ri); last = max(rpg.find(it["raw"]) + len(it["raw"]) for k, it, nets in ri)
    left = rpg[first:last]
    for k, it, nets in ri: left = left.replace(it["raw"], "", 1)
    if left.strip(): raise SystemExit(f"unexpected text between the Main items: {left.strip()[:200]}")
    newpg = rpg[:first] + "".join(it["raw"] for k, it, nets in seq) + rpg[last:]
    open(out, "w", encoding="utf-8").write(R.T.replace(rpg, newpg, 1)); print("written", out)


if __name__ == "__main__":
    main()
