r"""400 kV bus voltage profile of a run at given report times: level and rise over the pre-event value (RUNLOG S34c sec 99, claude-main).

usage: python iberia_eq/pscad/volt_profile.py <run> [--prefix <B2 run>] --t 76 77.5 78.3 78.8 [--pre 75.5]
Prints, per V_<bus> channel (3 phases, PMU magnitude), the kV at each time and the rise over --pre; sorted by the level at the
first time. Shows which buses form the model's "400 kV maximum" and how much each rises before the aggregate stage-3 trips.
"""
import argparse, os, sys, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--t", type=float, nargs="+", required=True)
ap.add_argument("--pre", type=float, default=76.1); A = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
t, c = load(os.path.join(R, A.run), "v2")
buses = sorted({m.group(1) for k in c for m in [re.match(r"V_(.+)\[1\]$", k)] if m})
rows = []
for b in buses:
    try: ph = [np.asarray(c[f"V_{b}[{j}]"]) for j in (1, 2, 3)]
    except KeyError: continue
    n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3); rr = q["t"] - 12
    def at(x, w=0.1):
        m = (rr > x - w) & (rr < x + w); return float(np.mean(q["V"][m])) if m.any() else np.nan
    v0 = at(A.pre, 0.08)
    if not (300 < v0 < 500): continue                         # 400 kV buses only
    rows.append((b, v0, [at(x) for x in A.t]))
rows.sort(key=lambda z: -z[2][0])
print(f"{A.run}: kV at r {A.t} (rise over r {A.pre})")
for b, v0, vs in rows:
    print(f"{b:10s} pre {v0:6.1f} | " + "  ".join(f"{v:6.1f} ({v - v0:+5.1f})" for v in vs))
