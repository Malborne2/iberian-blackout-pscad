r"""Compare an RMS run (rms_sim.py .npz) with the PSCAD settle it models (S30 sec 31).

usage: python iberia_eq\rms\rms_compare.py iberia_eq\rms\out_v4b.npz v4b_settle [--label text] [--out figs/rms_cmp_v4b.png]
Prints per window (1.6-1.9 s source stage, 4.5-5 s before release, 9-10 s, 14-18 s): Spanish 400 kV mean / max (PSCAD - LF),
machine P / Q sums (SyncUnits incl. Morocco, without pumps), tie P / Q, RES P / Q absorbed, mean unit frequency and its
swing p-p, and the per-bus RMS - PSCAD voltage difference (mean, rms, worst). Figure: the same quantities over time.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pscad_ref import ref

ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("tag"); ap.add_argument("--label", default="RMS")
ap.add_argument("--out"); a = ap.parse_args()
o = dict(np.load(a.npz)); R = ref(a.tag)
rb = [b.replace("-", "_").replace(" ", "_") for b in o["buses"]]
ES = [b for b in rb if b not in ("PT_N", "PT_S", "PS_PT", "FR", "MA", "MA_B", "Morocco_term", "CEW", "CEE") and not b.startswith(("PS_", "CE"))]
iR = [list(R["buses"]).index(b) for b in ES]; iO = [rb.index(b) for b in ES]; vlf = o["Vlf"][iO]
mo = np.array([not (u.startswith("M") and u != "Morocco") for u in o["units"]])
def at(t, x, w0, w1): s = (t >= w0) & (t <= w1); return x[s].mean(0)
rows = []
for w0, w1 in ((1.6, 1.9), (4.5, 5.0), (9.0, 10.0), (14.0, 18.0)):
    if o["t"][-1] < w1 or R["t"][-1] < w1: continue
    vo, vr = at(o["t"], o["V"][:, iO], w0, w1), at(R["t"], R["V"][:, iR], w0, w1); d = vo - vr
    fo = at(o["t"], o["w"][:, mo].mean(1), w0, w1) * 50; fr = at(R["t"], R["w"].mean(1), w0, w1) * 50
    so = (o["t"] >= w0) & (o["t"] <= w1); sr = (R["t"] >= w0) & (R["t"] <= w1)
    print(f"== {w0:g}-{w1:g} s        RMS / PSCAD")
    print(f"   ES 400 kV - LF mean  {np.mean(vo - vlf):+6.2f} / {np.mean(vr - vlf):+6.2f} kV   max {np.max(vo - vlf):+6.2f} / {np.max(vr - vlf):+6.2f}")
    print(f"   machines P           {at(o['t'], o['P'][:, mo].sum(1), w0, w1):6.0f} / {at(R['t'], R['P'].sum(1), w0, w1):6.0f} MW   "
          f"Q {at(o['t'], o['Q'][:, mo].sum(1), w0, w1):+6.0f} / {at(R['t'], R['Q'].sum(1), w0, w1):+6.0f} Mvar")
    print(f"   tie P                {at(o['t'], o['Ptie'], w0, w1):+6.0f} / {at(R['t'], R['Ptie'], w0, w1):+6.0f} MW   Q {at(o['t'], o['Qtie'], w0, w1):+5.0f} / {at(R['t'], R['Qtie'], w0, w1):+5.0f}")
    print(f"   RES P                {at(o['t'], o['Pres'].sum(1), w0, w1):6.0f} / {at(R['t'], R['Pres'].sum(1), w0, w1):6.0f} MW   "
          f"Q abs {at(o['t'], o['Qres'].sum(1), w0, w1):+6.0f} / {at(R['t'], R['Qres'].sum(1), w0, w1):+6.0f}")
    print(f"   mean f               {fo:.4f} / {fr:.4f} Hz; swing p-p {1e3 * np.ptp(o['w'][so][:, mo].mean(1)) * 50:.1f} / {1e3 * np.ptp(R['w'][sr].mean(1)) * 50:.1f} mHz")
    k = np.argmax(np.abs(d)); print(f"   per bus RMS - PSCAD: mean {d.mean():+.2f}, rms {np.sqrt(np.mean(d ** 2)):.2f}, worst {ES[k]} {d[k]:+.2f} kV")
def mode(t, x, w0=7.0, w1=None):
    """dominant swing of x (mean unit f) over [w0, w1]: frequency from the FFT peak (0.1-1 Hz, zero-padded), damping from
    a least-squares fit of a decaying cosine at that frequency."""
    s = (t >= w0) & (t <= (w1 or t[-1])); tt, y = t[s], x[s] - x[s].mean(); dt = np.median(np.diff(tt))
    n = 2 ** 16; F = np.fft.rfftfreq(n, dt); A = np.abs(np.fft.rfft(y * np.hanning(len(y)), n)); m = (F > 0.1) & (F < 1.0)
    f0 = F[m][np.argmax(A[m])]; from scipy.optimize import curve_fit
    try:
        p, _ = curve_fit(lambda t_, a, sg, ph, f: a * np.exp(-sg * (t_ - tt[0])) * np.cos(2 * np.pi * f * (t_ - tt[0]) + ph), tt, y, p0=[np.ptp(y) / 2, 0.1, 0.0, f0], maxfev=20000)
        return p[3], 100 * p[1] / np.hypot(p[1], 2 * np.pi * p[3])
    except Exception:
        return f0, np.nan
fo, zo = mode(o["t"], o["w"][:, mo].mean(1)); fr_, zr = mode(R["t"], R["w"].mean(1))
print(f"== swing of the mean unit frequency, 7 s - end: RMS {fo:.3f} Hz, damping {zo:.1f} %; PSCAD {fr_:.3f} Hz, damping {zr:.1f} %")
fig, ax = plt.subplots(5, 1, figsize=(11, 14), sharex=True)
def ser(t, X, i, lf): return X[:, i].mean(1) - lf.mean()
ax[0].plot(R["t"], R["V"][:, iR].mean(1) - vlf.mean(), c="k", lw=1.2, label=f"PSCAD {a.tag}"); ax[0].plot(o["t"], o["V"][:, iO].mean(1) - vlf.mean(), c="C1", label=a.label)
ax[0].set_ylabel("ES 400 kV mean - LF [kV]"); ax[0].set_ylim(-3, 6)
ax[1].plot(R["t"], R["Q"].sum(1), c="k", lw=1.2); ax[1].plot(o["t"], o["Q"][:, mo].sum(1), c="C1"); ax[1].set_ylabel("machines Q [Mvar]"); ax[1].set_ylim(-2500, 0)
ax[2].plot(R["t"], R["P"].sum(1), c="k", lw=1.2); ax[2].plot(o["t"], o["P"][:, mo].sum(1), c="C1"); ax[2].set_ylabel("machines P [MW]"); ax[2].set_ylim(13000, 18000)
ax[3].plot(R["t"], R["Ptie"], c="k", lw=1.2); ax[3].plot(o["t"], o["Ptie"], c="C1"); ax[3].set_ylabel("France tie P [MW]"); ax[3].set_ylim(200, 800)
ax[4].plot(R["t"], R["w"].mean(1) * 50, c="k", lw=1.2); ax[4].plot(o["t"], o["w"][:, mo].mean(1) * 50, c="C1"); ax[4].set_ylabel("mean unit f [Hz]")
ax[4].set_ylim(49.97, 50.03); ax[4].set_xlabel("t [s]")
for x_ in ax: x_.grid(alpha=.3); x_.axvline(2, c="grey", ls=":"); x_.axvline(5, c="grey", ls=":")
ax[0].legend(); ax[0].set_title(f"RMS model vs PSCAD: {a.tag} (dotted: machine on 2 s, rotor release 5 s)")
fig.tight_layout(); fp = a.out or os.path.join(HERE, "..", "pscad", "figs", f"rms_cmp_{a.tag}.png"); fig.savefig(fp, dpi=110); print(fp)
