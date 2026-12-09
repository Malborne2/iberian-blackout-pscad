"""S33 sec 32 (claude-mac): what does [FR] Fig 3-7 count? Rebuild it from Table 3-1 and compare with the digitised curve.
usage: python fig37_tally.py <table3-1 rows file: time|type|tech|MW|event|country> <data/targets_fig3-7a.csv>
Prints the digitised curve against: generation loss + event 1 (net load increase), with and without the pump rows."""
import re, csv, sys, bisect
ev = []
for l in open(sys.argv[1], encoding="utf-8"):
    f = l.rstrip("\n").split("|"); m = re.match(r"12:3(\d):(\d+(?:\.\d+)?)", f[0])
    if not m: continue
    r = (int(m.group(1)) - 2) * 60 + float(m.group(2)); txt = "|".join(f[1:])
    mw = [x for x in f[1:] if re.fullmatch(r"\s*[−-]?[\d,]+(\.\d+)?\s*", x)]
    if not mw: continue
    v = float(mw[0].replace("−", "-").replace(",", "").strip())
    k = "pump" if "Pump" in txt else ("shed" if ("Load shedding" in txt or "Demand" in txt) else ("netload" if "Net load" in txt else "gen"))
    ev.append((r, v, k))
ev.sort(); T = list(csv.DictReader(open(sys.argv[2])))
ts = [float(x["t_sim_s"]) for x in T]; ys = [float(x["cum_imbalance_MW"]) for x in T]
def fig(x):
    i = min(max(bisect.bisect_left(ts, x), 1), len(ts) - 1); return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - ts[i - 1]) / (ts[i] - ts[i - 1])
print(f"digitised Fig 3-7a: r {ts[0]:.1f}-{ts[-1]:.1f}")
print("    r  | Fig 3-7a | gen + event 1 | + pump rows")
for x in (1, 57.0, 57.3, 76.5, 77.0, 77.5, 78.0, 78.5, 79.0, 79.3, 79.5, 79.6, ts[-1]):
    g = sum(v for r, v, k in ev if r <= x and k in ("gen", "netload")); pm = sum(v for r, v, k in ev if r <= x and k == "pump")
    print(f"{x:6.2f} | {fig(x):8.0f} | {g:13.0f} | {g + pm:11.0f}")
