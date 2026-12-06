r"""Relay thresholds of the named RES plants from a cold-stage run, for a chosen pre-event window (S31 sec 77).
usage: python iberia_eq\pscad\relay_thr.py v11a [--pre 6,12]
The cold stage still carries a ~5 s period swing at 8-12 s (tie +-80 MW, BAD_TS +-4 kV, S31 sec 77): a 1.5 s window lands
on a crest; 6-12 s spans more than one period. Prints threshold = mean PMU V + report dV per plant, in twin --rly-abs form."""
import argparse, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--pre", default="6,12"); a = ap.parse_args(); w0, w1 = map(float, a.pre.split(","))
NAMED = {"R2_Badajoz4a": ("BAD_TS", 435.0 - 412.5), "R3_Badajoz4b": ("BAD_TS", 438.7 - 412.5), "R4_Badajoz5b1": ("BAD_TS", 443.0 - 412.5),
         "R7_BadajozTS3": ("BAD_TS", 447.7 - 412.5), "R6_Sevilla": ("WAN_TS", 437.7 - 413.5), "R9_Cadiz": ("WAN_TS", 26.6), "R8_Caceres": ("CAC", 444.3 - 406.0),
         "R5_Segovia": ("CYL", 17.4), "R10_Malaga": ("GRA", 448.6 - 415.0), "R11_Cuenca": ("VAL", 28.4)}   # = build_rt.py NAMED (Sbase keys)
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag), "v2"); out = []
for nm, (b, dv) in NAMED.items():
    q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); m = (q["t"] >= w0) & (q["t"] < w1); pre = float(q["V"][m].mean())
    print(f"{nm:14s} {b:7s} pre {pre:6.1f} + {dv:4.1f} = {pre + dv:6.1f} kV"); out.append(f"{nm}={pre + dv:.1f}")
print("--rly-abs " + " ".join(out))
