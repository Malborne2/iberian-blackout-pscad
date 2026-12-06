r"""Where the Iberia - CE slip centre sits in a PSCAD run (S31 sec 106): per bus, the lowest 400 kV voltage and the
frequency deviation from MAD over a window.

usage: python iberia_eq\pscad\slip_centre.py <run> [<run> ...] [--win 80.5 81.6] [--t0 12]
Report reference ([FR] Fig 3-10, p.132): before separation (12:33:21.5) Can Jardi (Barcelona, bus CAT) follows the
Iberian frequency like Carmona / La Cereal / Xove; only Hernani (bus N, west tie) swings toward CE. So the voltage
minimum of the slip belongs at the border (N / FR side), not in CAT.
Bus voltages from the 3-cycle PMU (kV LL rms); bus list = every V_<bus>[1..3] channel in the run.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--win", type=float, nargs=2, default=[80.5, 81.6])
ap.add_argument("--t0", type=float, default=12.0); a = ap.parse_args()
for run in a.runs:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2")
    buses = sorted({n[2:-3] for n in c if n.startswith("V_") and n.endswith("[1]")})
    Q = {}
    for b in buses:
        q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); qr = q["t"] - a.t0
        k = (qr >= a.win[0]) & (qr <= a.win[1]); Q[b] = (qr[k], q["V"][k], q["f"][k])
    rm, fm = Q["MAD"][0], Q["MAD"][2]
    rows = []
    for b in buses:
        rr, v, f = Q[b]; i = int(np.argmin(v)); df = f - np.interp(rr, rm, fm)
        rows.append((v[i], b, rr[i], df.max(), df.min()))
    print(f"{run} window r {a.win[0]:g}-{a.win[1]:g}: bus | min kV at r | f - f(MAD) max / min Hz   (lowest first)")
    for v, b, ri, dmx, dmn in sorted(rows):
        print(f"  {b:7s} {v:6.1f} @ {ri:6.2f} | {dmx:+5.2f} / {dmn:+5.2f}")
