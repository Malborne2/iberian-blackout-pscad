"""PowerFactory-style single-line diagram of the v2 Iberian equivalent (readable-SLD tool, S35 sec 22, claude-mac).

usage: python pf_sld.py <netlist.json> <out.png|svg>
Style (DIgSILENT PowerFactory network graphic): heavy busbars with name, straight orthogonal branches with a breaker square at each
end, synchronous machines (circle ~), static generators (box), loads (arrow), shunts (capacitor + earth), pumps (circle M),
transformers (two circles), external grids (hatched box). Layout: geographic bus anchors (layout.BUS, grid cells); busbars are
lengthened so connected busbars overlap and branches run straight; the rest take the fewest-crossing V-H-V route.
The same coordinates (x 18 px) feed the PSCAD case builder."""
import json, sys, os, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon
from layout import BUS as B0
S = 1.7                                                               # spread the geographic anchors
BUS = {b: [x * S, y * S, l, z] for b, (x, y, l, z) in B0.items()}
BUS["CAR"] = [44 * S, 104 * S, 6, "Zone WAN"]                          # Carmona 400 kV (Seville), off WAN by L_CAR
for b, x, y, z in (("FR_S", 150, -8, "France / CE"), ("CEW", 124, -8, "France / CE"), ("CEE", 98, -8, "France / CE"),
                   ("MA_TIE", 66, 120, "Morocco tie")):
    BUS[b] = [x * S, y * S, 4, z]                                      # France / CE equivalent chain and Morocco tie node
BUS["FR"][3] = "France / CE"; BUS["MA_B"][3] = "Morocco tie"
N = json.load(open(sys.argv[1])); OUT = sys.argv[2]
_nf = os.path.join(os.path.dirname(os.path.abspath(OUT)), "bus_need.json")
NEED = json.load(open(_nf)) if os.path.exists(_nf) else {}            # PSCAD widths of the equipment per bus (sld_build.py)
# ---- elements per bus ----------------------------------------------------------------------------------------------------
br, eq = [], collections.defaultdict(list)
def bn(v): return v[2:] if v.startswith("B_") else (v if v in BUS else None)
for c in N["comps"]:
    d, p, nm = c["defn"].split(":")[1], c["ports"], c["name"]
    if d in ("pi_section", "xfmr-3p2w"):
        e = [bn(v) for k, v in p.items() if k.split(":")[0] in ("N1", "N2")]
        if all(e) and e[0] != e[1]: br.append(("T " + e[1] if d == "xfmr-3p2w" else nm, e[0], e[1], d))
    elif d == "SyncUnit":
        b = bn(p["T"]) or "VAL"; eq[b].append(("G", (f"{float(nm)/1000:.0f} GVA CE inertia" if float(nm) > 9999 else f"{float(nm):.0f} MVA") + (" via BRKE3" if not bn(p['T']) else "")))
    elif d == "RES_Plant": eq[bn(p["AC"])].append(("RES", f"{float(nm):.0f} MW"))
    elif d == "varrlc0" and nm.startswith("VLoad"): eq[bn(p["A"])].append(("L", "load"))
    elif d == "varrlc0" and nm.startswith("VDSO"): eq[bn(p["A"])].append(("L", "DSO"))
    elif d == "varrlc0" and nm.startswith("VHVDC"): eq[bn(p["A"])].append(("HVDC", "HVDC to FR"))
    elif d == "varrlc" and nm.startswith("CSH"): eq[bn(p["A"])].append(("C", "shunt"))
    elif d == "varrlc" and nm.startswith("RPump"): eq[bn(p["A"])].append(("L", "pump load"))
    elif d == "breaker3" and nm in ("BRKFR", "BRKMA"):
        br.append((nm, bn(p["B1"]), bn(p["B2"]), "breaker3"))
    elif d == "breaker3" and nm.startswith("BRKM"):
        eq[bn(p["B1"])].append(("M", nm.replace("BRK", "")))
br.append(("BRKMA", "MA_B", "MA", "breaker3")) if False else None
for b in list(eq):                                                     # merge loads per bus: one arrow "2 load + DSO"
    L = [t for k, t in eq[b] if k == "L"]
    if L:
        cnt = collections.Counter(L); eq[b] = [e for e in eq[b] if e[0] != "L"] + [("L", " + ".join(f"{n}x {k}" if n > 1 else k for k, n in cnt.items()))]
eq["FR_S"].append(("EXT", "CE source"))
eq["Morocco_term"] = [e for e in eq["Morocco_term"]]
# ---- busbar length: room for every drop, then stretch toward neighbours for straight branches ------------------------------
for b, v in BUS.items():
    nb = sum(b in (a, c) for _, a, c, _ in br); v[2] = max(v[2], 3 * len(eq[b]) + 2, 3 * nb + 2, NEED.get(b, 0) + 3 * nb)
def ov(a, b):
    xa, _, la, _ = BUS[a]; xb, _, lb, _ = BUS[b]; return min(xa + la, xb + lb) - max(xa, xb)
def bar_clear(b, x0, x1):
    y = BUS[b][1]
    return all(not (abs(v[1] - y) < 2 and min(x1, v[0] + v[2]) > max(x0, v[0]) - 2) for o, v in BUS.items() if o != b)
for _ in range(3):
    for nm, a, c, d in br:
        if abs(BUS[a][1] - BUS[c][1]) < 1 or ov(a, c) >= 2: continue
        lo, hi = sorted((a, c), key=lambda k: BUS[k][0])               # stretch the left bar right or the right bar left
        gap = BUS[hi][0] - (BUS[lo][0] + BUS[lo][2]) + 2
        if gap > 18: continue
        if bar_clear(lo, BUS[lo][0], BUS[lo][0] + BUS[lo][2] + gap): BUS[lo][2] += gap
        elif bar_clear(hi, BUS[hi][0] - gap, BUS[hi][0] + BUS[hi][2]): BUS[hi][0] -= gap; BUS[hi][2] += gap
# ---- routing ------------------------------------------------------------------------------------------------------------
used = collections.defaultdict(set)                                    # bus -> occupied tap x
def segs(pl): return list(zip(pl, pl[1:]))
def cross(s, t):
    (a, b), (c, d) = s, t
    if a[0] == b[0] and c[1] == d[1]: return min(c[0], d[0]) < a[0] < max(c[0], d[0]) and min(a[1], b[1]) < c[1] < max(a[1], b[1])
    if a[1] == b[1] and c[0] == d[0]: return cross(t, s)
    if a[0] == b[0] == c[0] == d[0]: return max(min(a[1], b[1]), min(c[1], d[1])) < min(max(a[1], b[1]), max(c[1], d[1]))
    if a[1] == b[1] == c[1] == d[1]: return max(min(a[0], b[0]), min(c[0], d[0])) < min(max(a[0], b[0]), max(c[0], d[0]))
    return False
def through_bar(s, ends):
    (x1, y1), (x2, y2) = s; n = 0
    for b, (x, y, l, _) in BUS.items():
        if b in ends and (y == y1 or y == y2): continue
        if x1 == x2 and x - .5 <= x1 <= x + l + .5 and min(y1, y2) < y < max(y1, y2): n += 1
        if y1 == y2 and abs(y - y1) < 1.5 and min(x2, x + l) > max(x1, x) - 1 and min(x1, x2) != max(x1, x2): n += 1
    return n
def taps(b, other_y):
    x, y, l, _ = BUS[b]; return [round(x + k) for k in range(1, int(l)) if round(x + k) not in used[b]]
done, R, CANDS = [], [], {}
for nm, a, c, d in sorted(br, key=lambda r: (ov(r[1], r[2]) < 2, -abs(BUS[r[1]][1] - BUS[r[2]][1]))):
    ya, yc = BUS[a][1], BUS[c][1]; cands = []
    for xa in taps(a, yc):
        for xc in taps(c, ya):
            if xa == xc: cands.append([(xa, ya), (xc, yc)])
            elif ya == yc:
                for h in (-3, -4, -6, 3, 4, 6): cands.append([(xa, ya), (xa, ya + h), (xc, ya + h), (xc, yc)])
            elif True:
                for k in (0.3, 0.5, 0.7):
                    ym = round(ya + (yc - ya) * k); cands.append([(xa, ya), (xa, ym), (xc, ym), (xc, yc)])
    if ya == yc:                                                         # same height: straight run between the bar ends
        (l_, r_) = sorted((a, c), key=lambda k: BUS[k][0]); cands.append([(BUS[l_][0] + BUS[l_][2], ya), (BUS[r_][0], ya)])
    def cost(pl):
        c_ = 0
        for s in segs(pl):
            c_ += 12 * sum(cross(s, t) for t in done) + 500 * through_bar(s, (a, c)) + (abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1])) / 50
        return c_ + 4 * (len(pl) - 2)                                   # bends cost: prefer straight
    best = min(cands, key=cost); used[a].add(best[0][0]); used[c].add(best[-1][0]); done += segs(best); R.append((nm, d, best))
    CANDS[nm] = (cands, a, c)
for _ in range(4):                                                     # rip-up and reroute: each branch against all the others
    for i, (nm, d, pl) in enumerate(R):
        cands, a, c = CANDS[nm]; used[a].discard(pl[0][0]); used[c].discard(pl[-1][0])
        done = [s_ for j, (_, _, q) in enumerate(R) if j != i for s_ in segs(q)]
        ok = [q for q in cands if q[0][0] not in used[a] and q[-1][0] not in used[c]] or [pl]
        best = min(ok, key=cost); used[a].add(best[0][0]); used[c].add(best[-1][0]); R[i] = (nm, d, best)
done = [s_ for _, _, q in R for s_ in segs(q)]
# ---- drawing ------------------------------------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(30, 34)); K = "#1a1a1a"
def brk(x, y): ax.add_patch(Rectangle((x - .35, y - .35), .7, .7, fc=K, ec=K, zorder=5))
for nm, d, pl in R:
    xs, ys = zip(*pl); ax.plot(xs, ys, color=K, lw=1.1, zorder=2)
    for (x, y), (x2, y2) in ((pl[0], pl[1]), (pl[-1], pl[-2])):
        sgn = 1 if y2 > y else -1 if y2 < y else 0; brk(x, y + sgn * 1.0)
    s = max(segs(pl), key=lambda s: abs(s[0][1] - s[1][1]) + abs(s[0][0] - s[1][0])); mx, my = (s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2
    if d == "xfmr-3p2w":
        ax.add_patch(Circle((mx, my - .55), .8, fc="w", ec=K, lw=1.1, zorder=6)); ax.add_patch(Circle((mx, my + .55), .8, fc="none", ec=K, lw=1.1, zorder=7))
        ax.text(mx + 1.2, my, nm.replace("T ", "T-"), fontsize=7, va="center")
    else:
        vert = s[0][0] == s[1][0]
        ax.text(mx + (.5 if vert else 0), my + (0 if vert else -.5), nm, fontsize=7, rotation=90 if vert else 0, ha="left" if vert else "center",
                va="center" if vert else "bottom", color="#333", bbox=dict(fc="w", ec="none", pad=.5), zorder=4)
for b, (x, y, l, z) in BUS.items():
    ax.add_patch(Rectangle((x, y - .3), l, .6, fc=K, ec=K, zorder=8)); ax.text(x, y - .9, b.replace("_", "-"), fontsize=10, weight="bold", zorder=9)
    up = sum(1 for _, _, pl in R for p in (pl[0], pl[-1]) if p[1] == y and x <= p[0] <= x + l and ((pl[1][1] < y) if p == pl[0] else (pl[-2][1] < y)))
    dn = sum(1 for _, _, pl in R for p in (pl[0], pl[-1]) if p[1] == y and x <= p[0] <= x + l) - up
    sg = 1 if dn <= up else -1                                         # equipment on the side with fewer branches
    free = [round(x + k) for k in range(1, int(l)) if round(x + k) not in used[b]]
    pick, last = [], -9
    for fx in free:
        if fx - last >= 3 and len(pick) < len(eq[b]): pick.append(fx); last = fx
    for (kind, lab), ex in zip(sorted(eq[b], key=lambda e: "EXT G M RES HVDC C L".split().index(e[0])), pick):
        y1 = y + sg * 3.2; ax.plot([ex, ex], [y, y1], color=K, lw=1, zorder=2); brk(ex, y + sg * 1.0); yc = y1 + sg * .9
        if kind in ("G", "M"):
            ax.add_patch(Circle((ex, yc), .9, fc="w", ec=K, lw=1.1, zorder=6)); ax.text(ex, yc, "~" if kind == "G" else "M", ha="center", va="center", fontsize=11 if kind == "G" else 8, zorder=7)
        elif kind == "RES":
            ax.add_patch(Rectangle((ex - .9, yc - .9), 1.8, 1.8, fc="w", ec=K, lw=1.1, zorder=6)); ax.plot([ex - .9, ex + .9], [yc + .9, yc - .9], color=K, lw=.8, zorder=7)
            ax.text(ex - .35, yc - .35, "=", fontsize=6, ha="center", va="center", zorder=8); ax.text(ex + .35, yc + .35, "~", fontsize=7, ha="center", va="center", zorder=8)
        elif kind in ("L", "HVDC"):
            ax.add_patch(Polygon([(ex - .7, y1), (ex + .7, y1), (ex, y1 + sg * 1.4)], fc=K if kind == "L" else "w", ec=K, zorder=6))
        elif kind == "C":
            for dd in (-.2, .2): ax.plot([ex - .7, ex + .7], [y1 + sg * (.4 + dd), y1 + sg * (.4 + dd)], color=K, lw=1.3)
            ax.plot([ex, ex], [y1 + sg * .6, y1 + sg * 1.3], color=K, lw=1); [ax.plot([ex - w, ex + w], [y1 + sg * (1.3 + i * .25)] * 2, color=K, lw=1) for i, w in enumerate((.6, .4, .2))]
        elif kind == "EXT":
            ax.add_patch(Rectangle((ex - 1.4, yc - 1), 2.8, 2, fc="w", ec=K, hatch="////", lw=1.1, zorder=6))
        ax.text(ex, yc + sg * 1.6, lab, fontsize=6, ha="center", va="top" if sg > 0 else "bottom", rotation=90 if kind != "EXT" else 0, zorder=7)
zb = collections.defaultdict(list)
for b, (x, y, l, z) in BUS.items(): zb[z].append((x, y, l))
for z, v in zb.items():
    x0 = min(a for a, _, _ in v) - 2; x1 = max(a + l for a, _, l in v) + 2; y0 = min(b for _, b, _ in v) - 3; y1 = max(b for _, b, _ in v) + 9
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="#7a9cc6", ls=(0, (4, 3)), lw=.8, zorder=1)); ax.text(x1, y0 - .3, z, color="#4a6f9e", fontsize=8, ha="right", va="bottom")
nb = sum(len(pl) == 2 for _, _, pl in R); nx = sum(cross(s, t) for s, t in itertools.combinations(done, 2))
ax.invert_yaxis(); ax.set_aspect("equal"); ax.axis("off"); ax.autoscale_view()
ax.set_title(f"Iberian 400 kV equivalent (v58mY1k3e) - single-line diagram, PowerFactory style\n{len(R)} branches: {nb} straight, {len(R) - nb} with 2 bends; {nx} crossings", fontsize=14)
plt.savefig(OUT, dpi=80, bbox_inches="tight"); print(len(R), "branches", nb, "straight", nx, "crossings")
json.dump(dict(bus={b: v[:3] for b, v in BUS.items()}, zone={b: v[3] for b, v in BUS.items()}, routes=[(n, d, pl) for n, d, pl in R], used={b: sorted(v) for b, v in used.items()}), open(os.path.splitext(OUT)[0] + "_coords.json", "w"))
