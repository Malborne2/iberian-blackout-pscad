r"""One 150 Mvar reactor at Granada (P2r) against [FR] Fig 4-113 (p. 310): Carmona voltage with and without the reactor, event, panel model and ours.
usage: python iberia_eq/pscad/mitigation/part2/fig_reactor_granada.py --out DIR      (PSCAD_RUNS = folder with the records)
Panel: data/targets_fig4-99_113.csv (picture, about 1 s and 0.25 kV per pixel). Ours: V_CAR, 3-cycle phasor, joined from stages B2 and C."""
import argparse, csv, os, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..", "..", ".."); sys.path.insert(0, os.path.join(H, "..", ".."))
from legacy_out import load; from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args(); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def ours(*recs):
    R, V = [], []
    for n in recs:
        t, c = load(os.path.join(RUNS, n), "v2"); p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3); v = p[[k for k in p if k != "t"][0]]; r = p["t"] - 12; m = (r > (R[-1][-1] if R else -1)) & (r > r[0] + .1); R.append(r[m]); V.append(v[m])
    return np.concatenate(R), np.concatenate(V)
P = [x for x in csv.DictReader(open(os.path.join(ROOT, "data", "targets_fig4-99_113.csv"), encoding="utf-8")) if x["fig"] == "4-113"]
fr = lambda n: np.array([(float(x["t_sim_s"]), float(x["value"])) for x in P if x["curve"] == n]).T
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(*fr("measured"), color="0.2", lw=1.2, label="Measured (no reactor)"); q = fr("report model"); q = q[:, q[0] <= 75]   # the report does not use the last seconds of this quasi-static model (p. 304)
ax.plot(*q, color="#0f8f86", lw=2.2, label="Report model, 150 Mvar reactor (Fig. 4-113)")
ax.plot(*ours("v68gw4b", "v68limA0Kc" if os.path.isdir(os.path.join(RUNS, "v68limA0Kc")) else "v68limA0K_0c"), color="0.6", ls="--", lw=1.3, label="Our model, no reactor"); ax.plot(*ours("v68limP2rGb", "v68limP2r_1c"), color="#c1440e", ls="--", lw=1.8, label="Our model, 150 Mvar reactor")
ax.set(xlim=(0, 100), ylim=(395, 455), xlabel="Seconds after 12:32:00", ylabel="Carmona voltage (kV)"); ax.grid(alpha=.3); ax.legend(fontsize=8, loc="upper left"); fig.tight_layout()
for e in ("png", "pdf"): fig.savefig(os.path.join(a.out, f"fig_reactor_granada.{e}"), dpi=130)
