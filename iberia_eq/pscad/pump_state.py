r"""Recorded state of every PumpUnit around its trip (RUNLOG S34 sec 4, agent claude-main): what a disconnected pump motor looks
like in the record, to set the replay's 'off' rule (slip_centre_op.state drops units with |S| < 1e-3 pu).
usage: python iberia_eq\pscad\pump_state.py <run> [--at 78 78.5 79 79.5 80 80.5 81]
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", nargs="+", type=float, default=[78.0, 78.5, 79.0, 79.5, 80.0, 80.5, 81.0]); A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12.0
pu = sorted({k.split(":")[0] for k in c if k.startswith("PumpUnit")})
print(f"{A.run}: PumpUnits |S| = |POUT + j QOUT| [pu own base] and speed [Hz]; breakers " + " ".join(f"{b} {r[np.argmax(c[b] > 0.5)]:.2f}" if b in c and c[b].max() > 0.5 else f"{b} -" for b in ("BRKM1", "BRKM3")))
for p in pu:
    s = np.hypot(c[p + ":POUT"], c[p + ":QOUT"]); w = c[p + ":Wspd"] / (2 * np.pi) if p + ":Wspd" in c else None
    print(f"  {p:12s} " + " ".join(f"{x}: |S| {s[np.searchsorted(r, x)]:.4f} f {w[np.searchsorted(r, x)] if w is not None else np.nan:5.2f}" for x in A.at))
