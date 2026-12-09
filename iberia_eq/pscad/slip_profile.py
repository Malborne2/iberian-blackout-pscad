r"""Slip-phase profile of a stage-C run against the report (RUNLOG S34 sec 2, agent claude-main).

usage: python iberia_eq\pscad\slip_profile.py <run> [<run> ..] [--from 79.0 --to 83.0 --dt 0.25] [--fig figs/slip_profile_<run>.png]
Per time step (report time r = t - 12):
  - every 400 kV bus: positive-sequence PMU voltage (pmu.py, 3 cycles) in pu of 400 kV;
  - Carmona (V_CAR) kV vs Fig 1-10 (report Carmona) and the median Spanish bus voltage vs Fig 4-90 (report PMU, pu);
  - mean machine frequency (all SyncUnits, as cascade_events) and its inertia-free slope vs Fig 1-10 / Fig 4-89 (PMU).
Question it answers: is the model's deep voltage dip in the slip (load drop, S33 sec 19) real, i.e. does the report show it?
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--from", dest="r0", type=float, default=79.0)
ap.add_argument("--to", dest="r1", type=float, default=83.0); ap.add_argument("--dt", type=float, default=0.25); ap.add_argument("--fig")
A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")

def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    x = np.array([float(r["t_sim_s"]) for r in rows]); y = np.array([float(r[col]) if r[col] else np.nan for r in rows]); m = np.isfinite(y)
    return x[m], y[m]
R110v, R110f = ref("fig1-10", "V_carmona_kV"), ref("fig1-10", "f_iberia_Hz")
R490 = ref("fig4-90", "V_pmu_pu"); R489 = ref("fig4-89", "f_pmu_Hz")
at = lambda rr, x: float(np.interp(x, rr[0], rr[1], left=np.nan, right=np.nan))
SPAIN = ("ARA", "BAD", "CAC", "CAR", "CAT", "CAT_S", "CYL", "GRA", "MAD", "N", "NW", "SCE", "SE", "VAL", "WAN")
PT = ("PT_N", "PT_S")
out = {}
for run in A.runs:
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12.0
    buses = sorted({k[2:-3] for k in c if k.startswith("V_") and k.endswith("[1]")})
    V = {}
    for b in buses:
        q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); V[b] = (q["t"] - 12.0, q["V"] / 400.0)
    ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")})
    fm = np.mean([c[i + ":Wspd"] for i in ins], axis=0) / (2 * np.pi)
    ts = np.arange(A.r0, A.r1 + 1e-9, A.dt)
    vb = lambda b, x: float(np.interp(x, V[b][0], V[b][1])) if b in V else np.nan
    print(f"\n{run}: bus PMU voltage [pu of 400 kV] (3-cycle), Spain median vs Fig 4-90; CAR kV vs Fig 1-10; mean machine f vs Fig 1-10")
    sp = [b for b in SPAIN if b in V]
    print("   r   | " + " ".join(f"{b:>5s}" for b in sp + [b for b in PT if b in V]) + " | ES med  4-90 | CAR kV  1-10 | f mod  1-10  4-89")
    rows = []
    for x in ts:
        vv = [vb(b, x) for b in sp]; med = float(np.median(vv)); f_ = float(np.interp(x, r, fm))
        rows.append((x, med, vb("CAR", x) * 400, f_, min(vv), float(np.mean(np.array(vv) < 0.7))))
        print(f" {x:6.2f} | " + " ".join(f"{v:5.2f}" for v in vv + [vb(b, x) for b in PT if b in V])
              + f" | {med:5.2f} {at(R490, x):5.2f} | {vb('CAR', x) * 400:5.0f} {at(R110v, x):5.0f} | {f_:6.3f} {at(R110f, x):6.3f} {at(R489, x):6.3f}")
    rr = np.array(rows); m = (rr[:, 0] >= 80.0) & (rr[:, 0] <= 82.0)
    print(f"r 80-82: Spanish median V {rr[m, 1].mean():.3f} pu (Fig 4-90 mean {np.nanmean([at(R490, x) for x in rr[m, 0]]):.3f}); "
          f"CAR {rr[m, 2].mean():.0f} kV (Fig 1-10 {np.nanmean([at(R110v, x) for x in rr[m, 0]]):.0f}); "
          f"share of Spanish buses < 0.7 pu {rr[m, 5].mean():.2f}")
    out[run] = (r, fm, V)
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
    for run, (r, fm, V) in out.items():
        m = (r >= A.r0) & (r <= A.r1); ax[0].plot(r[m], fm[m], lw=1.2, label=f"{run} mean machine f")
        for b, col in (("CAR", "C1"), ("MAD", "C2"), ("CAT", "C3"), ("SCE", "C4")):
            if b in V:
                mm = (V[b][0] >= A.r0) & (V[b][0] <= A.r1); ax[1 if b == "CAR" else 2].plot(V[b][0][mm], V[b][1][mm] * (400 if b == "CAR" else 1), col, lw=1, label=f"{run} {b}")
    for (x, y), lab, k in ((R110f, "report Fig 1-10 f", 0), (R489, "report Fig 4-89 PMU f", 0), (R110v, "report Fig 1-10 Carmona", 1), (R490, "report Fig 4-90 PMU V", 2)):
        mm = (x >= A.r0) & (x <= A.r1); ax[k].plot(x[mm], y[mm], "k" if "1-10" in lab else "k--", lw=1.6, label=lab)
    ax[0].set_ylabel("f [Hz]"); ax[1].set_ylabel("Carmona [kV]"); ax[2].set_ylabel("bus V [pu]"); ax[2].set_xlabel("report time r [s]")
    for a_ in ax: a_.grid(alpha=0.3); a_.legend(fontsize=7, loc="lower left")
    fig.tight_layout(); fig.savefig(A.fig, dpi=110); print("figure", A.fig)
