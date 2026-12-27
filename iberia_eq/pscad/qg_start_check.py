r"""S36 sec 162 (paper, in place of bit identity): grid code case against v78pkS24 at r 0-1, before the control acts: means of CAR, WAN, BAD, SCE,
GRA within 0.5 kV, PFR within 5 MW. Reports only (nothing depends on it).
usage: python iberia_eq\pscad\qg_start_check.py --run v78pcS24b1 [--ref v78pkS24b1]
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--ref", default="v78pkS24b1"); a = ap.parse_args()
def means(tag):
    t, c = load(os.path.join(RUNS, tag), "v2"); r = t - 12.0; w = (r >= 0) & (r <= 1.0)
    m = {b: float((np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"]) ** 2 for i in (1, 2, 3))))[w].mean()) for b in ("CAR", "WAN", "BAD", "SCE", "GRA")}
    m["PFR"] = float(np.asarray(c["PFR"]).ravel()[w].mean()); return m
x, y = means(a.run), means(a.ref); bad = 0
for k in x:
    lim = 5.0 if k == "PFR" else 0.5; ok = abs(x[k] - y[k]) <= lim; bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {k:4s} {x[k]:8.2f} vs {y[k]:8.2f} diff {x[k] - y[k]:+.2f} (limit {lim:g})")
print("START CHECK " + ("FAIL" if bad else "PASS")); sys.exit(1 if bad else 0)
