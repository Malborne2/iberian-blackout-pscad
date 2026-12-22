"""Render the Main-page layout (layout.BUS + route.route) for review before the PSCAD build (S35 sec 19 / 21)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from layout import BUS; from route import route, cross, segs
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N = json.load(open(sys.argv[1])); out = sys.argv[2]
br, kind = [], {}
for c in N["comps"]:
    p, d = c["ports"], c["defn"]
    if d not in ("master:pi_section", "master:xfmr-3p2w", "master:breaker3"): continue
    ends = [v[2:] for k, v in p.items() if k.split(":")[0] in ("N1", "N2") and v.startswith("B_")]
    if len(ends) != 2 or not all(e in BUS for e in ends) or ends[0] == ends[1]: continue
    nm = c["name"] if d != "master:xfmr-3p2w" else f"T {ends[1]}"; br.append((nm, ends[0], ends[1])); kind[nm] = d
zones = {}
for b, (x, y, l, z) in BUS.items(): zones.setdefault(z, []).append((x, y, l))
boxes = {}
for z, v in zones.items():
    x, y, l = max(v, key=lambda r: r[2]); boxes[z] = (x + l - 10, y + 2, x + l, y + 5)
bars = [(x, y - 0.4, x + l, y + 0.4) for (x, y, l, _) in BUS.values()]
R = route(br, BUS, list(boxes.values()))
fig, ax = plt.subplots(figsize=(13, 13))
for b, (x, y, l, z) in BUS.items():
    ax.plot([x, x + l], [y, y], lw=5, color="k", solid_capstyle="butt"); ax.text(x, y - 1.2, b, fontsize=8, weight="bold")
allsegs = []
for (nm, a, b), pl in R:
    col = {"master:pi_section": "tab:blue", "master:xfmr-3p2w": "tab:purple"}.get(kind[nm], "tab:red")
    xs, ys = zip(*pl); ax.plot(xs, ys, color=col, lw=1.2)
    s = max(segs(pl), key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1])); mx, my = (s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2
    ax.plot(mx, my, "s", color=col, ms=5); ax.text(mx, my - 0.6, nm, fontsize=6, color=col, ha="center", va="bottom")
    allsegs += segs(pl)
nx = sum(cross(s, t) for s, t in itertools.combinations(allsegs, 2)) if (itertools := __import__("itertools")) else 0
for z, (x0, y0, x1, y1) in boxes.items():
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#eef", ec="tab:blue")); ax.text((x0 + x1) / 2, (y0 + y1) / 2, z, ha="center", va="center", fontsize=7)
ax.invert_yaxis(); ax.set_aspect("equal"); ax.axis("off")
ax.set_title(f"Proposed Main page: 400 kV single-line diagram, {len(R)} branches, {nx} wire crossings\n(lines blue with symbol at mid-run, transformers purple, breaker red, boxes = zone subsystems)")
plt.savefig(out, dpi=110, bbox_inches="tight"); print(len(R), "branches,", nx, "crossings")
