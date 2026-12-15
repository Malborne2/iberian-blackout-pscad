r"""RES trip sequence r 76-80: report vs PSCAD records (RUNLOG S34c sec 96, agent claude-main; work by a subagent).

usage: python iberia_eq/pscad/cascade_seq.py <run> [<run> ...] [--dumps dumps/<pre>_<var>.npz ...] [--fig figs_s34/<name>.png]
Report: [FR] Table 3-1 generation rows (logs_s33/fr_table3-1_rows.txt, parsed as fig37_tally.py), accumulated from r 76.0,
split into the Table 3-3 named plants (time match 0.01 s) and the rest (unnamed / DSO); Fig 3-7a digitised curve (minus its
r 76.0 value) and its 400 kV maximum; Fig 4-90 La Cereal PMU (Madrid).
Model: per RES_Plant P = (VD ID + VQ IQ) Sbase (20 ms mean), lost since r 76.0 = P(76.0) - P(t), grouped as named relay plants
(R*), zone aggregates (A*) and the rest; Madrid 400 kV (3-cycle PMU) and the max of the Spanish 400 kV buses.
--dumps: fullnet_swing dumps (mod_MAD, mod_resP) of offline sequence variants, drawn on the voltage panel / resP loss.
"""
import argparse, csv, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); D = os.path.join(HERE, "..", "..", "data")
from legacy_out import load, WORK
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--dumps", nargs="*", default=[]); ap.add_argument("--fig")
A = ap.parse_args()
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.82, "R4_Badajoz5b1": 77.52, "R6_Sevilla": 77.78, "R5_Segovia": 77.94,
        "R7_BadajozTS3": 78.36, "R8_Caceres": 78.41, "R9_Cadiz": 78.68, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
# ---- report
ev = []
for l in open(os.path.join(HERE, "logs_s33", "fr_table3-1_rows.txt"), encoding="utf-8"):
    f = l.rstrip("\n").split("|"); m = re.match(r"12:3(\d):(\d+(?:\.\d+)?)", f[0])
    if not m: continue
    r = (int(m.group(1)) - 2) * 60 + float(m.group(2)); txt = "|".join(f[1:])
    mw = [x for x in f[1:] if re.fullmatch(r"\s*[−-]?[\d,]+(\.\d+)?\s*", x)]
    if not mw or "Pump" in txt or "Load shedding" in txt or "Demand" in txt or "Net load" in txt: continue
    ev.append((r, float(mw[0].replace("−", "-").replace(",", "").strip())))
ev = sorted(e for e in ev if e[0] >= 76.0)
T33 = [76.443, 76.82, 77.368, 77.52, 77.547, 77.78, 77.94, 77.975, 78.02, 78.102, 78.22, 78.36, 78.41, 78.54, 78.63, 78.68, 78.846, 78.951]
named = [e for e in ev if any(abs(e[0] - x) < 0.011 for x in T33)]; rest = [e for e in ev if e not in named]
tg = np.arange(76.0, 82.5, 0.01)
cum = lambda L: np.array([sum(v for r, v in L if r <= x) for x in tg])
F = list(csv.DictReader(open(os.path.join(D, "targets_fig3-7a.csv"), encoding="utf-8")))
ft = np.array([float(x["t_sim_s"]) for x in F]); fc = np.array([float(x["cum_imbalance_MW"]) for x in F]); fv = np.array([float(x["Vmax_400kV"]) for x in F])
fc0 = np.interp(76.0, ft, fc)
P90 = list(csv.DictReader(open(os.path.join(D, "targets_fig4-90.csv"), encoding="utf-8")))
pt = np.array([float(x["t_sim_s"]) for x in P90]); pv = np.array([float(x["V_pmu_pu"]) for x in P90]) * 400
print("report: Table 3-1 generation since r 76.0 (named Table 3-3 / rest) and Fig 3-7a (minus r 76.0):")
for x in (77.0, 77.5, 78.0, 78.5, 79.0, 79.5, 79.62, 80.0):
    j = int(np.searchsorted(tg, x)); print(f"  r {x:5.2f}: named {cum(named)[j]:6.0f}  rest {cum(rest)[j]:6.0f}  Fig 3-7a {np.interp(x, ft, fc) - fc0:6.0f} MW  Vmax {np.interp(x, ft, fv):5.1f} kV")
# ---- model records
def resmap(run, work):
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    return [(i, v[2][2:], float(v[3])) for i, v in zip(order, cl)]
sm = lambda x, n=20: np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
REC = {}
for run in A.runs:
    work = os.path.join(os.environ.get("PSCAD_WORK", WORK), re.sub(r"(c|c1|c2)$", "", run))
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), run), "v2"); r = t - 12
    k0 = int(np.searchsorted(r, 76.0)); G = {g_: np.zeros(len(tg)) for g_ in ("named", "agg", "other")}; first = {}
    for i, nm, sb in resmap(run, work):
        p = sm((np.asarray(c[i + ":VD"]) * np.asarray(c[i + ":ID"]) + np.asarray(c[i + ":VQ"]) * np.asarray(c[i + ":IQ"])) * sb)
        lost = np.maximum(p[k0] - p, 0.0); g = "named" if nm.startswith("R") else "agg" if nm.startswith("A") else "other"
        G[g] = G[g] + np.interp(tg, r, lost)
        j = np.flatnonzero(lost[k0:] > 0.5 * max(p[k0], 1.0)); first[nm] = (r[k0 + j[0]] if len(j) else np.nan, p[k0])
    q = pmu(t, c["V_MAD[1]"], c["V_MAD[2]"], c["V_MAD[3]"], cycles=3); ok = np.isfinite(q["V"])
    vm = np.interp(tg, q["t"][ok] - 12, q["V"][ok])
    vx = np.max([np.interp(tg, (qq := pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3))["t"][np.isfinite(qq["V"])] - 12, qq["V"][np.isfinite(qq["V"])])
                 for b in ("BAD", "CAC", "SCE", "GRA", "MAD", "CYL", "SE", "WAN", "VAL", "ARA")], axis=0)
    REC[run] = (G, vm, vx)
    print(f"\n{run}: RES lost since r 76.0 [MW] (named / aggregates / other / total), Madrid kV, 400 kV max")
    for x in (77.0, 77.5, 78.0, 78.5, 79.0, 79.5, 79.62, 80.0, 80.3, 80.6):
        j = int(np.searchsorted(tg, x)); tot = sum(G[g][j] for g in G)
        print(f"  r {x:5.2f}: {np.atleast_1d(G['named'])[j]:6.0f} {np.atleast_1d(G['agg'])[j]:6.0f} {np.atleast_1d(G['other'])[j]:6.0f} {tot:6.0f} | MAD {vm[j]:5.1f} (PMU {np.interp(x, pt, pv):5.1f}) | Vmax {vx[j]:5.1f}")
    print("  first loss of half a plant's r 76 output: " + "; ".join(f"{k} {v[0]:.2f} ({v[1]:.0f} MW)" for k, v in sorted(first.items(), key=lambda kv: kv[1][0]) if np.isfinite(v[0]) and v[0] < 81))
DM = {}
for f in A.dumps:
    d = np.load(f); DM[os.path.basename(f)[:-4]] = d
    m = (d["t"] > 79.5) & (d["t"] < 81.6); print(f"dump {os.path.basename(f)}: Madrid min {d['mod_MAD'][m].min():.1f} kV at r {d['t'][m][np.argmin(d['mod_MAD'][m])]:.2f}")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(10, 11), sharex=True)
    ax[0].plot(ft, fc - fc0, "k", lw=2, label="report Fig 3-7a (since r 76)"); ax[0].plot(tg, cum(named), "k--", lw=1.2, label="report Table 3-3 named")
    ax[0].plot(tg, cum(rest), "k:", lw=1.2, label="report Table 3-1 other gen")
    for run, (G, vm, vx) in REC.items():
        l, = ax[0].plot(tg, G["named"] + G["agg"] + G["other"], lw=1.6, label=f"{run} total RES lost")
        ax[0].plot(tg, G["named"], "--", color=l.get_color(), lw=1, label=f"{run} named"); ax[0].plot(tg, G["agg"], ":", color=l.get_color(), lw=1.2, label=f"{run} aggregates")
        ax[1].plot(tg, vm, color=l.get_color(), lw=1.3, label=run); ax[2].plot(tg, vx, color=l.get_color(), lw=1.3, label=run)
    for nm, d in DM.items():
        l, = ax[1].plot(d["t"], d["mod_MAD"], lw=1, alpha=0.8, label=f"offline {nm.split('_')[-1]}")
        ax[0].plot(d["t"], d["mod_resP"][0] - d["mod_resP"], lw=0.9, alpha=0.8, color=l.get_color(), label=f"offline {nm.split('_')[-1]} RES lost")
    ax[1].plot(pt, pv, "k", lw=2, label="La Cereal PMU (Fig 4-90)"); ax[2].plot(ft, fv, "k", lw=2, label="report Fig 3-7a 400 kV max")
    ax[0].set_ylabel("generation lost since r 76 [MW]"); ax[1].set_ylabel("Madrid 400 kV [kV]"); ax[2].set_ylabel("400 kV max [kV]")
    ax[0].set_xlim(76, 81.5); ax[0].set_ylim(0, 6000); ax[1].set_ylim(330, 470); ax[2].set_ylim(420, 500)
    for x in ax: x.grid(alpha=0.3); x.legend(fontsize=7, loc="upper left")
    ax[2].set_xlabel("report time [s after 12:32:00]"); fig.tight_layout(); fig.savefig(A.fig, dpi=110); print(A.fig)
