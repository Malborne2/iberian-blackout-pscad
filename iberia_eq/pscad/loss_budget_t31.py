r"""Model RES generation loss vs the report's own loss list (RUNLOG S34c sec 52, agent claude-main): is the cascade too big?

usage: python iberia_eq/pscad/loss_budget_t31.py <run> [<run> ...]
Report cumulative loss since r 76.2 = Table 3-3 named TSO trips ([FR] p.144-145, SOURCES sec 4, from event 4a) + the Table 3-1
losses not on named plants (patch_v8.UNNAMED, the same list the build uses). Fig 3-7a (imbalance = generation loss + net load
increase) is printed beside it. Model = res_budget.py's RES output drop since r 76.2 (named plants + zone aggregates + RF_S).
"""
import os, re, sys, csv, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
NAMED = [(76.443, 582), (76.820, 145), (77.368, 22.87), (77.520, 118), (77.780, 550), (77.940, 94), (78.360, 16), (78.410, 41),
         (78.680, 127.5), (78.846, 154), (78.951, 530)]                       # Table 3-3 rows on the 11 named relay plants (4a .. 6b)
src = open(os.path.join(HERE, "patch_v8.py"), encoding="utf-8").read()
UN = eval(re.search(r"^UNNAMED = (\[.*?\])\n", src, flags=re.S | re.M).group(1))
TS = np.arange(76.5, 82.51, 0.5)
cum = lambda L, x: sum(mw for rr, mw in L if rr <= x)
f37 = [(float(r["t_sim_s"]), float(r["cum_imbalance_MW"])) for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7a.csv"), encoding="utf-8")) if r.get("cum_imbalance_MW")]
f37 = np.array(f37).T; f0 = np.interp(76.2, *f37)
f3b = np.array([(float(r["t_sim_s"]), float(r["cum_imbalance_MW"])) for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7b.csv"), encoding="utf-8")) if r.get("cum_imbalance_MW")]).T
b0 = np.interp(76.2, *f3b)                                       # S34c sec 60: Fig 3-7b (imbalance to r 83.7) as the post-r 79.8 reference
out = subprocess.run([sys.executable, os.path.join(HERE, "res_budget.py"), *sys.argv[1:]], capture_output=True, text=True).stdout.splitlines()
rows = {float(l.split("|")[0]): l.split("|")[1].split()[1:] for l in out if re.match(r"^\s*\d+\.\d+ \|", l)}
print(f"{'r':>6s} | {'named':>6s} {'unnamed':>7s} {'T3-1 sum':>8s} | {'Fig3-7a':>7s} {'Fig3-7b':>7s} | " + " ".join(f"{a:>11s}" for a in sys.argv[1:]))
for x in TS:
    n, u = cum(NAMED, x), cum(UN, x); fig = np.interp(x, *f37) - f0 if x <= f37[0].max() else float("nan")
    print(f"{x:6.2f} | {n:6.0f} {u:7.0f} {n + u:8.0f} | {fig:7.0f} {np.interp(x, *f3b) - b0:7.0f} | " + " ".join(f"{float(v):11.0f}" for v in rows.get(round(x, 2), [])))
