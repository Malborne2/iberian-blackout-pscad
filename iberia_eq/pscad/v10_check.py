r"""Part II P10 at a reduced size (S36 sec 85; paper session 2026-12-26): is the case the "10 kV lower" one?
Mean of the four zone buses GRA, BAD, SCE, CAC, record vs control (v76kb1), positive = lower in the record.
Pass: at r 29.5-30.5 the drop is 5-15 kV, and over r 50-55 it is 10 +/- 3 kV. Exit 1 otherwise (the chain stops before stage B2).
usage: python iberia_eq\pscad\v10_check.py --rec v76p10s600kb1 --ctl v76kb1
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load; from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--ctl", default="v76kb1"); a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); B = ("GRA", "BAD", "SCE", "CAC")
def mean_v(run, lo, hi):
    t, c = load(os.path.join(RUNS, run), "v2"); out = []
    for b in B:
        p = pmu(t, *(c[f"V_{b}[{k}]"] for k in (1, 2, 3)), cycles=3); r = p["t"] - 12; v = p[[k for k in p if k != "t"][0]]; m = (r >= lo) & (r <= hi)
        if not m.any(): sys.exit(f"{run}: no samples at r {lo}-{hi}")
        out.append(float(np.nanmean(v[m])))
    return np.array(out)
bad = 0
for lo, hi, lo_ok, hi_ok in ((29.5, 30.5, 5.0, 15.0), (50.0, 55.0, 7.0, 13.0)):
    d = mean_v(a.ctl, lo, hi) - mean_v(a.rec, lo, hi); ok = lo_ok <= d.mean() <= hi_ok; bad += not ok
    print(f"r {lo:g}-{hi:g}: drop {d.mean():+.2f} kV (GRA {d[0]:+.1f}, BAD {d[1]:+.1f}, SCE {d[2]:+.1f}, CAC {d[3]:+.1f}), band {lo_ok:g}-{hi_ok:g}: {'ok' if ok else 'FAIL'}")
print("V10 CHECK " + ("PASS" if not bad else "FAIL")); sys.exit(1 if bad else 0)
