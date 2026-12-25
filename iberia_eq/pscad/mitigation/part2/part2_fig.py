"""Part II search figure: Carmona 400 kV voltage and Iberian frequency for every size of one search, read from the campaign records.

usage: python iberia_eq/pscad/mitigation/part2/part2_fig.py <search> [<search> ...] [--xlim 70 100] [--out-dir DIR]
reads results.csv (search, size, run, outcome) and <PSCAD_RUNS or C:/PSCAD_work/claude-main/v2_runs>/<run>/v2.npz.
"""
import argparse, csv, os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from pmu import pmu

ap = argparse.ArgumentParser(); ap.add_argument("searches", nargs="+"); ap.add_argument("--xlim", nargs=2, type=float, default=[70, 100])
ap.add_argument("--out-dir", default=os.path.join(os.path.dirname(os.path.dirname(HERE)), "figs")); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", "C:/PSCAD_work/claude-main/v2_runs")
rows = list(csv.DictReader(open(os.path.join(HERE, "results.csv"))))
STY = {"collapsed": "-", "unsettled": "--", "prevented": "-"}
for srch in A.searches:
    rs = sorted([r for r in rows if r["search"] == srch], key=lambda r: float(r["size"]))
    base = [r for r in rows if r["search"] == srch[-1] + "0"]          # A0 / B0: the same base without a measure
    fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True); cm = plt.get_cmap("viridis")
    for i, r in enumerate(base + rs):
        p = os.path.join(RUNS, r["run"], "v2.npz")
        if not os.path.exists(p): print("missing", p); continue
        z = np.load(p); t = z["t"]; n = list(z["names"]); c = lambda k: z["data"][n.index(k)]
        rr = t - 12.0; F = np.median([c(k) / (2 * np.pi) for k in n if re.match(r"SyncUnit\(\d+\):Wspd$", k)], axis=0)
        v = pmu(t, *(c(f"V_CAR[{k}]") for k in (1, 2, 3)), cycles=3)
        col = "k" if r in base else cm(i / max(1, len(base + rs) - 1) * 0.9)
        lab = f"{'no measure' if r in base else r['size']}: {r['outcome']}" + (f" (split r {float(r['sep']):.1f})" if r["sep"] else "")
        kw = dict(color=col, ls=STY.get(r["outcome"], ":"), lw=2.2 if r["outcome"] == "prevented" else 1.2)
        ax[0].plot(v["t"] - 12, v["V"], label=lab, **kw); ax[1].plot(rr, F, **kw)
    ax[0].set_ylabel("Carmona 400 kV [kV]"); ax[0].set_ylim(380, 480); ax[0].legend(fontsize=8, loc="upper left"); ax[0].grid(alpha=.3)
    ax[1].set_ylabel("Iberian frequency [Hz]"); ax[1].set_ylim(47.5, 50.3); ax[1].grid(alpha=.3); ax[1].set_xlabel("report time r [s after 12:32:00]")
    ax[0].set_xlim(*A.xlim); ax[0].set_title(f"Part II search {srch}: measure size vs outcome (Granada forced r 57.22)")
    os.makedirs(A.out_dir, exist_ok=True); out = os.path.join(A.out_dir, f"part2_{srch}.png"); fig.tight_layout(); fig.savefig(out, dpi=110); print("figure", out)
