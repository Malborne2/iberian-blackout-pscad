r"""Internal Iberian split check of PSCAD runs (S31 sec 103): machine speeds (Hz) after separation, per run.

usage: python iberia_eq\pscad\speed_split.py <run> [<run> ...] [--times 80.5 81.2 82 83 84] [--t0 12]
For each run under C:\PSCAD_work\v2_runs: every SyncUnit / PumpUnit speed in Hz (Wspd / 2 pi, rad/s) at the given r, the end
time, and the frequency of bus CAT (and PT_N) minus MAD (sec 103: Catalonia splits off; unit order changes between builds). Units also print their mean POUT at r 76.1-76.6 (MW) to identify them.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--times", type=float, nargs="+", default=[80.5, 81.2, 82.0, 83.0, 84.0])
ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--units", action="store_true", help="print each unit's row"); a = ap.parse_args()
for run in a.runs:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - a.t0
    names = sorted(n for n in c if n.endswith(":Wspd") and n.startswith("SyncUnit"))
    W = {n: np.asarray(c[n]) for n in names}                                # Wspd in rad/s (stage C starts at r 76)
    times = [x for x in a.times if x <= r[-1]]
    hz = lambda n, x: np.interp(x, r, W[n]) / (2 * np.pi)
    fb = {}                                                     # sec 103: bus frequencies (0.5 s means, robust to the unit order)
    for b in ("CAT", "MAD", "PT_N"):
        q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); qr = q["t"] - a.t0
        fb[b] = [np.mean(q["f"][(qr > x - 0.25) & (qr < x + 0.25)]) for x in times]
    print(f"{run}: ends r {r[-1]:.2f}; f(CAT) - f(MAD) " + "; ".join(f"r {x:g} {fb['CAT'][i] - fb['MAD'][i]:+.2f}" for i, x in enumerate(times))
          + " Hz; f(PT_N) - f(MAD) " + "; ".join(f"{fb['PT_N'][i] - fb['MAD'][i]:+.2f}" for i in range(len(times))))
    if a.units:
        for n in names:
            p = c.get(n.replace(":Wspd", ":POUT")); p75 = np.mean(np.asarray(p)[(r > 76.1) & (r < 76.6)]) if p is not None else np.nan
            print(f"   {n.split(':')[0]:12s} P76 {p75:7.3f} | " + " ".join(f"{hz(n, x):6.2f}" for x in times))
