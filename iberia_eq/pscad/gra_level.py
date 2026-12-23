"""S36 sec 5: Granada 400 kV level (GRA_TS, 3-cycle PMU, kV) at listed report times r, per run (B1 or B2 record).
Sizes a Granada-zone reactive schedule: where the level must stay below the relay threshold and where it must cross it.
usage: python iberia_eq\\pscad\\gra_level.py r1,r2,... run [run ...]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
rs = [float(x) for x in sys.argv[1].split(",")]
print("run          " + " ".join(f"r{x:>6g}" for x in rs) + "   max")
for run in sys.argv[2:]:
    t, c = load(os.path.join(R, run), "v2"); ph = [np.asarray(c[f"V_GRA_TS[{j}]"]) for j in (1, 2, 3)]
    n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3); rr = q["t"] - 12; V = q["V"]
    def at(x):
        m = (rr > x - 0.15) & (rr < x + 0.05)
        return float(np.mean(V[m])) if m.any() else float("nan")
    ok = rr > rr[0] + 0.5
    print(f"{run:12s} " + " ".join(f"{at(x):7.1f}" for x in rs) + f"  {V[ok].max():.1f}@r{rr[ok][np.argmax(V[ok])]:.2f}")
