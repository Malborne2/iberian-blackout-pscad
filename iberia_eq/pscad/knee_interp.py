"""Core knee between two PSCAD runs that differ only in the knee: Carmona is interpolated linearly at each instant, then scored against Fig 3-7b over r 80.5-83.7 (RUNLOG sec 107, agent claude-paper).
usage: knee_interp.py <run lower knee>:<knee> <run higher knee>:<knee> [<lower>:<k> <higher>:<k>]...   (an estimate; confirm in PSCAD)"""
import csv, os, sys, numpy as np
from legacy_out import load
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "targets_fig3-7b.csv")
q = np.array([(float(x["t_sim_s"]), float(x["Vmax_400kV"])) for x in csv.DictReader(open(H, encoding="utf-8")) if x["Vmax_400kV"]]).T; g = np.arange(80.5, 83.701, .02); m = np.interp(g, *q)
def car(run):
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t, float) - 12; w = r > 79; n = int(round(.06 / np.median(np.diff(r[w]))))
    return np.interp(g, r[w], np.convolve(np.sqrt(sum(np.asarray(c[f"V_CAR[{i}]"], float)[w] ** 2 for i in (1, 2, 3))), np.ones(n) / n, "same"))
for a, b in zip(sys.argv[1::2], sys.argv[2::2]):
    (A, ka), (B, kb) = (s.rsplit(":", 1) for s in (a, b)); ka, kb = float(ka), float(kb); va, vb = car(A), car(B); print(A, "-", B)
    for k in np.arange(ka, kb + 1e-6, .01):
        v = va + (vb - va) * (k - ka) / (kb - ka); e = v - m; print(f"  knee {k:.2f}: error {np.sqrt((e**2).mean()):5.1f} kV, bias {e.mean():+5.1f} | r 82 {np.interp(82, g, v):.0f} 82.5 {np.interp(82.5, g, v):.0f} 83 {np.interp(83, g, v):.0f} 83.5 {np.interp(83.5, g, v):.0f} 83.7 {np.interp(83.7, g, v):.0f}")
