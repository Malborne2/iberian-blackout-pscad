r"""France tie step test (S30 sec 27): does the tie hold a ~2.9 GW Iberian surplus, and how does the swing decay?

usage: python iberia_eq\pscad\check_tie.py tie_z20 tie_z14 [--tstep 28.5 18.5]
Each run starts from its own case's snapshot; the step uses live compare edits (set_live.py), because upramp/source3
data are frozen in a snapshot: UF logic enabled at the step time (UFEN X), the four 49.5 Hz stages moved to 50.3 Hz
(pumps M1 + M2 2,066 MW, Portuguese unit M6, Portuguese DSO step -575 MW) and the HVDC block (1,000 MW export) at
the step time: a net Iberian surplus of ~2.9 GW. --tstep gives one step time per run (times are aligned on it). Prints per run: tie P before the step, peak export, the
swing after it (peak-to-peak in 1 s windows), machine frequency spread (slip = spread > 1 Hz or mean f off 50 by > 0.5 Hz), and plots P France and
mean machine frequency. Writes figs/check_tie.png.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load

ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--tstep", type=float, nargs="+", default=[28.5]); a = ap.parse_args()
fig, ax = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
for k_, tg in enumerate(a.tags):
    ts = a.tstep[min(k_, len(a.tstep) - 1)]
    t, d = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tg), "v2")
    n = max(1, int(round(0.02 / (t[1] - t[0])))); P = np.convolve(d["PFR"], np.ones(n) / n, "same")   # 20 ms mean
    W = np.array([d[k] for k in d if k.startswith("SyncUnit") and k.endswith(":Wspd")]) / (2 * np.pi)
    sp = W.max(0) - W.min(0); i0 = np.searchsorted(t, ts)
    pre = P[max(0, i0 - int(1.0 / (t[1] - t[0]))):i0].mean(); post = slice(i0, None)
    slip = t[i0:][(sp[i0:] > 1.0) | (np.abs(W.mean(0)[i0:] - 50.0) > 0.5)]   # Iberia slips against France as one group: mean f, not only spread
    print(f"{tg}: P France before the step {pre:6.0f} MW; after: max {P[post].max():6.0f}, min {P[post].min():6.0f} MW; "
          f"max machine spread {sp[post].max():.3f} Hz; {'SLIP from %.2f s' % slip[0] if len(slip) else 'no slip'}; end {t[-1]:.2f} s")
    for w0 in np.arange(ts, t[-1] - 0.999, 1.0):
        s = slice(np.searchsorted(t, w0), np.searchsorted(t, w0 + 1.0))
        print(f"   {w0:5.1f}-{w0 + 1:5.1f} s: P {P[s].mean():6.0f} MW, p-p {np.ptp(P[s]):6.0f} MW, mean f {W.mean(0)[s].mean():.3f} Hz")
    ax[0].plot(t - ts, P, lw=1, label=tg); ax[1].plot(t - ts, W.mean(0), lw=1, label=tg)
ax[0].axhline(5587, ls=":", c="k"); ax[0].text(-1, 5587, " report export max 5,587 MW", va="bottom", fontsize=8)
ax[0].set_ylabel("P Iberia -> France [MW] (20 ms mean)"); ax[0].legend(); ax[0].grid(alpha=.3)
ax[1].set_ylabel("mean machine f [Hz]"); ax[1].set_xlabel("t - step time [s]"); ax[1].grid(alpha=.3); ax[1].set_ylim(49.6, 51.0)
ax[0].set_title(f"France tie step test: {', '.join(a.tags)} (export test: surplus; imp_*: 2.87 GW RES loss)")
fig.tight_layout(); out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs", f"check_tie_{a.tags[0]}.png"); fig.savefig(out, dpi=110); print(out)
