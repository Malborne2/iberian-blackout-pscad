r"""Continental-Europe (CE) frequency of a run vs the report, and the Iberia - CE slip rate (RUNLOG S34 sec 2, agent claude-main).

usage: python iberia_eq\pscad\ce_freq.py <run> [<run> ..] [--at 76.5 78 79 79.6 80 80.4 80.8] [--fig figs/ce_freq.png]
CE units are identified from the build's Main.f / v2.map (slip_centre_op unit list: buses CEW / CEE). Report: Fig 1-10 f_CE and
f_iberia ([FR] p.16, digitised). Prints per time: CE f model / report, Iberian median f model / report, and the slip frequency
f_Iberia - f_CE (model / report). The slip rate sets how fast the border angle passes 90 / 180 / 270 deg, i.e. when the import
turns into the back-swing export ([FR] p.132).
"""
import argparse, csv, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, WORK
ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--at", nargs="+", type=float, default=[76.5, 78.0, 79.0, 79.6, 80.0, 80.4, 80.8])
ap.add_argument("--fig"); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "targets_fig1-10.csv"), encoding="utf-8")))
num = lambda s: float(s) if s not in ("", None) else np.nan
x = np.array([num(r_["t_sim_s"]) for r_ in rows]); fce = np.array([num(r_["f_CE_Hz"]) for r_ in rows]); fib = np.array([num(r_["f_iberia_Hz"]) for r_ in rows])
mc, mi = np.isfinite(fce) & np.isfinite(x), np.isfinite(fib) & np.isfinite(x)
rep = lambda arr, m, t_: float(np.interp(t_, x[m], arr[m], left=np.nan, right=np.nan))

def units(run):
    """(instance, bus) of every SyncUnit from the build's Main.f CALL order (as slip_centre_op.map_calls)."""
    work = os.path.join(os.environ.get("PSCAD_WORK", WORK), re.sub(r"(c|c1|c2)$", "", run))
    sys.argv = ["slip_centre_op.py", run, "--work", work, "--at", "79.6", "--lf2"]
    import importlib; S = importlib.import_module("slip_centre_op")
    return {i: b for i, d, p0, sb, b in S.units}
out = {}
for run in A.runs:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - 12.0
    ub = units(run)
    ce = [i for i, b in ub.items() if b in ("CEW", "CEE") and (i + ":Wspd") in c]
    ib = [i for i, b in ub.items() if b not in ("CEW", "CEE", "Morocco term") and not b.startswith("PS-") and (i + ":Wspd") in c]
    fce_m = np.mean([c[i + ":Wspd"] for i in ce], axis=0) / (2 * np.pi); fib_m = np.median([c[i + ":Wspd"] for i in ib], axis=0) / (2 * np.pi)
    out[run] = (r, fce_m, fib_m)
    print(f"\n{run}: CE units {[ub[i] for i in ce]}; Iberian median of {len(ib)} units")
    print("    r   | f_CE model / report | f_Iberia model / report | slip f_Ib - f_CE model / report [Hz]")
    for t_ in A.at:
        a, b = float(np.interp(t_, r, fce_m)), float(np.interp(t_, r, fib_m))
        print(f"  {t_:6.2f} |  {a:7.3f} / {rep(fce, mc, t_):7.3f} |   {b:7.3f} / {rep(fib, mi, t_):7.3f}    | {b - a:+6.3f} / {rep(fib, mi, t_) - rep(fce, mc, t_):+6.3f}")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 1, figsize=(9, 4.5)); lo, hi = min(A.at) - 1, max(A.at) + 0.5
    m = mc & (x >= lo) & (x <= hi); ax.plot(x[m], fce[m], "k", lw=1.8, label="report Fig 1-10 CE")
    m = mi & (x >= lo) & (x <= hi); ax.plot(x[m], fib[m], "k--", lw=1.4, label="report Fig 1-10 Iberia")
    for run, (r, a, b) in out.items():
        m = (r >= lo) & (r <= hi); ax.plot(r[m], a[m], lw=1.4, label=f"{run} CE units"); ax.plot(r[m], b[m], lw=1.0, ls="--", label=f"{run} Iberian median")
    ax.set_xlabel("report time r [s]"); ax.set_ylabel("f [Hz]"); ax.grid(alpha=0.3); ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(A.fig, dpi=110)
    print("figure", A.fig)
