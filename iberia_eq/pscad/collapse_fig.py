"""Final collapse: Carmona voltage and Iberian frequency to the end of the runs (RUNLOG sec 95, agent claude-paper).
usage: collapse_fig.py <out.png> [--xlim 78 90] "<run>:<label>" ...      measured: Fig 3-7b (Carmona, to r 83.7) and Fig 1-10 (digitised points end at r 83.8 for Carmona and r 83.2 for the frequency)"""
import csv, os, sys, numpy as np
from legacy_out import load
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"); a = sys.argv[1:]; xl = (78, 90)
if "--xlim" in a: i = a.index("--xlim"); xl = float(a[i + 1]), float(a[i + 2]); del a[i:i + 3]
def rd(f, k):
    n = lambda x: float(x) if x not in ("", None) and x.lower() != "nan" else np.nan
    q = np.array([(n(r["t_sim_s"]), n(r[k])) for r in csv.DictReader(open(os.path.join(H, f), encoding="utf-8"))]); q = q[np.isfinite(q).all(1)]; return q[:, 0], q[:, 1]
f, (A, B) = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
A.plot(*rd("targets_fig3-7b.csv", "Vmax_400kV"), "k", lw=2.8, label="Measured (Final Report Fig 3-7b)"); A.plot(*rd("targets_fig1-10.csv", "V_carmona_kV"), color="#777777", ls="--", lw=2, label="Measured (Final Report Fig 1-10)")
B.plot(*rd("targets_fig1-10.csv", "f_iberia_Hz"), "k", lw=2.8, label="Measured, Iberia (Final Report Fig 1-10)")
for c, z in zip(["#0072B2", "#E69F00", "#009E73", "#CC79A7"], a[1:]):
    run, lab = z.split(":", 1); t, C = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t, float) - 12; w = r > xl[0] - 1; n = max(1, int(round(.02 / np.median(np.diff(r)))))
    s = lambda v: np.convolve(v, np.ones(n) / n, "same")[n:-n]; v = np.sqrt(sum(np.asarray(C[f"V_CAR[{i}]"], float)[w] ** 2 for i in (1, 2, 3)))
    W = np.array([np.asarray(C[k], float)[w] for k in C if k.startswith("SyncUnit(") and k.endswith(":Wspd")]); W = W * (50 if np.median(W) < 2 else 50 / (100 * np.pi) if np.median(W) > 200 else 1)
    m = np.median(W, 0); A.plot(r[w][n:-n], s(v), color=c, lw=1.6, label=f"{lab} (ends {r[-1]:.1f} s)"); B.plot(r[w][n:-n], s(m), color=c, lw=1.6, label=lab); print(run, "end r", round(r[-1], 2), "V", round(v[-30:].mean(), 1), "median f", round(m[-1], 2))
A.set_ylabel("Carmona 400 kV bus [kV]"); B.set_ylabel("Frequency [Hz]\n(model: median of the generators)"); B.set_xlabel("Time after 12:32:00 [s]"); A.set_xlim(*xl); A.set_ylim(0, 520); B.set_ylim(44, 50.5)
for x in (A, B): x.grid(alpha=.25); x.legend(frameon=False, fontsize=9, loc="lower left")
f.tight_layout(); f.savefig(a[0], dpi=130)
