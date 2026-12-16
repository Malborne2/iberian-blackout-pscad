"""Pre-event 400 kV rise r 1 -> r 54 per zone for the Q-hold B1 restarts vs the base (S34 sec 114/117/129).

Report markers (RUNLOG sec 114, Fig 2-4 / 3-x PMU readings): Olmedilla (VAL) +15 and San Servan (BAD) +13 by r 57;
La Cereal (MAD) +23.7 by r 76 (r 54 value scaled by the base run's r 54 / r 75.5 share is NOT used: marker drawn as-is).
usage: python iberia_eq\\pscad\\fig_rise_qhold.py [--runs v38k3fb1,v38q8b1,v38q4b1,v38q100b1,v38q300b1] [--out ...]
"""
import argparse, os, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu

ap = argparse.ArgumentParser(); ap.add_argument("--runs", default="v38k3fb1,v38q8b1,v38q4b1,v38q100b1,v38q300b1")
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs", "rise_qhold.png")); A = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
Z = ["MAD", "VAL", "CAR", "BAD", "GRA", "CYL", "N", "NW", "ARA", "CAT"]
LAB = {"v38k3fb1": "base", "v38q8b1": "Kiq 0.0156", "v38q8gb1": "Kiq 0.0156 +G7", "v38q4b1": "Kiq x4",
       "v38q100b1": "Kiq 0.1", "v38q300b1": "Kiq 0.3"}
rise = {}
for run in A.runs.split(","):
    t, c = load(os.path.join(R, run), "v2"); v = {}
    for z in Z:
        try: ph = [np.asarray(c[f"V_{z}[{j}]"]) for j in (1, 2, 3)]
        except KeyError: continue
        n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3); rr = q["t"] - 12
        at = lambda x: float(np.mean(q["V"][(rr > x - 0.1) & (rr < x + 0.1)]))
        v[z] = at(54) - at(1)
    rise[run] = v
    print(run, " ".join(f"{z} {v.get(z, np.nan):+.1f}" for z in Z), f" MAD/CAR {v['MAD'] / v['CAR']:.2f}")
fig, ax = plt.subplots(figsize=(10, 4.2)); w = 0.8 / len(rise); x = np.arange(len(Z))
for j, (run, v) in enumerate(rise.items()):
    ax.bar(x + (j - (len(rise) - 1) / 2) * w, [v.get(z, np.nan) for z in Z], w, label=f"{LAB.get(run, run)} (MAD/CAR {v['MAD'] / v['CAR']:.2f})")
for z, val, txt in (("VAL", 15, "report Olmedilla +15 (r 57)"), ("BAD", 13, "report San Servan +13 (r 57)")):
    i = Z.index(z); ax.plot([i - 0.45, i + 0.45], [val, val], "k--", lw=1.5); ax.text(i, val + 0.6, txt, ha="center", fontsize=7)
ax.set_xticks(x, Z); ax.set_ylabel("rise r 1 -> 54 [kV]"); ax.grid(axis="y", alpha=0.3); ax.legend(fontsize=7, ncol=2)
ax.set_title("Pre-event 400 kV rise, Q-hold on central units (G4/G5/G7) vs base; report La Cereal +23.7 by r 76")
os.makedirs(os.path.dirname(A.out), exist_ok=True); fig.tight_layout(); fig.savefig(A.out, dpi=130); print("figure", A.out)
