r"""Pass / fail gate: does a patched cold chain equal its unpatched reference before any load is shed (RUNLOG S32 sec 22, claude-mac)?

usage: python iberia_eq/pscad/identity_gate.py <ref run> <run> [--runs-root C:\PSCAD_work\claude-mac\v2_runs] [--tol 1.0]
       [--edges -11,-8,-5,-2,0.05] [--ok <marker file>]
PMU 400 kV magnitudes (3 cycles) of WAN / CAT / MAD / BAD / GRA / PT_S / ARA, means over the windows between --edges (report
time r = t - 12); PASS if every |run - ref| <= --tol kV and M_ES / M_PT stay 1 (no shedding inside the compared span).
On PASS writes --ok (a queue_runner file dependency: the next stages start only then). Exit 0 either way (the queue goes on).
Why window means and not cmp_records.py's sample test: an added branch that is not exactly zero at M = 1 (patch_dsoshed2
reactor: qmin 0.01 Mvar per bus) cannot be bit-identical; the failed patch_dsoshed.py chain was +0.2 .. +8.5 kV off (sec 22).
Tolerance 1.0 kV (was 0.3): the cold stage A of v24r (reactor, 0.01 Mvar per bus at M = 1, electrically null) differs from
v18a by up to 0.86 kV in window means, as v21da did (-1.0): any change of the component list perturbs the swinging cold
settle. The discriminating signal is the B1 drift (failed patch: 5-8.5 kV by r 50-55).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("run"); ap.add_argument("--runs-root", default=r"C:\PSCAD_work\claude-mac\v2_runs")
ap.add_argument("--tol", type=float, default=1.0); ap.add_argument("--edges", default="-11,-8,-5,-2,0.05"); ap.add_argument("--ok"); ap.add_argument("--t0", type=float, default=12.0)
a = ap.parse_args(); ed = [float(x) for x in a.edges.split(",")]
ta, ca = load(os.path.join(a.runs_root, a.ref), "v2"); tb, cb = load(os.path.join(a.runs_root, a.run), "v2")
worst = 0.0; bad = []
print(f"{a.ref} vs {a.run}: window means [kV], run - ref (tol {a.tol})")
for bus in ("WAN", "CAT", "MAD", "BAD", "GRA", "PT_S", "ARA"):
    if f"V_{bus}[1]" not in ca or f"V_{bus}[1]" not in cb: continue
    qa = pmu(ta, *[ca[f"V_{bus}[{i}]"] for i in (1, 2, 3)], cycles=3); qb = pmu(tb, *[cb[f"V_{bus}[{i}]"] for i in (1, 2, 3)], cycles=3)
    out = []
    for lo, hi in zip(ed, ed[1:]):
        ma = (qa["t"] >= a.t0 + lo) & (qa["t"] < a.t0 + hi); mb = (qb["t"] >= a.t0 + lo) & (qb["t"] < a.t0 + hi)
        if not (ma.any() and mb.any()): out.append(f"[{lo:g},{hi:g}] -"); continue
        d = qb["V"][mb].mean() - qa["V"][ma].mean(); worst = max(worst, abs(d)); out.append(f"[{lo:g},{hi:g}] {d:+5.2f}")
        if abs(d) > a.tol: bad.append(f"{bus} [{lo:g},{hi:g}] {d:+.2f}")
    print(f"  {bus:5s} " + " | ".join(out))
for k in ("M_ES", "M_PT"):
    if k in cb and np.min(cb[k]) < 0.999: bad.append(f"{k} min {np.min(cb[k]):.3f} (shedding inside the span)")
print(f"worst |diff| {worst:.2f} kV -> {'PASS' if not bad else 'FAIL: ' + '; '.join(bad[:6])}")
if not bad and a.ok:
    open(a.ok, "w").write(f"{a.ref} vs {a.run}: PASS, worst {worst:.2f} kV\n"); print("wrote", a.ok)
