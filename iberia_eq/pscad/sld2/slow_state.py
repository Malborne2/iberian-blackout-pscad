"""Slow-state comparison of run records: per-cycle (20 ms) RMS of 3-phase voltages and means of scalar channels,
printed at given times for several runs side by side. Used to judge rebuild drift (instantaneous waveforms differ in
phase after round-off divergence, so rec_compare max-diffs overstate it).
usage: python slow_state.py --t 30,50,60,66.9 --ch V_GRA_TS,V_BAD_TS,PVr_CAT,PVr_MAD,AMC run1 run2 ...  (run = record dir)"""
import argparse, os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); from legacy_out import load
from recnames import renamed
p = argparse.ArgumentParser(); p.add_argument("runs", nargs="+"); p.add_argument("--t", default="30,50,60,66.9")
p.add_argument("--ch", default="V_GRA_TS,V_GRA,V_BAD_TS,V_CAT,PVr_CAT,PVr_MAD,PVF_CAT,AMC,PFR"); p.add_argument("--win", type=float, default=0.02)
p.add_argument("--held", help="t0,t1: list channels constant over [t0,t1] in every run that differ between runs")
p.add_argument("--works", help="comma list of build folders (one per run) to rename unit channels across builds")
A = p.parse_args(); T = [float(x) for x in A.t.split(",")]; CH = A.ch.split(",")
def val(t, c, name, t0):
    m = (t >= t0 - A.win) & (t < t0)
    if f"{name}[1]" in c: return np.sqrt(np.mean([np.mean(np.asarray(c[f"{name}[{k}]"])[m] ** 2) for k in (1, 2, 3)]))
    return float(np.mean(np.asarray(c[name])[m])) if name in c else float("nan")
D = []
for r in A.runs:
    t, c = load(r, "v2"); t = np.asarray(t)
    if A.works: c = renamed(c, A.works.split(",")[len(D)])
    D.append((os.path.basename(r.rstrip("/\\")), t, c))
print("channel      t   " + "".join(f"{n:>16}" for n, _, _ in D))
for name in CH:
    for t0 in T:
        print(f"{name:10} {t0:6.2f} " + "".join(f"{val(t, c, name, t0):16.6g}" if t[0] < t0 <= t[-1] else f"{'-':>16}" for _, t, c in D))
if A.held:
    t0, t1 = (float(x) for x in A.held.split(",")); rows = []
    for k in D[0][2]:
        v = []
        for _, t, c in D:
            if k not in c: break
            x = np.asarray(c[k])[(t >= t0) & (t <= t1)]
            if x.size == 0 or np.ptp(x) > 1e-9 * max(1, abs(x[0])): break
            v.append(x[0])
        else:
            if np.ptp(v) > 1e-9 * max(1, max(abs(q) for q in v)): rows.append((np.ptp(v) / max(1e-12, max(abs(q) for q in v)), k, v))
    print(f"held over {t0}-{t1} s and different between runs: {len(rows)}")
    for r, k, v in sorted(rows, reverse=True): print(f"{k[:14]+'..'+k[-30:]:46}" + "".join(f"{q:16.7g}" for q in v) + f"   rel {r:.2e}")
