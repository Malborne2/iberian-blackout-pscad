"""S34 sec 135: La Cereal gap of a run after the measurement-location correction of sec 117 (La Cereal = MAD hub - 2.0 kV
before the dip, + 5.1 kV at the dip minimum, v38g point; linear in the hub's dip depth in between, 66 kV hub depth).
usage: python iberia_eq\\pscad\\lacereal_gap.py <run> [--pre 78.8:79.6]
"""
import argparse, csv, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--lev", type=float, default=-2.0); ap.add_argument("--mn", type=float, default=5.1)
ap.add_argument("--depth", type=float, default=66.0); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "targets_fig4-90.csv"), encoding="utf-8")))
tr = np.array([float(q["t_sim_s"]) for q in rows]); pm = np.array([float(q["V_lacereal_kV"]) for q in rows])
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2")
ph = [np.asarray(c[f"V_MAD[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3)
r = q["t"] - 12; hub = np.interp(tr, r, q["V"]); pre = float(np.mean(hub[(tr >= 78.8) & (tr <= 79.6)]))
lc = hub + A.lev + (A.lev * -1 + A.mn) * np.clip((pre - hub) / A.depth, 0, 1)
for x in (76.0, 77.0, 78.0, 78.8, 79.2, 79.6, 80.0, 80.5, 81.0, 81.5, 82.0):
    i = np.argmin(abs(tr - x)); print(f"r {tr[i]:5.2f}  report {pm[i]:6.1f}  hub {hub[i]:6.1f}  LaCereal(model) {lc[i]:6.1f}  gap {lc[i] - pm[i]:+6.1f}")
m = (tr >= 78.8) & (tr <= 79.6); w = (tr >= 79.8) & (tr <= 81.2)
print(f"pre-dip mean (r 78.8-79.6): report {pm[m].mean():.1f} model {lc[m].mean():.1f} gap {lc[m].mean() - pm[m].mean():+.1f}")
print(f"dip min (r 79.8-81.2): report {pm[w].min():.1f} model {lc[w].min():.1f} gap {lc[w].min() - pm[w].min():+.1f}; "
      f"depth report {pm[m].mean() - pm[w].min():.1f} model {lc[m].mean() - lc[w].min():.1f}")
print(f"r 76 level: report {pm[0]:.1f} model {lc[0]:.1f} gap {lc[0] - pm[0]:+.1f}")
