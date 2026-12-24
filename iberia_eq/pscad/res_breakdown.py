r"""RES power change per plant after an event (S36 sec 28): which plants make the model's loss, against [FR] Fig 3-7a.

usage: python iberia_eq\pscad\res_breakdown.py <run> <build> [--r0 57.0] [--at 57.3 57.6 58.0 59.5] [--min 5]
P = (VD ID + VQ IQ) x Sbase per RES_Plant (power_balance.py method, plant order from v2.map, Sbase from Main.f), 20 ms means.
Prints the MW lost (+ = less RES output) since r0 for every plant with |change| >= --min at any listed time, and the total.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("build"); ap.add_argument("--r0", type=float, default=57.0)
ap.add_argument("--at", type=float, nargs="+", default=[57.3, 57.6, 58.0, 58.5, 59.5, 60.5]); ap.add_argument("--min", type=float, default=5.0); A = ap.parse_args()
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); bf = os.path.join(W, A.build, "v2.gf81_x86")
mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
rord = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
    if x not in rord: rord.append(x)
rsb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
p = os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run); t, c = load(p if os.path.isdir(p) else A.run, "v2"); r = t - 12; dt = t[1] - t[0]
n = max(1, int(0.02 / dt)); sm = lambda x: np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
def at(x, q): return float(np.interp(q, r, x))
rows = []; tot = np.zeros(len(A.at))
for i, s in zip(rord, rsb):
    P = sm((c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * s); d = np.array([at(P, A.r0) - at(P, q) for q in A.at]); tot += d
    if np.abs(d).max() >= A.min: rows.append((s, at(P, A.r0), d))
print(f"{A.run}: RES MW lost since r {A.r0} (+ = less output); Sbase MVA, P at r0")
print("Sbase     P0 MW | " + " ".join(f"r {q:5.1f}" for q in A.at))
for s, p0, d in sorted(rows, key=lambda x: -abs(x[2]).max()): print(f"{s:8.2f} {p0:7.0f} | " + " ".join(f"{v:7.0f}" for v in d))
print(f"{'total':>16s} | " + " ".join(f"{v:7.0f}" for v in tot) + "   ([FR] Fig 3-7a: 287 MW from r 57.2)")
