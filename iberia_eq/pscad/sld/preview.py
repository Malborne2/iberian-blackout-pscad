"""Render the Main-page layout (layout.BUS) with the netlist's branches, for review before the PSCAD build (S35 sec 19)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from layout import BUS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N = json.load(open(sys.argv[1])); out = sys.argv[2]
fig, ax = plt.subplots(figsize=(13, 13)); cnt = {}
for b, (x, y, l, z) in BUS.items():
    ax.plot([x, x + l], [y, y], lw=5, color="k"); ax.text(x, y - 1.2, b, fontsize=8, weight="bold")
def slot(b):
    x, y, l, _ = BUS[b]; k = cnt.get(b, 0); cnt[b] = k + 1; return x + 1 + 2 * (k % max(1, l // 2)), y
for c in N["comps"]:
    p, d = c["ports"], c["defn"]
    if d not in ("master:pi_section", "master:xfmr-3p2w", "master:breaker3"): continue
    ends = [v[2:] for k, v in p.items() if k.split(":")[0] in ("N1", "N2") and v.startswith("B_")]
    if len(ends) != 2 or not all(e in BUS for e in ends): continue
    (pa, ya), (pb, yb) = slot(ends[0]), slot(ends[1]); ym = (ya + yb) / 2
    col = {"master:pi_section": "tab:blue", "master:xfmr-3p2w": "tab:purple"}.get(d, "tab:red")
    ax.plot([pa, pa, pb, pb], [ya, ym, ym, yb], color=col, lw=1)
    ax.text((pa + pb) / 2, ym, c["name"] if d != "master:xfmr-3p2w" else "T", fontsize=6, color=col, ha="center", va="bottom")
zones = {}
for b, (x, y, l, z) in BUS.items(): zones.setdefault(z, []).append((x, y, l))
for z, v in zones.items():
    x = min(a for a, _, _ in v); y = max(b for _, b, _ in v) + 3
    ax.add_patch(plt.Rectangle((x, y), 10, 4, fc="#eef", ec="tab:blue")); ax.text(x + 5, y + 2, z, ha="center", va="center", fontsize=7)
ax.invert_yaxis(); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Proposed Main page: 400 kV single-line diagram\n(lines blue, transformers purple, breakers red, boxes = zone subsystems)")
plt.savefig(out, dpi=110, bbox_inches="tight")
