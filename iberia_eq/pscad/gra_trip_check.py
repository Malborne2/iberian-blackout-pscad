"""S34 sec 133: is the Granada trip a fixed-voltage event? V at GRA (3-cycle PMU, kV) at r 1, at the trip and its rise, per B1 record.
usage: python iberia_eq\\pscad\\gra_trip_check.py run:gra_r [run:gra_r ...]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
for a in sys.argv[1:]:
    run, g = a.split(":"); g = float(g); t, c = load(os.path.join(R, run), "v2"); out = []
    for z in ("GRA", "MAD", "CAR", "BAD"):
        try: ph = [np.asarray(c[f"V_{z}[{j}]"]) for j in (1, 2, 3)]
        except KeyError: continue
        n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3); rr = q["t"] - 12
        at = lambda x: float(np.mean(q["V"][(rr > x - 0.15) & (rr < x - 0.05)]))
        out.append(f"{z} {at(1):.1f}->{at(g):.1f} (+{at(g) - at(1):.1f})")
    print(f"{run:10s} Gra r {g:5.2f}  " + "  ".join(out))
