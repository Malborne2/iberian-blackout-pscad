r"""Order of PSCAD's position-ordered electrical code blocks (claude-sld, S36-sld sec 15).
usage: python order_fit.py <ref case.pscx> <ref build dir> <case.pscx> <build dir> [<case.pscx> <build dir> ...]
For each build and each type (varrlc, pi_section, voltage-measuring nodelabel, xfmr-3p2w): the z = 1 blocks of Main.f in order,
mapped to Main components (COMPONENT_ID, else Name; node labels: the measuring one with that Name; transformers: in their
COMPONENT_ID order). Prints per type whether the order is the (y, x) sort of the component positions in that case, and whether
it equals the reference build's order (by component id; readable cases keep the source's ids)."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X
HDR = re.compile(r"^! 1:\[([\w-]+)\][^\n]*?'([^'\n]*)'[^\n]*\n", re.M)
def order(case, b):
    us, ws = X.Case(case).items("Main"); U = {u["id"]: u for u in us}
    F = open(os.path.join(b, "Main.f"), encoding="latin-1").read(); hs = list(HDR.finditer(F)); out = {}
    nxt = [m.start() for m in re.finditer(r"^! -?\d+:\[", F, re.M)] + [len(F)]
    for m in hs:
        t, nm = m.group(1), m.group(2); end = next(p for p in nxt if p > m.start()); body = F[m.end():end]
        cid = re.search(r"COMPONENT_ID\(ICALL_NO,(\d+)\)", body)
        if cid and cid.group(1) in U: u = U[cid.group(1)]
        else:
            c = [u for u in us if u["defn"] == "master:" + t and u["P"].get("Name") == nm and (t != "nodelabel" or u["P"].get("MeasV") == "1")]
            if len(c) != 1: continue
            u = c[0]
        L = out.setdefault(t, [])
        if u["id"] not in [x["id"] for x in L]: L.append(u)
    return out
args = sys.argv[1:]; ref = order(args[0], args[1])
for case, b in zip(args[::2], args[1::2]):
    o = order(case, b)
    for t, L in sorted(o.items()):
        yx = sorted(L, key=lambda u: (u["y"], u["x"])) == L
        same = [u["id"] for u in L] == [u["id"] for u in ref.get(t, [])]
        print(f"{case:28s} {t:11s} n={len(L):3d}  (y,x) sort: {'yes' if yx else 'no '}  same as ref: {'yes' if same else 'no'}")
# sec 15: candidate keys from the component's geometric cluster (move_probe.clusters) for the types the (y, x) sort misses
if os.environ.get("OF_CLUSTER"):
    import move_probe as MP
    for case, b in zip(args[::2], args[1::2]):
        C = X.Case(case); us, ws, pts, cl, uf = MP.clusters(C); o = order(case, b); box = {}
        for c, its in cl.items():
            P = [p for it in its for p in pts[it["id"]]]; box[c] = (min(p[1] for p in P), min(p[0] for p in P), max(p[1] for p in P), max(p[0] for p in P))
        of = {it["id"]: c for c, its in cl.items() for it in its}
        keys = {"cluster top,left": lambda u: box[of[u["id"]]][:2], "cluster left,top": lambda u: (box[of[u["id"]]][1], box[of[u["id"]]][0]),
                "cluster bottom,left": lambda u: (box[of[u["id"]]][2], box[of[u["id"]]][1]), "cluster top,right": lambda u: (box[of[u["id"]]][0], box[of[u["id"]]][3])}
        for t in ("pi_section", "nodelabel"):
            L = o.get(t, []); print(case, t, " | ".join(f"{k}: {'yes' if sorted(L, key=lambda u: (f(u), u['y'], u['x'])) == L else 'no'}" for k, f in keys.items()))
# sec 15: linear key x + K*y (a row-major index over a fixed-width grid): range of K consistent with every build and type
if os.environ.get("OF_LINEAR"):
    lo, hi, bad = 0.0, 1e9, []
    for case, b in zip(args[::2], args[1::2]):
        for t, L in order(case, b).items():
            for u, v in zip(L, L[1:]):                    # need u.x + K u.y < v.x + K v.y
                dy, dx = v["y"] - u["y"], v["x"] - u["x"]
                if dy > 0: lo = max(lo, -dx / dy)
                elif dy < 0: hi = min(hi, dx / -dy)
                elif dx <= 0: bad.append((case, t, u["x"], u["y"], v["x"], v["y"]))
    print(f"K range ({lo:.4f}, {hi:.4f}); equal-y pairs out of x order: {len(bad)} {bad[:4]}")
# sec 15: how far a case (2nd pair) is from the reference order under the linear key: per type, the longest run already in order
if os.environ.get("OF_GAP"):
    K = float(os.environ.get("OF_K", "9.92")); case, b = args[2], args[3]; o = order(args[0], args[1])
    us, ws = X.Case(case).items("Main"); U = {u["id"]: u for u in us}
    for t, L in sorted(o.items()):
        k = [U[u["id"]]["x"] + K * U[u["id"]]["y"] for u in L if u["id"] in U]
        best = [1] * len(k)                                  # longest increasing subsequence
        for i in range(len(k)):
            for j in range(i):
                if k[j] < k[i]: best[i] = max(best[i], best[j] + 1)
        print(f"{t:11s} n={len(k):3d}  already in order (LIS): {max(best) if k else 0}  to move: {len(k) - (max(best) if k else 0)}")
# sec 18: wrap-around: key = (x + K*y) mod M, or x + K*(y mod M); count consecutive pairs out of order for a grid of K and M
if os.environ.get("OF_WRAP"):
    D = [order(c, b) for c, b in zip(args[::2], args[1::2])]
    res = []
    for K in [9.80 + 0.01 * i for i in range(26)]:
        for M in (list(range(6000, 12000, 18)) if os.environ.get("OF_FINE") else list(range(4096, 140000, 512))):
            for mode in ("key", "y"):
                bad = 0
                for o in D:
                    for t, L in o.items():
                        k = [((u["x"] + K * u["y"]) % M) if mode == "key" else (u["x"] + K * (u["y"] % M)) for u in L]
                        bad += sum(a >= b for a, b in zip(k, k[1:]))
                res.append((bad, mode, round(K, 2), M))
    res.sort(); print(res[:8])
# sec 18: quadtree / Morton order: count consecutive pairs out of order for bit-interleaved cell indices (y-major or x-major)
if os.environ.get("OF_MORTON"):
    D = [order(c, b) for c, b in zip(args[::2], args[1::2])]
    def mort(a, b, n=20):
        r = 0
        for i in range(n): r |= ((a >> i) & 1) << (2 * i) | ((b >> i) & 1) << (2 * i + 1)
        return r
    res = []
    for B in (9, 18, 36, 72, 144, 288, 576):
        for ox in (0, 9, 18):
            for f, nm in ((lambda u: mort((u["x"] + ox) // B, (u["y"] + ox) // B), "xlow"), (lambda u: mort((u["y"] + ox) // B, (u["x"] + ox) // B), "ylow")):
                bad = tot = 0
                for o in D:
                    for t, L in o.items():
                        k = [f(u) for u in L]; bad += sum(a >= b for a, b in zip(k, k[1:])); tot += len(k) - 1
                res.append((bad, tot, nm, B, ox))
    res.sort(); print(res[:6])
