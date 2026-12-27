"""Stronger tie to France (chain v71) against the best run and the measurement: exchange, frequency, Carmona voltage, trip and separation times.
usage: python iberia_eq/pscad/mitigation/part2/france_trial.py [--runs v68gw4S1Y6k3ec v71kgCc] [--out DIR]
Measured and report-model curves: report_variants.csv (Fig 4-93 / 4-92, vector paths), data/targets_fig3-7b.csv (highest 400 kV voltage).
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..")]
from legacy_out import load
from hvdc_model import hvdc_mw
from pmu import pmu
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", default=["v68gw4S1Y6k3ec", "v71kgCc"]); ap.add_argument("--out", default=HERE); a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); LAB = {"v68gw4S1Y6k3ec": "Best run", "v71kgCc": "Trial, stronger tie to France"}
R = [x for x in csv.reader(open(os.path.join(HERE, "report_variants.csv"), encoding="utf-8"))][1:]
ref = lambda k, q: np.array([(float(x[3]), float(x[4])) for x in R if x[0] == "event" and x[1] == k and x[2] == q]).T
def stat(r, y):
    f = np.flatnonzero((r > 78.5) & (y < -1500)); j = f[0] + np.flatnonzero(y[f[0]:] > 0)[0]; pk = (r > 76) & (r < r[j]); q = np.flatnonzero(pk)[np.argmin(y[pk])]
    z = np.flatnonzero((np.sign(y[:-1]) != np.sign(y[1:])) & (r[:-1] > 78.5) & (r[:-1] < 83)); return -y[q], r[q], [round(float(r[k]), 2) for k in z][:6]
fig, ax = plt.subplots(3, 1, figsize=(9, 8.5), sharex=True)
for k, lab, c in (("pmu", "Measured", "k"), ("base", "Report model", "#9aa0a6")):
    P, F = ref(k, "P_MW"), ref(k, "f_Hz"); ax[0].plot(*P, c=c, lw=2, label=lab); ax[1].plot(*F, c=c, lw=2)
    try: print(f"{lab:32s} max import {stat(*P)[0]:.0f} MW at r {stat(*P)[1]:.2f}, zero crossings {stat(*P)[2]}")
    except IndexError as e: print(lab, "stat:", e)
for x, z in (("targets_fig1-8.csv", "V_carmona_kV"),):
    D = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "..", "data", x), encoding="utf-8"))); ax[2].plot([float(d["t_sim_s"]) for d in D], [float(d[z]) for d in D], c="k", lw=2)
MP, MF = ref("pmu", "P_MW"), ref("pmu", "f_Hz")
for n, c in zip(a.runs, ("#0072B2", "#D55E00")):
    t, C = load(os.path.join(RUNS, n), "v2"); r = t - 12; k = max(1, int(.02 / np.median(np.diff(t)))); w = np.ones(k) / k; s = slice(k, -k, max(1, k // 2)); sm = lambda y: np.convolve(y, w, "same")[s]
    ex = sm(C["PFR"] + hvdc_mw(t, C)); p = pmu(t, *(C[f"V_MAD[{j}]"] for j in (1, 2, 3)), cycles=3); fr, f = np.asarray(p["t"]) - 12, np.asarray(p["f"])
    v = {z: sm(np.sqrt(sum(C[f"V_{z}[{j}]"] ** 2 for j in (1, 2, 3)))) for z in ("CAR", "CAT")}; q = r[s]; m = (q > 79.5) & (q < 82)
    ax[0].plot(q, ex, c=c, lw=1.5, label=LAB.get(n, n)); ax[1].plot(fr, f, c=c, lw=1.5); ax[2].plot(q, v["CAR"], c=c, lw=1.5); S = stat(q, ex)
    e = lambda g0, g1, x, y, M: np.sqrt(np.mean((np.interp(np.arange(g0, g1, .02), x, y) - np.interp(np.arange(g0, g1, .02), *M)) ** 2))
    print(f"{LAB.get(n, n):32s} max import {S[0]:.0f} MW at r {S[1]:.2f}, zero crossings {S[2]}; min r 79.5-82: Carmona {v['CAR'][m].min():.0f} kV, Catalonia {v['CAT'][m].min():.0f} kV")
    print(f"   RMS error against measured, r 76.2-80 / 80-81.4: exchange {e(76.2, 80, q, ex, MP):.0f} / {e(80, 81.4, q, ex, MP):.0f} MW, frequency {1000 * e(76.2, 80, fr, f, MF):.0f} / {1000 * e(80, 81.4, fr, f, MF):.0f} mHz")
for x, l, y in zip(ax, ("Exchange with France (MW)", "Frequency (Hz)", "Carmona voltage (kV)"), ((-6000, 6500), (47, 50.2), (380, 490))): x.set_ylabel(l); x.set_ylim(*y); x.grid(alpha=.3)
ax[0].legend(fontsize=9, loc="upper left"); ax[2].set(xlim=(76, 84), xlabel="Seconds after 12:32:00"); fig.tight_layout(); fig.savefig(os.path.join(a.out, "france_trial.png"), dpi=120)
