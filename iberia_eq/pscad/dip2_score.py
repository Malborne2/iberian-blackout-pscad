r"""Full-curve score of dip2_swing.py variants as a CHANGE to the PSCAD record: PSCAD + (variant - base), so the offline model's own offset cancels (RUNLOG sec 152, agent claude-paper).
usage: python dip2_score.py <run> <dir with <run>_<name>.npy> [--fig out.png --show a,b]
Carmona against [FR] Fig 1-8, absolute; "shape" without the mean error; frequency against Fig 1-10; both over r 57.3-66, every 20 ms. Largest under-swing = lowest value of (curve - report)."""
import argparse, csv, glob, os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "rms")]
import carmona_ref as CR, swing_free as sf
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("dir"); ap.add_argument("--fig"); ap.add_argument("--show", default=""); A = ap.parse_args()
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], A.run), "v2"); r = np.asarray(t) - 12; n = max(1, int(.2 / np.median(np.diff(r)))); sm = lambda x: np.convolve(np.asarray(x)[:len(r)], np.ones(n) / n, "same")
e = np.arange(57.3, 66, .02); car = np.interp(e, r, sm(np.sqrt(sum(np.asarray(c[f"V_CAR[{j}]"]) ** 2 for j in (1, 2, 3)))))
ws = [k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd") and abs(np.median(c[k.replace("Wspd", "POUT")])) > .05]; fr = np.interp(e, r, sm(np.median([np.asarray(c[k]) for k in ws], 0) / 2 / np.pi))
tc, vc = (np.asarray(x) for x in CR.fig18()); k = np.isfinite(vc); rep = np.interp(e, tc[k], vc[k])
q = np.array(sorted((float(x["t_sim_s"]), float(x["f_iberia_Hz"])) for x in csv.DictReader(open(os.path.join(H, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")) if x["f_iberia_Hz"])).T; fre = np.interp(e, *q)
col = lambda o, j: np.interp(e, o[:, 0], np.convolve(np.pad(o[:, j], 10, "edge"), np.ones(21) / 21, "valid")); L = lambda nm: np.load(os.path.join(A.dir, f"{A.run}_{nm}.npy")); jv = sf.COL.index("WAN"); b = L("base"); R = []; Y = {}
for p in glob.glob(os.path.join(A.dir, A.run + "_*.npy")):
    nm = os.path.basename(p)[len(A.run) + 1:-4]; o = np.load(p)
    if o[-1, 0] < 65.9: continue
    y = car + col(o, jv) - col(b, jv); f = fr + col(o, 2) - col(b, 2); Y[nm] = (y, f); d = y - rep
    R.append((float(np.sqrt(np.mean(d ** 2))), nm, float(d.std()), float(d.min()), float(e[d.argmin()]), 1000 * float(np.sqrt(np.mean((f - fre) ** 2))), float(np.ptp(y[(e > 59.5) & (e < 66)]))))
print("name      rms kV  shape  lowest at r     f rms mHz  peak-to-peak r 59.5-66 [kV]   (report p-p %.1f)" % np.ptp(rep[(e > 59.5) & (e < 66)]))
for x in sorted(R): print(f"{x[1]:9s} {x[0]:5.2f}  {x[2]:5.2f}  {x[3]:+5.1f} {x[4]:5.1f}   {x[5]:6.1f}   {x[6]:5.1f}")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; fg, ax = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    ax[0].plot(e, rep, "k", lw=2, label="Report, Fig 1-8"); ax[1].plot(e, fre, "k", lw=2, label="Report, Fig 1-10")
    for nm in ["base"] + [z for z in A.show.split(",") if z]: ax[0].plot(e, Y[nm][0], label="PSCAD now" if nm == "base" else "Forecast: " + nm); ax[1].plot(e, Y[nm][1])
    ax[0].set_ylabel("Carmona [kV]"); ax[1].set_ylabel("Frequency, Iberia [Hz]"); ax[1].set_xlabel("Report time after 12:32:00 [s]"); ax[0].legend(); ax[1].legend(); [a.grid(alpha=.3) for a in ax]; fg.tight_layout(); fg.savefig(A.fig, dpi=130)
