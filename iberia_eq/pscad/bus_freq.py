r"""Bus PMU frequencies in the slip vs Carmona (RUNLOG S34 sec 3, agent claude-main): which buses sit near the slip centre.

usage: python iberia_eq\pscad\bus_freq.py <run> [--from 79.5 --to 82.0] [--cycles 2]
[FR] Fig 3-10 (p.132; S31 sec 106): before separation Can Jardi (Barcelona, model bus CAT) follows Carmona (CAR), La Cereal and
Xove within ~0.1 Hz; only the border substations (Hernani) swing with CE, with high RoCoF. A bus near the slip centre shows large
PMU-frequency excursions each time the angle across it passes 180 deg. Prints per bus: max |f_bus - f_CAR| and the RMS over the
window, plus the minimum PMU voltage [pu].
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--from", dest="r0", type=float, default=79.5)
ap.add_argument("--to", dest="r1", type=float, default=82.0); ap.add_argument("--cycles", type=int, default=2); A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2")
Q = {}
for b in ("CAR", "MAD", "ARA", "N", "CAT_S", "CAT", "FR", "VAL", "SCE"):
    if f"V_{b}[1]" in c: Q[b] = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=A.cycles)
tr = Q["CAR"]["t"] - 12.0; m = (tr >= A.r0) & (tr <= A.r1); fc = Q["CAR"]["f"]
print(f"{A.run}: bus PMU frequency minus Carmona (CAR), r {A.r0}-{A.r1}, {A.cycles}-cycle PMU; report: Can Jardi (CAT) within ~0.1 Hz")
print("  bus   | max |df| Hz | rms df Hz | min V pu")
for b, q in Q.items():
    df = q["f"][m] - fc[m]
    print(f"  {b:5s} | {np.nanmax(np.abs(df)):10.2f} | {np.sqrt(np.nanmean(df ** 2)):9.2f} | {np.nanmin(q['V'][m]) / 400:7.2f}")
