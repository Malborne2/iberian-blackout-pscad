r"""S36 sec 132 (paper condition for v76p4h): PFR mean of the run against v76kb1 over r 2-5 and r 50-55; stop if the difference at r 2-5 is above 45 MW.
Paper 2026-12-27 (S36 sec 159): at r 50-55 a measure active from r 0 changes the tie flow itself, so that window is only reported.
A window the run has not reached yet is reported as open. --run may be a full folder (a live build folder).
usage: python iberia_eq\pscad\p4h_pfr_check.py [--run v76p4hkb1] [--ctl v76kb1]
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--run", default="v76p4hkb1"); ap.add_argument("--ctl", default="v76kb1"); ap.add_argument("--limit", type=float, default=45.0); a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def read(tag): t, c = load(os.path.join(RUNS, tag), "v2"); return t - 12.0, np.asarray(c["PFR"]).ravel()
(ra, pa), (rb, pb) = read(a.run), read(a.ctl); bad = 0
for lo, hi in ((2.0, 5.0), (50.0, 55.0)):
    if ra[-1] < hi - 0.02: print(f"r {lo:g}-{hi:g}: open (run at r {ra[-1]:.2f})"); continue
    x, y = (float(p[(r >= lo) & (r <= hi)].mean()) for r, p in ((ra, pa), (rb, pb))); report = lo >= 50; ok = report or abs(x - y) <= a.limit; bad += not ok
    print(f"{'info' if report else 'ok  ' if ok else 'FAIL'} r {lo:g}-{hi:g}: PFR {x:8.1f} vs {y:8.1f} MW, diff {x - y:+.1f} ({'reported only' if report else f'limit {a.limit:g}'})")
print("PFR CHECK " + ("FAIL" if bad else "PASS (open windows not judged)")); sys.exit(1 if bad else 0)
