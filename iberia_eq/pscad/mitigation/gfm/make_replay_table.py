r"""Table for gate test A10: the best run's Badajoz substation voltage (V_BAD_TS) as magnitude ratio and phase change from r 70, for build_bench --replay.

usage: python iberia_eq/pscad/mitigation/gfm/make_replay_table.py [--out C:\PSCAD_work\claude-main\gfm\replay_bad.txt] [--t1 2.0]
Records: v68gw4b (B2, r 55-76) for r 70-76 and v68gw4S1Y6k3ec (stage C, r 76-84.5), 1 ms, positive-sequence phasor (pmu, 3 cycles, 5 ms output).
Columns: bench time [s] (r 70 at --t1), |V| / |V(r 70)|, phase - phase(r 70) [deg] (phase against a fixed 50 Hz reference, so it carries the frequency).
Regular 5 ms rows from t = 0; before --t1 the r 70 values (steady start)."""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from legacy_out import load; from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--out", default=r"C:\PSCAD_work\claude-main\gfm\replay_bad.txt"); ap.add_argument("--t1", type=float, default=2.0)
ap.add_argument("--runs", default=os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")); a = ap.parse_args()
T, V, PH = [], [], []
for run, r0, r1 in (("v68gw4b", 69.9, 76.0), ("v68gw4S1Y6k3ec", 76.0, 84.5)):
    t, c = load(os.path.join(a.runs, run), "v2"); p = pmu(t, *(c[f"V_BAD_TS[{k}]"] for k in (1, 2, 3)), cycles=3, rate=200); r = p["t"] - 12
    m = (r >= r0) & (r < r1); T.append(r[m]); V.append(p["V"][m]); PH.append(p["ang"][m])
T, V, PH = np.concatenate(T), np.concatenate(V), np.concatenate(PH)
i0 = np.searchsorted(T, 70.0); ph = np.degrees(np.unwrap(PH) - np.unwrap(PH)[i0]); vr = V / V[i0]
m = T >= 70.0; tb = T[m] - 70.0 + a.t1
st = 0.005; tg = np.arange(0.0, tb[-1] + st / 2, st)                       # regular step from 0 (an irregular first row made the reader run 2.0 s ahead)
rows = list(zip(tg, np.interp(tg, tb, vr[m], left=1.0), np.interp(tg, tb, ph[m], left=0.0)))
with open(a.out, "w") as f:
    for x in rows: f.write(f"{x[0]:.5f} {x[1]:.6f} {x[2]:.4f}\n")
print(f"{a.out}: {len(rows)} rows, |V(r 70)| {V[i0]:.2f} kV ({V[i0] / 400:.4f} pu), |V| ratio {vr[m].min():.3f}-{vr[m].max():.3f}, phase {ph[m].min():.1f} to {ph[m].max():.1f} deg, end t {tb[-1]:.3f} s")
