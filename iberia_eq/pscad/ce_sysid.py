r"""CE frequency response identified from tie power -> f_CE, report vs a PSCAD run (RUNLOG S34b sec 46, agent claude-main).

usage: python iberia_eq/pscad/ce_sysid.py <run> [--win 76.5 80.2] [--hvdc 1000] [--out figs_s34/ce_sysid.png]
Model: M d(df)/dt = -dP - D df - G,  T dG/dt = K df - G     (df Hz, dP = extra export from CE to Spain since r0 [GW],
M = 2 H S / f0 [GW s/Hz], D = load + damping [GW/Hz], K = governor [GW/Hz], T = FCR lag [s]).
Fitted (least squares on df, simulated) to: report = [FR] Fig 4-91 AC tie (+ HVDC, constant) -> Fig 1-10 f_CE;
model = the run's PFR -> CEW rotor speed. Same window, same structure: the parameter ratio says how the CE equivalent is off.
"""
import argparse, csv, os, sys, re
import numpy as np
from scipy.optimize import least_squares
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); D_ = os.path.join(HERE, "..", "..", "data")
WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--win", type=float, nargs=2, default=[76.5, 80.2])
ap.add_argument("--out", default=None); A = ap.parse_args()
def ref(fn, col):
    return np.array([(float(r["t_sim_s"]), float(r[col])) for r in csv.DictReader(open(os.path.join(D_, fn), encoding="utf-8")) if r.get(col)]).T
dt = 0.01; tt = np.arange(A.win[0], A.win[1], dt)
def sim(p, dP):
    M, Dd, K, T = p; f = np.zeros_like(tt); g = 0.0; x = 0.0
    for i in range(1, len(tt)):
        x += dt * (-dP[i - 1] - Dd * x - g) / M; g += dt * (K * x - g) / T; f[i] = x
    return f
def fit(dP, df):
    r = least_squares(lambda p: sim(p, dP) - df, x0=[20.0, 5.0, 15.0, 5.0], bounds=([1, 0, 0, 0.5], [500, 100, 200, 60]))
    return r.x, float(np.sqrt(np.mean(r.fun ** 2)))
# report
fc, pt = ref("targets_fig1-10.csv", "f_CE_Hz"), ref("targets_fig4-91.csv", "P_pmu_MW")
exp_r = -np.interp(tt, *pt) / 1000.0; dPr = exp_r - exp_r[0]          # P_pmu < 0 = import to Spain = CE export
fr = np.interp(tt, *fc); dfr = fr - fr[0]
pr, er = fit(dPr, dfr)
# model
def umap(work):
    bf = os.path.join(WK, work, "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
    return {u: (float(v[5]), float(v[0])) for u, v in zip(order, cl)}
t, c = load(os.path.join(RUNS, A.run), "v2"); rr = t - 12; um = umap(A.run[:-1])
cew = [u for u in um if um[u][0] == -795.0][0]; w = np.asarray(c[cew + ":Wspd"]) / (2 * np.pi); n = min(len(rr), len(w))
fm = np.interp(tt, rr[:n], w[:n]); dfm = fm - fm[0]
exp_m = -np.interp(tt, rr[:n], np.asarray(c["PFR"])[:n]) / 1000.0; dPm = exp_m - exp_m[0]
pm, em = fit(dPm, dfm)
nm = ("M GWs/Hz", "D GW/Hz", "K GW/Hz", "T s")
print(f"window r {A.win[0]}-{A.win[1]}; extra CE export at the end: report {dPr[-1]:.2f} GW, model {dPm[-1]:.2f} GW")
print(f"f_CE change at the end: report {dfr[-1]*1000:.0f} mHz, model {dfm[-1]*1000:.0f} mHz")
print(f"{'':8s}" + "".join(f"{x:>10s}" for x in nm) + "   rms mHz   static D+K GW/Hz")
print(f"{'report':8s}" + "".join(f"{x:10.2f}" for x in pr) + f"   {er*1000:6.1f}   {pr[1]+pr[2]:6.1f}")
print(f"{'model':8s}" + "".join(f"{x:10.2f}" for x in pm) + f"   {em*1000:6.1f}   {pm[1]+pm[2]:6.1f}")
# cross-check: the report's tie input through the model's fitted CE, and vice versa
print(f"report dP through model CE: f_CE end {sim(pm, dPr)[-1]*1000:.0f} mHz (report {dfr[-1]*1000:.0f})")
if A.out:
    fig, ax = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    ax[0].plot(tt, dPr, "k", lw=2, label="report: extra CE export (Fig 4-91)"); ax[0].plot(tt, dPm, lw=1.3, label=f"{A.run}: PFR")
    ax[1].plot(tt, dfr * 1000, "k", lw=2, label="report f_CE (Fig 1-10)"); ax[1].plot(tt, sim(pr, dPr) * 1000, "k:", lw=1.2, label="fit to report")
    ax[1].plot(tt, dfm * 1000, lw=1.3, label=f"{A.run}: CEW speed"); ax[1].plot(tt, sim(pm, dPm) * 1000, ":", lw=1.2, label="fit to model")
    ax[1].plot(tt, sim(pm, dPr) * 1000, "--", lw=1.2, label="report tie through model CE")
    ax[0].set_ylabel("GW"); ax[1].set_ylabel("f_CE change, mHz"); ax[1].set_xlabel("r = s after 12:32:00")
    for a in ax: a.grid(alpha=.3); a.legend(fontsize=8)
    ax[0].set_title("CE response: same tie power in, how far does CE frequency fall?"); plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
