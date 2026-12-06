r"""Boundary check of a staged PSCAD replay against the report (S31 sec 80): may a stage's end snapshot serve as the anchor
start of the next stage?

usage: python iberia_eq\pscad\stage_check.py <stage tag> [--prefix <earlier tags>] [--twin <twin tag>] [--tol 2.0]
At the stage's end (r 55 for <name>b1, r 76 for <name>b) prints model against report, and the twin if given:
  Carmona benchmark (rms/carmona_ref.py, sec 86: Fig 1-8 + 3.9 kV zone offset) vs WAN, mean over the last 2 s;
  r 76 only: Badajoz SCADA 434.0 kV (r 70, bay) vs BAD_TS, Caceres TS3 PMU 431.72 kV (r 76.42 -> r 76 value) vs CAC;
  Iberian mean frequency (report 49.95-50.0 Hz before r 76), named trips so far (report: Granada only, at r 57.22).
PASS when every voltage is within --tol kV and the trips match.
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--prefix", default=""); ap.add_argument("--twin"); ap.add_argument("--tol", type=float, default=2.0)
a = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag), "v2")
for p in [x for x in a.prefix.split(",") if x]:
    tp, cp = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), p), "v2"); m = tp < t[0]; c = {k: np.r_[cp[k][m], c[k]] for k in c if k in cp}; t = np.r_[tp[m], t]
r = t - 12; rend = float(r[-1]); rb = 55.0 if rend < 60 else 76.0
D = os.path.join(HERE, "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
A, B = rd("3-5"), rd("1-10"); ov = (B["t_sim_s"] >= 50) & (B["t_sim_s"] <= A["t_sim_s"].max()) & np.isfinite(B["V_carmona_kV"])
csh = float(np.mean(B["V_carmona_kV"][ov] - np.interp(B["t_sim_s"][ov], A["t_sim_s"], A["V_carmona_kV"])))
mb = np.isfinite(B["V_carmona_kV"])
carm = lambda x: float(np.interp(x, B["t_sim_s"][mb], B["V_carmona_kV"][mb])) if x >= 50 else float(np.interp(x, A["t_sim_s"], A["V_carmona_kV"]) + csh)
sys.path.insert(0, os.path.join(HERE, "..", "rms")); from carmona_ref import ref as _cref; _tc, _vc = _cref()      # sec 86 benchmark
carm = lambda x: float(np.interp(x, _tc, _vc))
def V(bus, x):
    q = pmu(t, c[f"V_{bus}[1]"], c[f"V_{bus}[2]"], c[f"V_{bus}[3]"], cycles=3); w = (q["t"] - 12 >= x - 2) & (q["t"] - 12 <= x); return float(q["V"][w].mean())
rows = [("Carmona vs WAN", carm(rb - 1), V("WAN", rb), "WAN")]
if rb == 76: rows += [("Badajoz SCADA (r 70) vs BAD_TS", 434.0, V("BAD_TS", 70.0), "BAD-TS"), ("Caceres PMU (r 76.42) vs CAC", 431.72, V("CAC", 76.0), "CAC")]
TW = None
if a.twin:
    d = np.load(os.path.join(HERE, "..", "rms", "sweep", f"cal_{a.twin}.npz"), allow_pickle=True); TW = (d["t"] - 12, list(d["buses"]), d["V"] * (400 if d["V"].max() < 5 else 1))
ok = True
print(f"{a.tag}: end r {rend:.2f} s, boundary r {rb:g}")
for nm, rep, mod, tb in rows:
    e = mod - rep; ok &= abs(e) <= a.tol
    tw = ""
    if TW: x = 70.0 if "r 70" in nm else rb; tw = f"   twin {float(np.interp(x, TW[0], TW[2][:, TW[1].index(tb)])):6.1f}"
    print(f"  {nm:34s} report {rep:6.1f}  model {mod:6.1f}  err {e:+5.1f}{tw}")
ins = sorted({k.split(':')[0] for k in c if k.startswith("SyncUnit(")}); F = np.array([c[i + ":Wspd"] for i in ins]) / (2 * np.pi)
ib = np.abs(F[:, -1] - np.median(F[:, -1])) < 1.0; f = F[ib].mean(0); print(f"  Iberian f at the end {f[-1]:.3f} Hz (report ~49.95-50.0)")
tr = sorted((float(r[np.where(c[k] > 0.5)[0][0]]), k[2:]) for k in c if k.startswith("T_") and (c[k] > 0.5).any())
print("  trips so far: " + (", ".join(f"{n} {x:.2f}" for x, n in tr) or "none") + "   (report: R1_Granada 57.22 only before r 76.44)")
ok &= all(n == "R1_Granada" for _, n in tr) and (rb == 55 or any(n == "R1_Granada" for _, n in tr))
print("ANCHOR " + ("PASS" if ok else "FAIL") + f" (tol {a.tol:g} kV)")
