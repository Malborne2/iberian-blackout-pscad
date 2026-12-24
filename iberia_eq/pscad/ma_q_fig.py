r"""Carmona voltage, Moroccan unit Q and Moroccan speed for B2 probes (S36 sec 28): the Moroccan PSS as the driver of the r 56-65 dip.

usage: python iberia_eq\pscad\ma_q_fig.py <rec:build> [...] --fig out.png [--xlim 55 70]
Moroccan unit found by P0 4033.4 in the build's Main.f (q_balance.py method); Q = QOUT x Sbase (Mvar, generated > 0); 0.2 s means.
Carmona (V_CAR) against [FR] Fig 1-8 as printed (carmona_ref.fig18, as ce_probe_score).
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from legacy_out import load
import carmona_ref as CRF
ap = argparse.ArgumentParser(); ap.add_argument("rbs", nargs="+"); ap.add_argument("--fig", required=True); ap.add_argument("--xlim", type=float, nargs=2, default=[55.0, 70.0])
ap.add_argument("--labels", default=""); A = ap.parse_args(); LB = A.labels.split(",") if A.labels else []
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
fig, ax = plt.subplots(3, 1, figsize=(11, 10), sharex=True); TC, VC = CRF.fig18(); ax[0].plot(TC, VC, color="#b03a2e", lw=2.5, label="Report Fig 1-8 (Carmona, as printed)")
for j, rb in enumerate(A.rbs):
    rec, bld = rb.split(":"); bf = os.path.join(W, bld, "v2.gf81_x86")
    m = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    o = list(dict.fromkeys(re.findall(r'Path="Main.0..(SyncUnit.\d+.):', m))); a = [[z.strip() for z in v.split(",")] for v in re.findall(r"CALL SyncUnitDyn.(.*?).\s*\n", f, flags=re.S)]
    u = next(i for i, x in zip(o, a) if any(re.fullmatch(r"-?[\d.]+(E[+-]?\d+)?", z) and abs(float(z) - 4033.4) < 1e-3 for z in x))
    x_ = open(os.path.join(W, bld, "v2.pscx"), encoding="utf-8", errors="ignore").read()
    sb = next(float(dict(re.findall(r'name="(\w+)" value="([^"]*)"', s))["Sbase"]) for s in re.findall(r'<User [^>]*?defn="v2:SyncUnit".*?</User>', x_, re.S) if abs(float(dict(re.findall(r'name="(\w+)" value="([^"]*)"', s))["P0"]) - 4033.4) < 1e-3)
    t, c = load(os.path.join(RUNS, rec), "v2"); r = t - 12; dt = t[1] - t[0]; n = max(1, int(0.2 / dt))
    sm = lambda x: np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
    car = sm(np.sqrt(sum(c[f"V_CAR[{i}]"] ** 2 for i in (1, 2, 3)))); q = sm(c[u + ":QOUT"]) * sb; w = (sm(c[u + ":Wspd"]) / (2 * np.pi) - 50) * 1000
    v = (r >= A.xlim[0]) & (r <= A.xlim[1]); lb = LB[j] if j < len(LB) else rec
    ax[0].plot(r[v], car[v], lw=1.2, label=lb); ax[1].plot(r[v], q[v], lw=1.2, label=lb); ax[2].plot(r[v], w[v], lw=1.2, label=lb)
for a_, yl in zip(ax, ("Carmona 400 kV [kV]", "Moroccan unit Q [Mvar, generated > 0]", "Moroccan unit speed - 50 Hz [mHz]")):
    a_.set_ylabel(yl); a_.grid(alpha=0.3); a_.legend(fontsize=8); a_.axvline(57.22, color="0.5", ls=":")
ax[0].set_ylim(414, 432); ax[2].set_xlim(*A.xlim); ax[2].set_xlabel("report time r [s after 12:32:00]")
ax[0].set_title("Granada trip (r 57.22): Moroccan PSS gain vs the Carmona dip (B2 probes, Granada forced)")
fig.tight_layout(); fig.savefig(A.fig, dpi=110); print("figure", A.fig)
