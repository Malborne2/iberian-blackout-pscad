"""S34 sec 134: measured V-Q droop of each Spanish unit in a PSCAD B1 record, r 1 -> r 54 (for rise_droop_lf.py).
Identity by the build's CALL order and P0 (slip_centre_op.map_calls logic). VIT[1]: terminal voltage pu (RMS);
D = -dV[pu] / (dQ[Mvar] / 100), dV relative to the r 1 value. Prints one line per unit and a JSON of D per LF gen name.
usage: python iberia_eq\\pscad\\unit_droop.py <run> <work> [--a 1] [--b 54]
"""
import argparse, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("work"); ap.add_argument("--a", type=float, default=1.0)
ap.add_argument("--b", type=float, default=54.0); A = ap.parse_args()
bf = os.path.join(A.work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
for x in re.findall(r'Path="Main\(0\)\\((?:Sync|Pump)Unit\(\d+\))', mp):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); calls = []
for d, args in re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((.*?)\)\s*\n", fs, flags=re.S):
    v = [x.strip() for x in args.split(",")]; o = 0 if d == "SyncUnit" else 1; calls.append((d, float(v[o]), float(v[o + 5])))
G = {660.0: "G1", 1045.0: "G2", 1692.0: "G3", 570.0: "G4", 290.0: "G5", 320.0: "G6", 330.0: "G7", 600.0: "G8",
     -1049.0: "M1", -1017.0: "M2"}
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2"); out = {}
for inst, (d, sb, p0) in zip(order, calls):
    nm = G.get(p0)
    if nm is None or f"{inst}:QOUT" not in c: continue
    V = np.asarray(c[f"{inst}:VIT[1]"]); tt = t - 12; Q = np.asarray(c[f"{inst}:QOUT"]) * sb   # VIT[1] = terminal V pu (RMS)
    at = lambda x, y, s: float(np.mean(y[(s > x - 0.2) & (s < x + 0.2)]))
    v1, v2 = at(A.a, V, tt[:len(V)]), at(A.b, V, tt[:len(V)]); q1, q2 = at(A.a, Q[:len(tt)], tt[:len(Q)]), at(A.b, Q[:len(tt)], tt[:len(Q)])
    dv = (v2 - v1) / v1; D = -dv / ((q2 - q1) / 100.0) if abs(q2 - q1) > 1 else float("nan")
    out[nm] = D; print(f"{nm} {inst:14s} Sb {sb:6.0f} Q {q1:7.1f}->{q2:7.1f} Mvar  V {dv * 100:+5.2f} %  D {D:.4f}")
print("JSON", json.dumps(out))
