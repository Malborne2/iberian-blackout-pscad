r"""Post-r 81 overshoot of PSCAD records (RUNLOG S34 sec 156): 3-cycle PMU magnitude of CAR / WAN / MAD 400 kV, max over r 81.0-81.5,
81.5-83.5, and mean r 81.5-83.0 (report Carmona Fig 3-7b ~456-461 kV). usage: python iberia_eq\pscad\post81.py <run> [<run> ..]"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
print(f"{'run':14s} " + " ".join(f"{b+' '+w:>13s}" for b in ("CAR", "WAN", "MAD") for w in ("max81-81.5", "max81.5-83.5", "mean81.5-83")))
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); out = []
    for b in ("CAR", "WAN", "MAD"):
        p = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); r = p["t"] - 12.0; v = p["V"]
        for a_, b_, f in ((81.0, 81.5, np.max), (81.5, 83.5, np.max), (81.5, 83.0, np.mean)):
            w = (r >= a_) & (r <= b_); out.append(f"{f(v[w]):13.1f}" if w.any() else f"{'-':>13s}")
    print(f"{run:14s} " + " ".join(out))
