r"""Does the twin's lever effect match PSCAD's? (S36 sec 29) Twin delta (variant - base dump) vs PSCAD delta (variant record - base record).

usage: python iberia_eq\pscad\twin_delta_check.py <PSCAD base> <PSCAD variant> <twin base.npz> <twin variant.npz> [...] [--win 57.3-65]
Channels: Carmona (PSCAD V_CAR vs twin SE bus), Iberian f (SyncUnit median vs mod_fIb). Prints per twin variant: gain (least-squares slope of
twin delta on PSCAD delta), correlation, rms of (twin delta - PSCAD delta), PSCAD delta rms. 0.2 s means.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("pb"); ap.add_argument("pv"); ap.add_argument("tb"); ap.add_argument("tv", nargs="+"); ap.add_argument("--win", default="57.3-65"); A = ap.parse_args()
WA, WB = map(float, A.win.split("-")); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def rec(run):
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12; dt = t[1] - t[0]; n = max(1, int(0.2 / dt)); sm = lambda x: np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
    car = sm(np.sqrt(sum(c[f"V_CAR[{i}]"] ** 2 for i in (1, 2, 3))))
    ws = [k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd") and abs(np.median(c[k.replace("Wspd", "POUT")])) >= 0.05]
    return r, car, np.median(np.array([sm(c[k]) for k in ws]), axis=0) / (2 * np.pi)
rb, cb, fb = rec(A.pb); rv, cv, fv = rec(A.pv); T = np.arange(WA, WB, 0.02)
P = {"CAR kV": np.interp(T, rv, cv) - np.interp(T, rb, cb), "f mHz": 1000 * (np.interp(T, rv, fv) - np.interp(T, rb, fb))}
B = np.load(A.tb)
for v in A.tv:
    d = np.load(v); M = {"CAR kV": np.interp(T, d["t"], d["mod_SE"]) - np.interp(T, B["t"], B["mod_SE"]), "f mHz": 1000 * (np.interp(T, d["t"], d["mod_fIb"]) - np.interp(T, B["t"], B["mod_fIb"]))}
    out = []
    for k in P:
        p, m = P[k], M[k]; g = float(np.dot(p, m) / max(np.dot(p, p), 1e-12)); cc = float(np.corrcoef(p, m)[0, 1]); e = float(np.sqrt(np.mean((m - p) ** 2)))
        out.append(f"{k}: gain {g:+.2f} corr {cc:+.2f} err rms {e:.2f} (PSCAD delta rms {np.sqrt(np.mean(p ** 2)):.2f})")
    print(f"{os.path.basename(v)[:-4]:18s} " + " | ".join(out))
