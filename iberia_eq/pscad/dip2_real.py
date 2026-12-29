r"""Full-curve score r 57.3-66 of stage B2 PSCAD records, same measures as dip2_score.py (RUNLOG sec 157, agent claude-paper).
usage: python dip2_real.py <run> [<run> ...] [--fig out.png]"""
import argparse, csv, os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "rms")]
import carmona_ref as CR
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--fig"); A = ap.parse_args(); e = np.arange(57.3, 66, .02)
tc, vc = (np.asarray(x) for x in CR.fig18()); k = np.isfinite(vc); rep = np.interp(e, tc[k], vc[k]); w = e > 59.5
q = np.array(sorted((float(x["t_sim_s"]), float(x["f_iberia_Hz"])) for x in csv.DictReader(open(os.path.join(H, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")) if x["f_iberia_Hz"])).T; fre = np.interp(e, *q); Y = {}
print(f"run          rms kV  shape   mean  lowest at r   f rms mHz  peak-to-peak r 59.5-66 kV (report {np.ptp(rep[w]):.1f})")
for run in A.runs:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t) - 12; n = max(1, int(.2 / np.median(np.diff(r)))); sm = lambda x: np.interp(e, r, np.convolve(np.asarray(x)[:len(r)], np.ones(n) / n, "same"))
    y = sm(np.sqrt(sum(np.asarray(c[f"V_CAR[{j}]"]) ** 2 for j in (1, 2, 3)))); ws = [z for z in c if z.startswith("SyncUnit(") and z.endswith(":Wspd") and abs(np.median(c[z.replace("Wspd", "POUT")])) > .05]
    f = sm(np.median([np.asarray(c[z]) for z in ws], 0) / 2 / np.pi); d = y - rep; Y[run] = (y, f); print(f"{run:12s} {np.sqrt(np.mean(d ** 2)):5.2f}  {d.std():5.2f}  {d.mean():+5.2f}   {d.min():+5.1f} {e[d.argmin()]:5.1f}    {1000 * np.sqrt(np.mean((f - fre) ** 2)):6.1f}   {np.ptp(y[w]):5.1f}")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; fg, ax = plt.subplots(2, 1, figsize=(9, 7), sharex=True); ax[0].plot(e, rep, "k", lw=2, label="Report, Fig 1-8"); ax[1].plot(e, fre, "k", lw=2, label="Report, Fig 1-10")
    for a, (y, f) in Y.items(): ax[0].plot(e, y, label="PSCAD " + a); ax[1].plot(e, f)
    ax[0].set_ylabel("Carmona [kV]"); ax[1].set_ylabel("Frequency, Iberia [Hz]"); ax[1].set_xlabel("Report time after 12:32:00 [s]"); [(a.legend(), a.grid(alpha=.3)) for a in ax]; fg.tight_layout(); fg.savefig(A.fig, dpi=130)
