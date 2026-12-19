r"""Cold stage A: 400 kV level per bus against a reference chain, over t 7-12 s in three windows (RUNLOG S34 sec 214). One window alone carries +-1 kV of settling.
usage: python iberia_eq\pscad\stagea_level.py <ref run a> <run a> [..]   (env PSCAD_RUNS)"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load; from pmu import pmu
B = ("CAR", "WAN_TS", "BAD_TS", "GRA_TS", "CAC", "SCE", "MAD", "VAL", "CAT", "FR"); W = ((6, 8), (8, 10), (10, 12)); R = {}
for k in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], k), "v2"); R[k] = np.array([[np.asarray(p["V"])[(p["t"] > a) & (p["t"] < b)].mean() for a, b in W] for q in B for p in [pmu(t, *(c[f"V_{q}[{z}]"] for z in (1, 2, 3)), cycles=3)]]); m = (t > 10) & (t < 12)
    print(f"{k:6s} PFR {c['PFR'][m].mean():5.0f} | " + " ".join(f"{q} {v[-1]:.1f}" + ("" if k == sys.argv[1] else " (" + "/".join(f"{x:+.1f}" for x in v - r) + ")") for q, v, r in zip(B, R[k], R[sys.argv[1]])))
