r"""Slip-phase figure of one run against the report (RUNLOG S34 sec 2, agent claude-main): why the frequency falls too slowly.

usage: python iberia_eq\pscad\slip_budget_fig.py <run> [--from 79.0 --to 82.5] [--out figs/slip_budget_<run>.png]
Panels (one report curve vs one model curve each, owner rule):
  1 frequency: mean machine f vs Fig 1-10 (report Iberia)
  2 Spain -> France net exchange (AC PFR + HVDC from hvdc_model): model vs Fig 4-91 PMU (export > 0)
  3 Catalonia 400 kV (CAT, PMU 1 cycle, pu) and, right axis, the model's load change by the built law (load_drop.py law, total
    and CAT, MW since r 79.0); the report has no load curve: its text gives the imbalance at r 80.56 (>= 6,150 MW, [FR] p.133)
"""
import argparse, csv, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
from hvdc_model import hvdc_mw
ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--from", dest="r0", type=float, default=79.0)
ap.add_argument("--to", dest="r1", type=float, default=82.5); ap.add_argument("--out"); A = ap.parse_args()
out = A.out or os.path.join(HERE, "figs", f"slip_budget_{A.run}.png")
def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    x = np.array([float(r["t_sim_s"]) for r in rows]); y = np.array([float(r[col]) if r[col] else np.nan for r in rows]); m = np.isfinite(y)
    return x[m], y[m]
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12.0
ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")})
fm = np.mean([c[i + ":Wspd"] for i in ins], axis=0) / (2 * np.pi)
n = 20; sm = lambda x: np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
pex = sm(c["PFR"]) + hvdc_mw(t, c) if "PFR" in c else None
q = pmu(t, c["V_CAT[1]"], c["V_CAT[2]"], c["V_CAT[3]"], cycles=1)
ld = subprocess.run([sys.executable, os.path.join(HERE, "load_drop.py"), A.run, "--at", *[f"{x:.2f}" for x in np.arange(A.r0, A.r1 + 1e-9, 0.05)]],
                    capture_output=True, text=True).stdout.splitlines()
hdr = next(l for l in ld if l.strip().startswith("r "))
cols = [s.strip() for s in hdr.split("|")[1].split()]; icat = cols.index("CAT") if "CAT" in cols else None
lx, lt, lc = [], [], []
for l in ld:
    p = l.split("|")
    if len(p) < 3 or not p[0].strip().replace(".", "").isdigit(): continue
    lx.append(float(p[0])); lt.append(float(p[2].split()[0])); lc.append(float(p[1].split()[icat]) if icat is not None else np.nan)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(3, 1, figsize=(9.5, 9.5), sharex=True)
m = (r >= A.r0) & (r <= A.r1)
x, y = ref("fig1-10", "f_iberia_Hz"); mm = (x >= A.r0) & (x <= A.r1)
ax[0].plot(x[mm], y[mm], "k", lw=1.8, label="report Fig 1-10 (Iberia)"); ax[0].plot(r[m], fm[m], "C3", lw=1.4, label=f"{A.run} mean machine f")
ax[0].set_ylabel("f [Hz]")
x, y = ref("fig4-91", "P_pmu_MW"); mm = (x >= A.r0) & (x <= A.r1)
ax[1].plot(x[mm], y[mm], "k", lw=1.8, label="report Fig 4-91 PMU (net, export > 0)")
if pex is not None: ax[1].plot(r[m], pex[m], "C3", lw=1.4, label=f"{A.run} AC (PFR) + HVDC")
ax[1].axhline(0, color="0.6", lw=0.8); ax[1].set_ylabel("Spain -> France [MW]")
mq = (q["t"] - 12 >= A.r0) & (q["t"] - 12 <= A.r1)
ax[2].plot(q["t"][mq] - 12, q["V"][mq] / 400, "C3", lw=1.4, label=f"{A.run} CAT 400 kV [pu]"); ax[2].set_ylabel("V CAT [pu]"); ax[2].set_ylim(0, 1.3)
a2 = ax[2].twinx(); a2.plot(lx, lt, "C0", lw=1.3, label="model load change, all zones [MW]"); a2.plot(lx, lc, "C0--", lw=1.1, label="model load change, CAT [MW]")
a2.set_ylabel("load change since r 79.0 [MW]", color="C0")
ax[2].axvline(80.56, color="k", ls=":", lw=1); ax[2].text(80.58, 0.08, "r 80.56: report imbalance >= 6,150 MW,\nexport 5,440 MW ([FR] p.133)", fontsize=7.5)
for a_ in ax: a_.grid(alpha=0.3)
ax[0].legend(fontsize=8, loc="lower left"); ax[1].legend(fontsize=8, loc="lower left")
h1, l1 = ax[2].get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels(); ax[2].legend(h1 + h2, l1 + l2, fontsize=7.5, loc="lower left")
ax[2].set_xlabel("report time r [s after 12:32:00]"); ax[0].set_title(f"Slip phase: {A.run} vs report")
fig.tight_layout(); fig.savefig(out, dpi=110); print("figure", out)
