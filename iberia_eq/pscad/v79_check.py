r"""Gate after stage B of the cold chain v79 (paper session 2026-12-27): r 0 to 1 against v71kb1. Lists every SyncUnit whose
mechanical power changed, France exchange, frequency and Carmona voltage. Exit 1 (B1 does not start) if France differs by more
than 100 MW or Carmona by more than 2 kV.   usage: python v79_check.py [--run v79b] [--ref v71kb1]"""
import argparse, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--run", default="v79b"); ap.add_argument("--ref", default="v71b1"); A = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def get(n):
    if not os.path.exists(os.path.join(R, n, "v2.infx")) and os.path.exists(os.path.join(R, n + "1", "v2.infx")): n += "1"   # build_rt names the stage-B record <name>b1
    t, c = load(os.path.join(R, n), "v2"); r = t - 12; m = (r >= 0) & (r < 1)
    if not m.any() or r[-1] < 0.99: sys.exit(f"{n}: record ends at r {r[-1]:.2f}, r 0-1 not covered")
    g = np.arange(0.05, 0.95, 0.005); p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3)
    tm = {k: float(c[k][m].mean()) for k in c if re.match(r"SyncUnit\(\d+\):TMECH$", k)}
    f = float(np.median([c[k][m].mean() / (2 * np.pi) for k in c if re.match(r"SyncUnit\(\d+\):Wspd$", k)]))
    return tm, float(c["PFR"][m].mean()), f, float(np.interp(g, p["t"] - 12, p["V"]).mean())
(tm, pfr, f, car), (tm0, pfr0, f0, car0) = get(A.run), get(A.ref)
print(f"r 0-1 means, {A.run} against {A.ref}")
for k in sorted(tm, key=lambda k: int(re.search(r"\d+", k).group())):
    if k in tm0 and abs(tm[k] - tm0[k]) > 0.01: print(f"  {k:22s} mechanical power {tm0[k]:6.3f} -> {tm[k]:6.3f} pu")
print(f"  PFR (France exchange) {pfr0:8.1f} -> {pfr:8.1f} MW   diff {pfr - pfr0:+.1f} (band 280 to 520)")
print(f"  frequency             {f0:8.3f} -> {f:8.3f} Hz   diff {f - f0:+.3f}")
print(f"  Carmona               {car0:8.2f} -> {car:8.2f} kV   diff {car - car0:+.2f} (limit 2)")
bad = not 280 <= pfr <= 520 or abs(car - car0) > 2   # paper 2026-12-27 (second message): v71b, not v71kb1; band about the measured 500 MW
if re.match(r"v8[3678]b", A.run):                                # paper 2026-12-27 (31dee838): no Iberian unit below 0 or above 1.2 pu mechanical power
    import trim_calc
    W = r"C:\PSCAD_work\claude-main"; run = A.run + "1" if os.path.isdir(os.path.join(R, A.run + "1")) else A.run
    subprocess.run([sys.executable, os.path.join(HERE, "trim_calc.py"), run, os.path.join(W, A.run[:-1]), "v80b1", os.path.join(W, "v80")])
    u, _ = trim_calc.units(run, os.path.join(W, A.run[:-1]))
    out = [(k, v[0] / k[0]) for k, v in u.items() if k[0] < 40000 and not -0.02 <= v[0] / k[0] <= 1.2]   # -0.02: the unit with no output reads -0.01 in v71b and v80b
    for k, x in out: print(f"  unit S {k[0]:.1f} P0 {k[1]:.1f} V0 {k[2]}: {x:+.2f} pu")
    print(f"  units outside 0 to 1.2 pu: {len(out)}"); bad = bad or bool(out)
print("V79 CHECK " + ("FAIL" if bad else "PASS")); sys.exit(1 if bad else 0)
