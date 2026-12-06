r"""Calibrate fullnet_swing.py's Catalan machine model (damper torque D, reactance xd) on every exported PSCAD record (RUNLOG S32
sec 8, agent claude-mac).

usage: python iberia_eq/pscad/fullnet_calib.py [--runs r1 r2 ...] [--D 0 2 5 10 20] [--xd 0.6 0.45] [--jobs 8] [--out fullnet_calib.txt]
Why: fullnet_swing (validated S31 sec 120 on r1a / np / npt4 / tv803 / tv805) predicts a pole slip (676 / 688 deg) for cmA3, which
PSCAD keeps in step (22 / 24 deg); the static network at the recorded states matches PSCAD within ~20 kV (slip_centre_op --lf2
--at 80.0-80.6), so the error is in the swing of the three Catalan machines (classical, no damper torque by default).
For every record: PSCAD truth = slip_check.py (G2 / G3 rotor angle vs G1, from Wspd); model = fullnet_swing.py <run> --var
d<D>x<xd>:D=..,xd=.. (one process per record, every grid point in it). Score per grid point: verdicts right (slip = max > 180 deg)
out of N, and the mean |log10(model max / PSCAD max)|.
"""
import argparse, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
ALL = ["v18g2c_r1ac", "v18g2c_npc", "v18g2c_npt4c", "v18g2c_tv803c", "v18g2c_tv805c", "v18g2c_n16_24c", "v18g2c_e3cc", "v18g2c_r2dc",
       "v18g2c_rc1c", "v18g2c_rc6c", "v18g2c_cmA2c", "v18g2c_cmA3c", "v18g2c_cmA5c"]
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", default=ALL); ap.add_argument("--D", nargs="+", type=float, default=[0, 2, 5, 10, 20])
ap.add_argument("--xd", nargs="+", type=float, default=[0.6, 0.45]); ap.add_argument("--jobs", type=int, default=8)
ap.add_argument("--out", default=os.path.join(HERE, "fullnet_calib.txt")); A = ap.parse_args()
PY = sys.executable; ENV = dict(os.environ)
grid = [(D, x) for x in A.xd for D in A.D]; tag = lambda D, x: f"d{D:g}x{x:g}".replace(".", "p")
def truth(run):
    o = subprocess.run([PY, os.path.join(HERE, "slip_check.py"), run], capture_output=True, text=True, cwd=ROOT, env=ENV).stdout
    m = re.search(r"max\s+(\d+)/\s*(\d+) deg", o); return (int(m.group(1)), int(m.group(2))) if m else None
def model(run):
    var = [f"{tag(D, x)}:D={D:g},xd={x:g}" for D, x in grid]
    o = subprocess.run([PY, os.path.join(HERE, "fullnet_swing.py"), run, "--var"] + var, capture_output=True, text=True, cwd=ROOT, env=ENV).stdout
    res = {}
    for t, a, b in re.findall(r"^(\S+)\s*: G2 / G3 rotor angle vs G1: max\s+(\d+) /\s+(\d+) deg", o, flags=re.M): res[t] = (int(a), int(b))
    return res, o
with ThreadPoolExecutor(A.jobs) as ex:
    T = dict(zip(A.runs, ex.map(truth, A.runs))); M = dict(zip(A.runs, ex.map(model, A.runs)))
import math
lines = [f"PSCAD truth (slip_check) and fullnet_swing G2 / G3 max deg per grid point (D pu power per pu speed, xd pu)"]
lines.append(f"{'run':18s} {'PSCAD':>11s} " + " ".join(f"{tag(D, x):>11s}" for D, x in grid))
for run in A.runs:
    t = T[run]; res = M[run][0]
    lines.append(f"{run:18s} {t[0] if t else '?':>5}/{t[1] if t else '?':<5} " + " ".join(f"{res.get(tag(D, x), ('?', '?'))[0]:>5}/{res.get(tag(D, x), ('?', '?'))[1]:<5}" for D, x in grid))
lines.append("score: verdicts right / N, mean |log10 ratio| of max(G2, G3)")
for D, x in grid:
    ok = n = 0; err = []
    for run in A.runs:
        t = T[run]; r_ = M[run][0].get(tag(D, x))
        if not t or not r_: continue
        n += 1; ok += (max(t) > 180) == (max(r_) > 180); err.append(abs(math.log10(max(max(r_), 1) / max(max(t), 1))))
    lines.append(f"  {tag(D, x):10s} {ok}/{n}  {sum(err) / max(len(err), 1):.3f}")
open(A.out, "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
for run in A.runs:
    if not M[run][0]: print(f"--- {run}: no parsed result; tail:\n" + "\n".join(M[run][1].splitlines()[-5:]))
