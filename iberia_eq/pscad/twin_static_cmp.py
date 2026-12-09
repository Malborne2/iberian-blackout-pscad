r"""Twin vs PSCAD steady state: bus voltages (and the tie flow) at one time (RUNLOG S34 sec 19, agent claude-main).

usage: python iberia_eq/pscad/twin_static_cmp.py <twin .npz> <PSCAD run> --at 11.9 [--win 0.2]
PSCAD bus RMS = sqrt(mean of the three squared phase voltages over --win) * sqrt(3) [kV LL]; twin V [kV], mean over the same window.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("twin"); ap.add_argument("run"); ap.add_argument("--at", type=float, required=True)
ap.add_argument("--win", type=float, default=0.2); ap.add_argument("--twin-at", type=float, help="twin time if it differs (default --at)"); A = ap.parse_args()
d = np.load(A.twin, allow_pickle=True); tt = A.twin_at if A.twin_at is not None else A.at
mt = (d["t"] > tt - A.win) & (d["t"] <= tt)
fo = os.path.join(RUNS, A.run); t, c = load(fo, "v2"); n = len(t); mp = (t > A.at - A.win) & (t <= A.at)
rows = []
for k, b in enumerate(d["buses"]):
    key = "V_" + str(b).replace("-", "_").replace(" ", "_")
    if f"{key}[1]" not in c: continue
    ph = [np.asarray(c[f"{key}[{j}]"]) for j in (1, 2, 3)]; m_ = min(n, *map(len, ph))
    vp = np.sqrt(np.mean(sum(p[:m_][mp[:m_]] ** 2 for p in ph) / 3.0)) * np.sqrt(3)
    vt = np.mean(d["V"][mt, k])                 # twin records kV LL
    rows.append((str(b), vt, vp))
print(f"twin {os.path.basename(A.twin)} @ {tt} s vs PSCAD {A.run} @ {A.at} s (window {A.win} s)")
print(f"{'bus':14s} {'twin kV':>8s} {'PSCAD kV':>9s} {'diff':>6s}")
for b, vt, vp in rows: print(f"{b:14s} {vt:8.1f} {vp:9.1f} {vt - vp:+6.1f}")
dv = np.array([r[1] - r[2] for r in rows]); print(f"mean diff {dv.mean():+.2f} kV, rms {np.sqrt((dv ** 2).mean()):.2f} kV, max |diff| {np.abs(dv).max():.1f} kV ({rows[int(np.abs(dv).argmax())][0]})")
print(f"twin tie P {np.mean(d['Ptie'][mt]):.0f} MW, Q {np.mean(d['Qtie'][mt]):.0f} Mvar")
