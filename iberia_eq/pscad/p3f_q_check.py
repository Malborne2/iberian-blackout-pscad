r"""S36 sec 146 (paper condition for v76p3F, before stage C): at r 75 (mean r 74.5-75.5) every main synchronous unit absorbs more than in the control,
none beyond 0.45 pu of its rating, and no new oscillation (peak-to-peak of Q over r 65-75 not more than 30 % and 10 Mvar above the control's).
usage: python iberia_eq\pscad\p3f_q_check.py --run v76p3Fkgb --build <work> [--ctl v76kgb --ctl-build <work>]
"""
import argparse, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); import sys; sys.path.insert(0, HERE); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--build", required=True); ap.add_argument("--ctl", default="v76kgb")
ap.add_argument("--ctl-build", default=r"C:\PSCAD_work\claude-main\v76kg"); a = ap.parse_args()
def units(rec, build):
    f = open(os.path.join(build, "v2.gf81_x86", "Main.f"), encoding="utf-8", errors="replace").read().replace("&\n     &", "")
    calls = [[x.strip() for x in m.group(1).split(",")] for m in re.finditer(r"CALL SyncUnitDyn\(([^)]*)\)", f)]
    inf = open(os.path.join(RUNS, rec, "v2.infx"), encoding="utf-8", errors="replace").read()
    ch = sorted((int(i), n) for n, i in re.findall(r'<Analog name="Main\(0\)\\(SyncUnit\(\d+\)):POUT" index="(\d+)"', inf))
    t, c = load(os.path.join(RUNS, rec), "v2")
    return t - 12.0, [(n, float(k[1]), round(float(k[6]), 1), np.asarray(c[n + ":QOUT"]).ravel()) for (_, n), k in zip(ch, calls)]
(r1, U), (r2, C) = units(a.run, a.build), units(a.ctl, a.ctl_build); bad = []
m = lambda r, x, lo, hi: float(x[(r >= lo) & (r < hi)].mean()); pp = lambda r, x: float(np.ptp(np.convolve(x, np.ones(500) / 500, "same")[(r >= 65) & (r < 75)]))
print(f"{a.run} against {a.ctl}: Q [Mvar] at r 74.5-75.5 (negative = absorbing)")
used = set()
for n, S, P0, q in U:
    if S >= 50000: continue
    L = [x for n_, s, p, x in C if s == S and p == P0 and n_ not in used]
    n2 = [n_ for n_, s, p, x in C if s == S and p == P0 and n_ not in used]
    i = min(range(len(L)), key=lambda k: abs(m(r2, L[k], 55, 56) - m(r1, q, 55, 56))); cq = L[i]; used.add(n2[i])
    q1, q0 = m(r1, q, 74.5, 75.5) * S, m(r2, cq, 74.5, 75.5) * S; a1, a0 = pp(r1, q) * S, pp(r2, cq) * S
    why = [w for w, c in (("absorbs not more", q1 >= q0), ("beyond 0.45 pu", q1 < -0.45 * S), ("oscillates", a1 > 1.3 * a0 and a1 - a0 > 10)) if c]
    if why: bad.append(n)
    print(f"  {'FLAG' if why else 'ok  '} {n:13s} S {S:6.0f} P0 {P0:6.0f}: Q {q1:+7.1f} vs {q0:+7.1f} (diff {q1 - q0:+7.1f}; {q1 / S:+.3f} pu); swing r65-75 {a1:5.1f} vs {a0:5.1f}  {', '.join(why)}")
print("P3F Q CHECK: " + ("FAIL " + ", ".join(bad) if bad else "PASS")); sys.exit(1 if bad else 0)
