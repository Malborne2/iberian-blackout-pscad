r"""Move one geometric cluster (the one holding a component) by dx,dy and report collisions (claude-sld, S36-sld sec 15).
usage: python move_probe.py <in v2.pscx> <out v2.pscx> <component id> <dx> <dy> [--page Main]
          python move_probe.py --rank <build dir> <case.pscx> <component id>   (rank of the component among its type's z = 1
          blocks in Main.f, and the positions of that type's blocks in order)
Refuses a move that puts a point of the cluster within 36 px of a point of another cluster (it could join nets)."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X
def clusters(case, page="Main"):
    us, ws = case.items(page); uf, pl, tc = X.connect(case, us, ws, names=False); pts = {}
    for uid, n, md, p in pl: pts.setdefault(uid, []).append(p)
    for u in us:
        pts.setdefault(u["id"], []).append((u["x"], u["y"]))
        for q in pts[u["id"]][1:]: uf.u(q, pts[u["id"]][0])
    for w in ws: pts[w["id"]] = list(w["v"])
    cl = {}
    for it in us + ws: cl.setdefault(uf.f(pts[it["id"]][0]), []).append(it)
    return us, ws, pts, cl, uf
if __name__ == "__main__" and sys.argv[1] == "--rank":
    b, cf, cid = sys.argv[2:5]; case = X.Case(cf); us, ws = case.items("Main"); U = {u["id"]: u for u in us}
    d = U[cid]["defn"][7:]; F = open(os.path.join(b, "Main.f"), encoding="latin-1").read()
    ids = [m for m in re.findall(rf"^! 1:\[{re.escape(d)}\][^\n]*\n\s*CALL COMPONENT_ID\(ICALL_NO,(\d+)\)", F, re.M)]
    ids = list(dict.fromkeys(i for i in ids if i in U)); print(f"{d}: rank {ids.index(cid) if cid in ids else None} of {len(ids)}")
    print(" ".join(f"{U[i]['x']},{U[i]['y']}{'*' if i == cid else ''}" for i in ids)); sys.exit()
def main():
    inp, out, cid, dx, dy = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    case = X.Case(inp); us, ws, pts, cl, uf = clusters(case)
    mine = next(c for c, its in cl.items() if any(it["id"] == cid for it in its))
    mp = {(x + dx, y + dy) for it in cl[mine] for x, y in pts[it["id"]]}
    other = [p for c, its in cl.items() if c != mine for it in its for p in pts[it["id"]]]
    near = [p for p in other for q in mp if abs(p[0] - q[0]) < 36 and abs(p[1] - q[1]) < 36]
    if near: sys.exit(f"collision: {near[:3]}")
    a, b, pg = case.page("Main"); new = pg
    for it in cl[mine]:
        raw = it["raw"]; h = re.match(r'<(User|Wire) [^>]*>', raw).group(0); x, y = int(X.attr(h, "x")), int(X.attr(h, "y"))
        new = new.replace(raw, re.sub(r' x="-?\d+" y="-?\d+"', f' x="{x + dx}" y="{y + dy}"', h, count=1) + raw[len(h):], 1)
    open(out, "w", encoding="utf-8").write(case.T[:a] + new + case.T[b:]); print(f"moved {len(cl[mine])} items by {dx},{dy}: {out}")
if __name__ == "__main__": main()
