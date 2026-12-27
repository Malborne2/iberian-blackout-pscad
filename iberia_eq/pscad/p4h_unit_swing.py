r"""S36 sec 135 (paper condition for v76p4h: stop if a unit swing grows): per synchronous unit, peak-to-peak of (P run - P control) over
r 0.5-3 and r 3-5.5, after a 0.5 s moving mean (the raw samples carry the restart transient and ripple). GROWING if the late value exceeds the early one by more than 30 % and 10 MW (the rule of p4n_r5_check.py for PFR).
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
(ra, U), (rb, C) = units(a.run, a.build), units(a.ctl, a.ctl_build); pool = {}; grow = []
for S, P0, n, p in C: pool.setdefault((S, P0), []).append(p)
for S, P0, n, p in U:
    L = pool.get((S, P0))
    if not L: continue                                                       # a unit the control lacks (condensers)
    sm = lambda x: np.convolve(x, np.ones(500) / 500, "same")
    i = min(range(len(L)), key=lambda k: abs(np.mean(np.interp(ra[ra <= 1], rb, L[k])) - np.mean(p[ra <= 1]))); d = sm(p - np.interp(ra, rb, L.pop(i)))
    e, l = (float(np.ptp(d[(ra >= lo) & (ra < hi)])) for lo, hi in ((0.5, 3.0), (3.0, 5.5)))
    g = l > 1.3 * e and l - e > 10
    if g: grow.append(n)
    if g or max(e, l) > 10: print(f"{'GROW' if g else 'ok  '} {n:13s} S {S:7.1f} P0 {P0:7.1f}: r0.5-3 {e:6.1f} MW   r3-5.5 {l:6.1f} MW")
print("UNIT SWING CHECK: " + ("GROWING " + ", ".join(grow) if grow else "no growing difference"))
