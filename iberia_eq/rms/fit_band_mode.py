r"""Growth rate of one mode in a PSCAD run from a band-passed speed signal (S31 sec 32: twin bias on the 0.6 Hz mode).

usage: python iberia_eq\rms\fit_band_mode.py v6g_20s [v6e_20s ...] [--band 0.45 0.75] [--units "E1 N embedded NW" "G4 N thermal" M1 ...]
                                             [--win 6 11.5 --win 13 20] [--npz iberia_eq\rms\out_v6g_rd.npz ...]
Signal: sum of the listed units' speed deviations from the mean of all units (the mode shape: these units swing
together against CE-West), 4th-order Butterworth band-pass (zero phase), Hilbert envelope; per window a straight-line
fit of log(envelope) gives sigma [1/s] (> 0 growing), and the zero-crossing frequency. With --npz the same is done on
twin time series of the same event (one npz per tag, same order). Ends of each window (0.5 s) are discarded.
"""
import argparse, os, sys
import numpy as np
from scipy.signal import butter, sosfiltfilt, hilbert
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pscad_ref import ref

ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--band", type=float, nargs=2, default=[0.45, 0.75])
ap.add_argument("--units", nargs="+", default=["E1 N embedded NW", "G4 N thermal", "M1", "E2 SW embedded SCE"])
ap.add_argument("--win", type=float, nargs=2, action="append"); ap.add_argument("--npz", nargs="*", default=[]); a = ap.parse_args()
WIN = a.win or [[6.0, 11.5], [13.0, 20.0]]


SIG = {}


def fit(t, w, units, names, key=None):
    ok = np.isfinite(w).all(1); t, w = t[ok], w[ok]                     # a snapshot restart's series is NaN before its start
    dt = np.median(np.diff(t)); x = sum((w[:, names.index(u)] - w.mean(1)) for u in units if u in names) * 50e3   # mHz
    sos = butter(4, [b * 2 * dt for b in a.band], btype="band", output="sos"); y = sosfiltfilt(sos, x - x.mean())
    env = np.abs(hilbert(y)); out = []
    if key: SIG[key] = (t, y, env)
    for w0, w1 in WIN:
        s = (t >= w0 + 0.5) & (t <= min(w1, t[-1]) - 0.5)
        if s.sum() < 20: out.append(None); continue
        sg = np.polyfit(t[s], np.log(np.maximum(env[s], 1e-9)), 1)[0]
        zc = np.where(np.diff(np.sign(y[s])) != 0)[0]; f = (len(zc) - 1) / 2 / (t[s][zc[-1]] - t[s][zc[0]]) if len(zc) > 2 else np.nan
        out.append((sg, f, env[s].mean()))
    return out


fmt = lambda r: "n/a" if r is None else f"sigma {r[0]:+.3f}/s at {r[1]:.3f} Hz (mean env {r[2]:.2f} mHz)"
for k, tag in enumerate(a.tags):
    R = ref(tag); res = fit(R["t"], R["w"], a.units, list(R["units"]), ("P", tag))
    print(f"PSCAD {tag:12s} " + " | ".join(f"{w0:g}-{w1:g} s: {fmt(r)}" for (w0, w1), r in zip(WIN, res)))
    if k < len(a.npz):
        o = dict(np.load(a.npz[k])); res = fit(o["t"], o["w"], a.units, list(o["units"]), ("R", tag))
        print(f"RMS   {os.path.basename(a.npz[k]):12s} " + " | ".join(f"{w0:g}-{w1:g} s: {fmt(r)}" for (w0, w1), r in zip(WIN, res)))

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(len(a.tags), 1, figsize=(11, 2.6 * len(a.tags)), sharex=True, squeeze=False)
for k, tag in enumerate(a.tags):
    for src, col, lab in (("P", "k", "PSCAD"), ("R", "C1", "RMS twin")):
        if (src, tag) in SIG:
            t, y, env = SIG[(src, tag)]; ax[k, 0].plot(t, y, color=col, lw=0.8, label=lab); ax[k, 0].plot(t, env, color=col, lw=0.5, ls="--")
    ax[k, 0].axvline(12, color="r", lw=0.6, ls=":"); ax[k, 0].set_ylabel(tag + " [mHz]"); ax[k, 0].grid(alpha=0.3); ax[k, 0].legend(fontsize=7, loc="upper left")
    ax[k, 0].set_xlim(5, 20)
ax[-1, 0].set_xlabel("t [s] (release 5 s, HVDC block 12 s)")
ax[0, 0].set_title(f"0.6 Hz north mode: {'+'.join(a.units)} speed vs system mean, band {a.band[0]}-{a.band[1]} Hz")
out = os.path.join(HERE, "..", "pscad", "figs", "band_" + "_".join(a.tags) + ".png"); fig.tight_layout(); fig.savefig(out, dpi=100); print(os.path.abspath(out))
