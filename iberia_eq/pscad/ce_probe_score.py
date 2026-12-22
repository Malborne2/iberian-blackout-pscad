r"""Score of the r 55-70 window after the Granada trip (RUNLOG S35 sec 25, claude-mac; owner: calibrate the r 56-65 dip and swing).

usage: python iberia_eq\pscad\ce_probe_score.py <run> [<run> ...] [--fig out.png]
Per run (B2 records, e.g. v58kgb, v58mE1b):
  Carmona 400 kV (V_CAR, 0.1 s rms mean) vs Fig 1-8 (carmona_ref.fig18): rms / mean / min error over r 56-65 and r 65-76;
  Iberian frequency (median of the Iberian SyncUnit speeds, 0.2 s mean) vs Fig 1-10 f_iberia: rms over r 55-67, lowest value r 57-60
  (report 49.952 Hz at r 58.4);
  CEW speed (SyncUnit P0 -795, 4 s on 50 GVA) peak-to-peak r 58-64 (report Fig 1-10 f_CE is smooth: no 0.5 Hz swing);
  France AC tie PFR: change r 57.0 -> its extreme in r 57.2-60 (the overshoot) and peak-to-peak r 60-66.
Figure: Carmona, Iberian frequency and PFR, r 54-70, every run against the report.
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from legacy_out import load
import carmona_ref as CRF
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--fig"); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")))
p = sorted((float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in rows if q["f_iberia_Hz"]); TI, VI = np.array(p).T
TC, VC = (np.asarray(x) for x in CRF.fig18())
out = {}
for run in A.runs:
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12; dt = t[1] - t[0]
    def sm(x, w):
        n = max(1, int(w / dt)); return np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
    car = sm(np.sqrt(sum(c[f"V_CAR[{i}]"] ** 2 for i in (1, 2, 3))), 0.1)
    ws = sorted(k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd"))
    ce = [k for k in ws if abs(np.median(c[k.replace("Wspd", "POUT")])) < 0.05]      # the two 50 GVA CE units carry ~0 pu
    fi = np.median(np.array([sm(c[k], 0.2) for k in ws if k not in ce]) / (2 * np.pi), axis=0)
    pf = sm(c["PFR"], 0.2); K = lambda q: np.argmin(abs(r - q))
    def err(a, b):
        m = (r >= a) & (r <= b); e = car[m] - np.interp(r[m], TC, VC); return np.sqrt(np.mean(e ** 2)), e.mean(), e.min()
    m = (r >= 55) & (r <= 67); ef = fi[m] - np.interp(r[m], TI, VI)
    w = (r >= 57.2) & (r <= 60); dP = pf[w] - pf[K(57.0)]; ov = dP[np.argmax(abs(dP))]
    w2 = (r >= 60) & (r <= 66); m3 = (r >= 58) & (r <= 64)
    cew = max(ce, key=lambda k: np.std(c[k][m3])) if ce else None
    s = dict(car1=err(56, 65), car2=err(65, min(76, r[-1])), frms=1000 * np.sqrt(np.mean(ef ** 2)), fmin=fi[(r >= 57) & (r <= 60)].min(),
             cew=1000 * np.ptp(sm(c[cew], 0.1)[m3]) / (2 * np.pi) if cew else np.nan, ov=ov, pp=np.ptp(pf[w2]))
    out[run] = (r, car, fi, pf)
    print(f"{run:14s} CAR r56-65 rms {s['car1'][0]:.2f} mean {s['car1'][1]:+.2f} min {s['car1'][2]:+.1f} kV | r65-76 rms {s['car2'][0]:.2f} | "
          f"f_IB rms {s['frms']:.1f} mHz, min {s['fmin']:.4f} (rep 49.952) | CEW p-p {s['cew']:.1f} mHz | PFR step {s['ov']:+.0f} MW, p-p r60-66 {s['pp']:.0f} MW")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(11, 11), sharex=True)
    ax[0].plot(TC, VC, color="#c0392b", lw=2.4, label="Report Fig 1-8 (Carmona)"); ax[1].plot(TI, VI, color="#c0392b", lw=2.4, label="Report Fig 1-10 (Iberia)")
    for run, (r, car, fi, pf) in out.items():
        m = (r >= 54) & (r <= 70); ax[0].plot(r[m], car[m], lw=1.2, label=run); ax[1].plot(r[m], fi[m], lw=1.2, label=run); ax[2].plot(r[m], pf[m], lw=1.2, label=run)
    ax[0].set_ylabel("Carmona 400 kV [kV]"); ax[1].set_ylabel("Iberian frequency [Hz]"); ax[2].set_ylabel("France AC tie PFR [MW]")
    ax[0].set_ylim(412, 430); ax[1].set_ylim(49.92, 49.99); ax[2].set_xlabel("report time r [s after 12:32:00]"); ax[0].set_xlim(54, 70)
    for x in ax: x.grid(alpha=.3); x.axvline(57.22, color="gray", ls=":"); x.legend(fontsize=8, ncol=2)
    ax[0].set_title("r 54-70 after the Granada trip (r 57.22): CE-equivalent probes"); fig.tight_layout(); fig.savefig(A.fig, dpi=110); print("figure", A.fig)
