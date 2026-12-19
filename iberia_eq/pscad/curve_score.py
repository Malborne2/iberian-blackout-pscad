r"""Whole-curve fit of PSCAD stage-C records to the report (RUNLOG S34 sec 195): RMS / mean error of Carmona 400 kV against Fig 3-7b and
of the Iberian frequency against Fig 1-10, per window. Crossing times alone mislead where the curve is flat (48 Hz).
usage: python iberia_eq\pscad\curve_score.py <run> [<run> ..]     (env PSCAD_RUNS)"""
import csv, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load; from pmu import pmu
def rd(n, col):
    rows = [r for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", f"targets_fig{n}.csv"), encoding="utf-8")) if r.get(col)]
    return np.array([float(r["t_sim_s"]) for r in rows]), np.array([float(r[col]) for r in rows])
t7, v7 = rd("3-7b", "Vmax_400kV"); tf, f1 = rd("1-10", "f_iberia_Hz")
VW = [("rise 76-79.5", 76.2, 79.5), ("dip 79.5-80.8", 79.5, 80.8), ("plateau 80.8-83.0", 80.8, 83.0), ("end 83.0-83.7", 83.0, 83.7)]; FW = [("76-80.4", 76.2, 80.4), ("80.4-81.7", 80.4, 81.7), ("81.7-83.1", 81.7, 83.1)]
print(f"{'run':12s} | V Carmona rms (mean err) kV: " + "  ".join(n for n, *_ in VW) + "  | f rms (mean err) Hz: " + "  ".join(n for n, *_ in FW))
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3)
    ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(")}); F = np.array([c[i + ":Wspd"] for i in ins]) / (2 * np.pi); F = F[np.abs(F[:, -1] - np.median(F[:, -1])) < 1.0].mean(axis=0)
    def e(tt, y, tr, yr, a, b): g = np.arange(a, b, 0.01); d = np.interp(g, tt - 12, y) - np.interp(g, tr, yr); return np.sqrt(np.mean(d ** 2)), d.mean()
    print(f"{run:12s} | " + "  ".join("%5.1f (%+5.1f)" % e(p["t"], p["V"], t7, v7, a, b) for _, a, b in VW) + "  | " + "  ".join("%.3f (%+.3f)" % e(t, F, tf, f1, a, b) for _, a, b in FW))
