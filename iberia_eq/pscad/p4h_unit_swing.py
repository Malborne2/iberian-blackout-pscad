r"""S36 sec 136 (paper's corrected condition, v76p4h and later chains): does a swing grow? Per synchronous unit and for PFR: peak-to-peak of the
run ITSELF after a 0.5 s mean, over r 5-10 and r 10-20. GROWING if the later window is more than 30 % and 10 MW above the earlier one AND above the
control's value in the later window. Judged when the run has reached r 20. The old measure (peak-to-peak of run minus control, sec 135) is
printed as information only: two runs with the same swing and different phase give a growing difference.
Units are mapped as in machine_check.py (POUT channels in infx order = CALL SyncUnitDyn order) and paired by Sbase and P0.
usage: python iberia_eq\pscad\p4h_unit_swing.py --run <record or folder> --build <work> [--ctl v76kb1] [--ctl-build <work>]
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--build", required=True); ap.add_argument("--ctl", default="v76kb1")
ap.add_argument("--ctl-build", default=r"C:\PSCAD_work\claude-main\v76k"); a = ap.parse_args()
def units(rec, build):
    f = open(os.path.join(build, "v2.gf81_x86", "Main.f"), encoding="utf-8", errors="replace").read().replace("&\n     &", "")
    calls = [[x.strip() for x in m.group(1).split(",")] for m in re.finditer(r"CALL SyncUnitDyn\(([^)]*)\)", f)]
    inf = open(os.path.join(RUNS, rec, "v2.infx"), encoding="utf-8", errors="replace").read()
    ch = sorted((int(i), n) for n, i in re.findall(r'<Analog name="Main\(0\)\\(SyncUnit\(\d+\)):POUT" index="(\d+)"', inf))
    t, c = load(os.path.join(RUNS, rec), "v2")
    return t - 12.0, [(round(float(k[1]), 1), round(float(k[6]), 1), n, c[n + ":POUT"] * float(k[1])) for (_, n), k in zip(ch, calls)]
(ra, U), (rb, C) = units(a.run, a.build), units(a.ctl, a.ctl_build); pool = {}; grow = []; W1, W2 = (5.0, 10.0), (10.0, 20.0)
def sm(x): return np.convolve(x, np.ones(500) / 500, "same")               # 0.5 s mean (1 ms samples)
def ptp(r, x, w): return float(np.ptp(x[(r >= w[0]) & (r < w[1])]))
for S, P0, n, p in C: pool.setdefault((S, P0), []).append(p)
rows = []
for S, P0, n, p in U:
    L = pool.get((S, P0))
    if not L: continue                                                       # a unit the control lacks (condensers)
    i = min(range(len(L)), key=lambda k: abs(np.mean(np.interp(ra[ra <= 1], rb, L[k])) - np.mean(p[ra <= 1]))); rows.append((f"{n} S {S:.0f} P0 {P0:.0f}", p, L.pop(i)))
pfr = [np.asarray(load(os.path.join(RUNS, t), "v2")[1]["PFR"]).ravel() for t in (a.run, a.ctl)]; rows.append(("PFR", pfr[0][:len(ra)] if len(pfr[0]) >= len(ra) else np.pad(pfr[0], (0, len(ra) - len(pfr[0])), "edge"), pfr[1]))   # a live record grows between reads
if ra[-1] < W2[1] - 0.02: print(f"UNIT SWING CHECK: open, run at r {ra[-1]:.2f} (judged at r 20)"); sys.exit(0)
for n, p, c in rows:
    x, y = sm(p), sm(c); e, l, cl = ptp(ra, x, W1), ptp(ra, x, W2), ptp(rb, y, W2)
    g = l > 1.3 * e and l - e > 10 and l > cl
    if g: grow.append(n)
    d = x - np.interp(ra, rb, y)
    if g or n == "PFR" or max(e, l) > 30: print(f"{'GROW' if g else 'ok  '} {n:36s} run r5-10 {e:6.1f}  r10-20 {l:6.1f} MW | control r10-20 {cl:6.1f} | (info: run-control {ptp(ra, d, W1):6.1f} {ptp(ra, d, W2):6.1f})")
print("UNIT SWING CHECK: " + ("GROWING " + ", ".join(grow) if grow else "no growing swing")); sys.exit(1 if grow else 0)
