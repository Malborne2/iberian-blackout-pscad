r"""Import peak before the Iberia-France slip (S36 sec 26): AC tie PFR (20 ms mean) and the 400 kV voltages on the path at listed r.

usage: python iberia_eq\pscad\tie_peak.py <run> [<run> ...] [--at 78 79 79.3 peak]
Report ([CA] p.54/105, SOURCES 12.5): AC import 4,609 MW at r 79.62 (net 3,807), export max 5,587 MW net at r 80.52.
'peak' = the time of the most negative PFR in r 78-80.3 (import is negative in PFR).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--at", nargs="+", default=["78", "79", "79.3", "peak"]); A = ap.parse_args()
BUS = ("FR", "CAT", "CAT_S", "ARA", "N", "MAD", "CAR")
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
print("run            r      PFR MW  " + "  ".join(f"{b:>6s}" for b in BUS) + "  (kV, 20 ms mean)   f_Ib Hz")
for run in A.runs:
    p = os.path.join(RUNS, run); t, c = load(p if os.path.isdir(p) else run, "v2"); r = t - 12; dt = t[1] - t[0]
    def sm(x, w=0.02): n = max(1, int(w / dt)); return np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
    pf = sm(c["PFR"]); V = {b: sm(np.sqrt(sum(c[f"V_{b}[{i}]"] ** 2 for i in (1, 2, 3)))) for b in BUS if f"V_{b}[1]" in c}
    ws = [k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd") and abs(np.median(c[k.replace("Wspd", "POUT")])) >= 0.05]
    fi = np.median(np.array([sm(c[k], 0.2) for k in ws]) / (2 * np.pi), axis=0)
    m = (r > 78) & (r < 80.3); tp = r[m][np.argmin(pf[m])]
    for a in A.at:
        x = tp if a == "peak" else float(a); i = np.argmin(abs(r - x))
        print(f"{run:14s} {x:6.2f} {pf[i]:8.0f}  " + "  ".join(f"{V[b][i]:6.1f}" if b in V else "     -" for b in BUS) + f"   {fi[i]:.3f}")
