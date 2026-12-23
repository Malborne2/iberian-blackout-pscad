r"""Preview of the pages of a case as PNG, drawn from the .pscx file itself (claude-sld, S36): wires, busbars, components (box over
their ports, short name), labels and titles. Not PSCAD's own graphics; for layout checks before opening PSCAD.
usage: python render.py <case.pscx> <out folder> [page ...]"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pscx as X
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
c = X.Case(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
pgs = sys.argv[3:] or ["Main"] + [d for d in re.findall(r'<Definition classid="UserCmpDefn" name="(\w+)"', c.T) if re.search(rf'<User [^>]*defn="v2:{d}"[^>]*x=', c.T) and d not in ("RES_Plant", "SyncUnit", "PumpUnit")]
SHORT = {"v2:RES_Plant": "RES", "v2:SyncUnit": "G", "v2:PumpUnit": "M", "master:pi_section": "", "master:breaker3": "BRK", "master:xfmr-3p2w": "T",
         "master:freq-meas": "f", "v2:varrlc0": "Z", "master:varrlc": "C", "master:source3": "SRC"}
for pg in pgs:
    us, ws = c.items(pg)
    xs = [u["x"] for u in us] + [v[0] for w in ws for v in w["v"]]; ys = [u["y"] for u in us] + [v[1] for w in ws for v in w["v"]]
    W, H = max(xs) - min(xs) + 400, max(ys) - min(ys) + 400; sc = 1 / 60
    fig, ax = plt.subplots(figsize=(max(8, W * sc / 2.2), max(6, H * sc / 2.2)))
    for w in ws:
        x_, y_ = zip(*w["v"]); ax.plot(x_, y_, color="k" if w["kind"] == "Bus" else "#335", lw=3.5 if w["kind"] == "Bus" else 0.6)
    for u in us:
        d = u["defn"]; ps = X.uports(c, u)
        if d == "master:datalabel": ax.text(u["x"], u["y"], u["P"]["Name"], fontsize=2.2, color="#a33"); continue
        if d == "master:annotation": ax.text(u["x"], u["y"], u["P"].get("AL1", ""), fontsize=5, color="navy", weight="bold"); continue
        if d == "master:ground": ax.plot([u["x"] - 9, u["x"] + 9], [u["y"] + 4, u["y"] + 4], color="g", lw=0.8); continue
        if d == "master:nodelabel": ax.text(u["x"], u["y"], u["P"]["Name"], fontsize=2.2, color="g"); continue
        if d == "master:radiolink": ax.text(u["x"], u["y"], ("TX " if u["P"]["Mode"] == "1" else "RX ") + u["P"]["Name"], fontsize=2.2, color="purple"); continue
        px = [p[0] for p in ps] + [u["x"]]; py = [p[1] for p in ps] + [u["y"]]
        if d.startswith("v2:") and d[3:].isupper():
            ax.add_patch(Rectangle((u["x"], u["y"]), 324, 126, fc="lightyellow", ec="navy")); ax.text(u["x"] + 9, u["y"] + 40, d[3:], fontsize=4, color="navy"); continue
        x0, x1, y0, y1 = min(px) - 6, max(px) + 6, min(py) - 6, max(py) + 6
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#eef", ec="#336", lw=0.4))
        ax.text(x0, y1 + 10, (SHORT.get(d, d.split(":")[1]) + " " + (u["P"].get("Name") or u["P"].get("NAME") or "")).strip(), fontsize=2.4)
    ax.set_xlim(min(xs) - 200, max(xs) + 200); ax.set_ylim(max(ys) + 200, min(ys) - 200); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{os.path.basename(os.path.dirname(sys.argv[1]))}  page {pg}", fontsize=8)
    fig.savefig(os.path.join(out, f"{pg}.png"), dpi=200, bbox_inches="tight"); plt.close(fig); print("rendered", pg)
