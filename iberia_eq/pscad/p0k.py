"""Carmona means over r 5-9: P0k against v97kb1 and v100kb1 (paper 2026-12-29)."""
import numpy as np, night_common as n
from legacy_out import load
from pmu import pmu
def car(run):
    t, c = load(n.W + "/v2_runs/" + run, "v2"); p = pmu(np.asarray(t), *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3)
    r = np.asarray(p["t"]) - 12; return r, np.asarray(p["V"])
M = {}
for run in ("v100P0kb1", "v97kb1", "v100kb1"):
    r, v = car(run); m = (r >= 5) & (r <= 9); M[run] = v[m].mean(); print(f"{run:10s} Carmona mean r 5-9 {M[run]:8.3f} kV (record to r {r[-1]:.2f})")
print(f"P0k - v97kb1 {M['v100P0kb1'] - M['v97kb1']:+.3f} kV; v100kb1 - v97kb1 {M['v100kb1'] - M['v97kb1']:+.3f} kV")
