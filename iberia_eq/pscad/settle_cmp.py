"""Stage B1 records against the report over r 0-55, and channel differences between two runs (RUNLOG sec 164, agent claude-paper).
usage: python settle_cmp.py <reference run> <new run> [--fig out.png]"""
import argparse, os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "rms")]
import carmona_ref as CR
from legacy_out import load
a = argparse.ArgumentParser(); a.add_argument("runs", nargs=2); a.add_argument("--fig"); a = a.parse_args(); e = np.arange(.5, 54.5, .05)
tc, vc = (np.asarray(x) for x in CR.fig18()); k = np.isfinite(vc); rep = np.interp(e, tc[k], vc[k]); D = {}; print("report coverage r", tc[k].min(), tc[k].max())
for run in a.runs:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t) - 12; n = max(1, int(.2 / np.median(np.diff(r)))); sm = lambda x: np.interp(e, r, np.convolve(np.asarray(x)[:len(r)], np.ones(n) / n, "same"))
    o = {"V " + z[2:-3]: sm(np.sqrt(sum(np.asarray(c[f"{z[:-3]}[{j}]"]) ** 2 for j in (1, 2, 3)))) for z in c if z.startswith("V_") and z.endswith("[1]") and f"{z[:-3]}[3]" in c}
    o.update({z: sm(c[z]) for z in c if z.endswith(":QOUT") or z.endswith(":POUT") or z.startswith(("P_", "Q_", "FR", "Exp"))}); D[run] = o
R, N = (D[x] for x in a.runs); B = [(.5, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 54.5)]; m = lambda y: " ".join(f"{y[(e >= p) & (e < q)].mean():+7.2f}" for p, q in B)
print("bands r " + " ".join(f"{p}-{q}" for p, q in B))
for x in a.runs: d = D[x]["V CAR"] - rep; print(f"{x:9s} Carmona - report  {m(d)}   rms {np.sqrt((d ** 2).mean()):.2f} worst {d[np.abs(d).argmax()]:+.2f} at {e[np.abs(d).argmax()]:.1f}")
print("new - reference:"); L = [(z, N[z] - R[z]) for z in R if z in N]
for z, d in L:
    if z.startswith("V "): print(f"  {z:14s} {m(d)}   start level {R[z][0]:.1f}")
print(" largest other changes, r 30-40:")
for z, d in sorted((x for x in L if not x[0].startswith("V ")), key=lambda x: -abs(x[1][(e > 30) & (e < 40)].mean()))[:14]: print(f"  {z[:40]:40s} {m(d)}")
if a.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f, x = plt.subplots(figsize=(10, 4.5)); x.plot(e, rep, "k", lw=2, label="Report, Fig 1-8"); [x.plot(e, D[q]["V CAR"], label="PSCAD " + q) for q in a.runs]; x.set_xlabel("Report time after 12:32:00 [s]"); x.set_ylabel("Carmona [kV]"); x.legend(); x.grid(alpha=.3); f.tight_layout(); f.savefig(a.fig, dpi=130)
