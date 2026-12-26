r"""S36 sec 97 (paper condition 2): P4n stage B1 at r 5 against the control v76kb1. Per 400 kV bus: mean difference over r 0-1 and r 4-5;
PFR difference: peak-to-peak over r 0-2.5 and r 2.5-5. GROWING if the late value exceeds the early one by more than 30 % and 0.3 kV / 10 MW.
Unit swings: run machine_check.py over t 12-14.5 and 14.5-17 separately and compare.
usage: python iberia_eq\pscad\p4n_r5_check.py [--run v76p4nkb1] [--ctl v76kb1]
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load; from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--run", default="v76p4nkb1"); ap.add_argument("--ctl", default="v76kb1"); a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ta, ca = load(os.path.join(RUNS, a.run), "v2"); tb, cb = load(os.path.join(RUNS, a.ctl), "v2")
r_a, r_b = ta - 12.0, tb - 12.0
print(f"{a.run} vs {a.ctl}: {a.run} reaches r {r_a[-1]:.2f}")
def kv(t, c, b):                                       # same as measure_gate: positive-sequence magnitude from phases [1..3]
    p = pmu(t, *(c[f"{b}[{k}]"] for k in (1, 2, 3)), cycles=3); return p["t"] - 12.0, p["V"]
def win(t, x, lo, hi): m = (t >= lo) & (t < hi); return x[m]
grow = []
buses = sorted({m.group(1) for k in ca if (m := re.match(r"(V_\w+)\[1\]$", k)) and k in cb})
for k in buses:
    (pa_, va), (pb_, vb) = kv(ta, ca, k), kv(tb, cb, k)
    e = np.nanmean(win(pa_, va, 0, 1)) - np.nanmean(win(pb_, vb, 0, 1)); l = np.nanmean(win(pa_, va, 4, 5)) - np.nanmean(win(pb_, vb, 4, 5))
    g = abs(l) > 1.3 * abs(e) and abs(l) - abs(e) > 0.3
    if g: grow.append(k)
    print(f"{'GROW' if g else 'ok  '} {k:18s} r0-1 {e:+7.3f} kV   r4-5 {l:+7.3f} kV")
if "PFR" in ca and "PFR" in cb:
    pa, pb = np.asarray(ca["PFR"]).ravel(), np.asarray(cb["PFR"]).ravel(); pbi = np.interp(r_a, r_b, pb); d = pa - pbi
    e, l = np.ptp(win(r_a, d, 0, 2.5)), np.ptp(win(r_a, d, 2.5, 5))
    g = l > 1.3 * e and l - e > 10
    if g: grow.append("PFR")
    print(f"{'GROW' if g else 'ok  '} PFR difference peak-to-peak r0-2.5 {e:6.1f} MW   r2.5-5 {l:6.1f} MW")
print("R5 CHECK: " + ("GROWING " + ", ".join(grow) if grow else "no growing difference"))
