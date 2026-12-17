"""S34 sec 131: stage-C 400 kV voltage of the topology variants (v39k Granada node, v40/v41/v42 physical ties) vs best v38gk3ec.
Each stage-C record is preceded by its stage-B2 prefix (<v>gb) where the record has no data yet. Markers: report Granada trip
r 57.6 and France tie opening r 81.6 (best-run digest values; RUNLOG sec 131).
usage: python iberia_eq\\pscad\\fig_topo_variants.py [--runs v38gk3ec:v38gb,v39kk3ec:v39kgb,...] [--zones CAR,MAD,GRA]
"""
import argparse, os, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser()
ap.add_argument("--runs", default="v38gk3ec:v38gb,v39kk3ec:v39kgb,v40k3ec:v40gb,v41k3ec:v41gb,v42k3fc:v42gb")
ap.add_argument("--zones", default="CAR,MAD,GRA")
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs", "topo_variants.png")); A = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"); Z = A.zones.split(",")
def series(run, z):
    t, c = load(os.path.join(R, run), "v2"); ph = [np.asarray(c[f"V_{z}[{j}]"]) for j in (1, 2, 3)]
    n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3); return q["t"] - 12, q["V"]
fig, ax = plt.subplots(len(Z), 1, figsize=(10, 2.6 * len(Z)), sharex=True)
for spec in A.runs.split(","):
    run, pre = spec.split(":")
    for k, z in enumerate(Z):
        try:
            r, v = series(run, z)
            try: r0, v0 = series(pre, z); m = r0 < r[0]; r, v = np.r_[r0[m], r], np.r_[v0[m], v]
            except (KeyError, FileNotFoundError, OSError): pass
        except (KeyError, FileNotFoundError, OSError) as e: print(run, z, "skip", e); continue
        ax[k].plot(r, v, lw=1.6 if run.startswith("v38g") else 1.0, color="k" if run.startswith("v38g") else None, label=run)
        if k == 0: print(run, f"V_{z} r56 {np.interp(56, r, v):.0f}  min {v[r < 85].min():.0f} at r {r[r < 85][np.argmin(v[r < 85])]:.1f}")
for k, z in enumerate(Z):
    for x, s in ((57.6, "Granada (report)"), (81.6, "FR tie (best)")): ax[k].axvline(x, ls="--", c="gray", lw=0.8)
    ax[k].set_ylabel(f"V {z} [kV]"); ax[k].grid(alpha=0.3); ax[k].set_ylim(0, 480)
ax[0].legend(fontsize=7, ncol=5); ax[-1].set_xlim(54, 86); ax[-1].set_xlabel("r = t - 12 [s]")
ax[0].set_title("Stage C, topology variants vs best v38gk3ec (v42: trips-off run k3f, k3e failed to launch)")
os.makedirs(os.path.dirname(A.out), exist_ok=True); fig.tight_layout(); fig.savefig(A.out, dpi=120); print("figure", A.out)
