r"""Granada thresholds for the v23 B2 restart from PSCAD's own B1 record (RUNLOG S32 sec 21, agent claude-mac).

usage: python iberia_eq/pscad/v23_b2_spec.py [--run v23b1] [--runs-root C:\PSCAD_work\claude-mac\v2_runs] [--out iberia_eq/pscad/stageb2_v23_gra.txt]
       [--dv 0.4] [--t0 12] [--prefix v23]
Event 3 (Granada, 12:32:57.22 = r 57.22): GRA 400 kV (PMU, 3 cycles) is fitted linearly over r 50-55 of the B1 record and
extrapolated to r 57.07 (relay Trel 0.15 s before the report time); the spec gets that value and +- --dv as absolute
thresholds (make_stagec.py key gra). A threshold below GRA at r 55 would trip Granada on the restart (v18g2, S31 sec 105),
so every value is kept at least 0.3 kV above GRA(r 55).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--run", default="v23b1"); ap.add_argument("--runs-root", default=r"C:\PSCAD_work\claude-mac\v2_runs")
ap.add_argument("--out", default=os.path.join(HERE, "stageb2_v23_gra.txt")); ap.add_argument("--dv", type=float, default=0.4)
ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--prefix", default="v23", help="variant names <prefix>g1..3 (sec 22: v25r / v25c)")
ap.add_argument("--extra-file", help="sec 24: stage-C keys appended to every line if the file exists (first non-comment line), e.g. the cmU winner's "
                "aggregates / pss / relays; the v23 chain lacked them and Catalonia slipped"); a = ap.parse_args()
EX = ""
if a.extra_file and os.path.exists(a.extra_file):
    EX = next((l.strip() for l in open(a.extra_file, encoding="utf-8") if l.strip() and not l.startswith("#")), "")
    print("extra stage-C keys:", EX)
t, c = load(os.path.join(a.runs_root, a.run), "v2")
q = pmu(t, c["V_GRA[1]"], c["V_GRA[2]"], c["V_GRA[3]"], cycles=3); r = q["t"] - a.t0; m = (r >= 50) & (r <= 55)
k, b = np.polyfit(r[m], q["V"][m], 1); v55 = float(np.interp(55.0, r, q["V"])); g0 = k * 57.07 + b
vals = [max(g, v55 + 0.3) for g in (g0 - a.dv, g0, g0 + a.dv)]
print(f"{a.run}: GRA r 55 {v55:.2f} kV, slope {k:.3f} kV/s over r 50-55, extrapolated r 57.07 {g0:.2f} kV -> gra {', '.join(f'{v:.2f}' for v in vals)}")
with open(a.out, "w", encoding="utf-8") as f:
    f.write(f"# RUNLOG S32 sec 21-22 (claude-mac): {a.prefix} (Carmona case, f6 twin settings) from r 55; Granada from {a.run} (v23_b2_spec.py)\n")
    for i, v in enumerate(vals): f.write(f"{a.prefix}g{i + 1} | gra={v:.2f}" + (f" {EX}" if EX else "") + "\n")
print("wrote", a.out)
