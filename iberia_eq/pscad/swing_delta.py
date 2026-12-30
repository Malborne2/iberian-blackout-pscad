r"""Full-curve score of swing_free.py variants as a CHANGE to a PSCAD record: exchange = PSCAD + (variant - base), so the offline model's own offset cancels (RUNLOG sec 173, agent claude-paper).
usage: python swing_delta.py <run> <dir with <run>_<name>.npy> [--fig out.png --show a,b]
Exchange against the PMU curve of [FR] Fig 4-91, r 76.5-81.45, every 10 ms: rms of all, rms over the start of the return (r 78.7-80.7), zero crossings, time of the largest import."""
import argparse, csv, glob, os, numpy as np
from legacy_out import load
H = os.path.dirname(os.path.abspath(__file__)); ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("dir"); ap.add_argument("--fig"); ap.add_argument("--show", default=""); A = ap.parse_args()
M = np.array([(float(x["t_sim_s"]), float(x["P_pmu_MW"])) for x in csv.DictReader(open(os.path.join(H, "..", "..", "data", "targets_fig4-91.csv"), encoding="utf-8")) if x["P_pmu_MW"] not in ("", "nan")]).T
g = np.arange(76.5, 81.45, .01); t, c = load(os.path.join(os.environ["PSCAD_RUNS"], A.run), "v2"); r = np.asarray(t) - 12; n = max(1, int(round(.04 / np.median(np.diff(r))))); p = np.interp(g, r, np.convolve(np.asarray(c["PFR"]), np.ones(n) / n, "same"))
m = np.interp(g, *M); s = np.sign(np.corrcoef(p, m)[0, 1]); p = p * s; L = {os.path.basename(f)[len(A.run) + 1:-4]: np.load(f) for f in glob.glob(os.path.join(A.dir, A.run + "_*.npy"))}
q = {k: np.interp(g, o[:, 0], o[:, 1]) for k, o in L.items() if o[-1, 0] > 81.4}; b = q["base"]; sg = np.sign(np.corrcoef(p, b)[0, 1]); off = min((-1000, 0, 1000), key=lambda k: np.mean((p + k - m) ** 2)); R = lambda d, w=slice(None): float(np.sqrt(np.mean(d[w] ** 2))); w = (g > 78.7) & (g < 80.7)
def zc(y): i = np.flatnonzero(np.sign(y[1:]) != np.sign(y[:-1])); return [round(float(g[j]), 2) for j in i if g[j] > 79.8]
Y = {k: p + off + sg * (v - b) for k, v in q.items()}; print(f"HVDC offset {off} MW; offline base against PSCAD {R(sg * b - p):.0f} MW rms"); print(f"{'report':10s} import {m[g < 80.2].min():6.0f} @ {g[g < 80.2][m[g < 80.2].argmin()]:.2f} zero {zc(m)}")
for k in sorted(Y, key=lambda k: R(Y[k] - m)): y = Y[k]; print(f"{k:10s} all {R(y - m):5.0f}  r 78.7-80.7 {R(y - m, w):5.0f} | import {y[g < 80.2].min():6.0f} @ {g[g < 80.2][y[g < 80.2].argmin()]:.2f} zero {zc(y)}")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; f, a = plt.subplots(figsize=(10, 5)); a.plot(g, m, "k", lw=2.5, label="Report, PMU (Fig 4-91)")
    for k in ["base"] + [x for x in A.show.split(",") if x]: a.plot(g, Y[k], label="PSCAD now, " + A.run if k == "base" else "Forecast: " + k)
    a.legend(); a.grid(alpha=.3); a.set_xlabel("Report time after 12:32:00 [s]"); a.set_ylabel("Spain-France exchange [MW]"); f.tight_layout(); f.savefig(A.fig, dpi=130)
