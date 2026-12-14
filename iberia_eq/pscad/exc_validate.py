r"""Offline lever delta vs PSCAD screen delta (RUNLOG S34c sec 77, agent claude-main): validates fullnet_swing's exc=1 model.

usage: python iberia_eq/pscad/exc_validate.py --ref dumps/<pre>_base.npz --var dumps/<pre>_<variant>.npz --rec dumps/<replay of the
       PSCAD screen>_base.npz [--fig figs_s34/<name>.png]
  --ref: plain replay of the reference record (its rec_* = PSCAD reference A); --var: the offline variant on the same record;
  --rec: any fullnet dump of the PSCAD screen record B (only its rec_* channels are used).
Prints, for model (ref replay -> variant) and PSCAD (A -> B): Madrid minimum and its time (r 79.5-81.6), Iberian median frequency
crossings 49.5 / 49 / 48.5 / 48 Hz, CE slip proxy = time of the Madrid minimum, AC tie (model) / PFR (record) first export peak, and
the RMS of delta(model) - delta(PSCAD) for Madrid kV and frequency over r 79-82.
"""
import argparse
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--ref", required=True); ap.add_argument("--var", required=True); ap.add_argument("--rec", required=True)
ap.add_argument("--fig"); ap.add_argument("--t1", type=float, default=82.5); A = ap.parse_args()
R, V, B = np.load(A.ref), np.load(A.var), np.load(A.rec)
t = R["t"]; t = t[t <= min(A.t1, B["t"][-1], V["t"][-1])]
g = lambda d, k: np.interp(t, d["t"], d[k])
def cross(f, x):
    j = np.flatnonzero((f < x) & (t > 79.0)); return t[j[0]] if len(j) else np.nan
def stats(mad, f, tie):
    m = (t > 79.5) & (t < 81.6); j = np.argmin(np.where(m, mad, 1e9)); mp = (t > 80.0) & (t < 81.0)
    return dict(vmin=mad[j], tmin=t[j], **{f"f{x:g}": cross(f, x) for x in (49.5, 49.0, 48.5, 48.0)}, tiepk=np.nanmax(np.where(mp, tie, np.nan)))
mod = {n: dict(mad=g(d, "mod_MAD"), f=g(d, "mod_fIb"), tie=g(d, "mod_tieAC")) for n, d in (("ref", R), ("var", V))}
rec = {n: dict(mad=g(d, "rec_MAD"), f=g(d, "mod_recFIb"), tie=g(d, "mod_recPfr")) for n, d in (("A", R), ("B", B))}
S = {n: stats(x["mad"], x["f"], x["tie"]) for n, x in list(mod.items()) + list(rec.items())}
keys = ("vmin", "tmin", "f49.5", "f49", "f48.5", "f48", "tiepk")
print(f"{'':12s} " + " ".join(f"{k:>8s}" for k in keys))
for n, lab in (("ref", "model ref"), ("var", "model var"), ("A", "PSCAD A"), ("B", "PSCAD B")):
    print(f"{lab:12s} " + " ".join(f"{S[n][k]:8.2f}" for k in keys))
print(f"{'d model':12s} " + " ".join(f"{S['var'][k] - S['ref'][k]:+8.2f}" for k in keys))
print(f"{'d PSCAD':12s} " + " ".join(f"{S['B'][k] - S['A'][k]:+8.2f}" for k in keys))
w = (t >= 79.0) & (t <= 82.0)
for n_, r_ in (("ref", "A"), ("var", "A")):                     # replay offset: the model against the record it replays
    print(f"offset {n_} vs PSCAD A (r 79-82): RMS Madrid {np.sqrt(np.mean((mod[n_]['mad'] - rec[r_]['mad'])[w] ** 2)):.1f} kV, "
          f"mean {np.mean((mod[n_]['mad'] - rec[r_]['mad'])[w]):+.1f} kV; RMS f {np.sqrt(np.mean((mod[n_]['f'] - rec[r_]['f'])[w] ** 2)):.3f} Hz; "
          f"RMS tie {np.sqrt(np.mean((mod[n_]['tie'] - rec[r_]['tie'])[w] ** 2)):.0f} MW")
for q, u in (("mad", "kV"), ("f", "Hz")):
    dm = mod["var"][q] - mod["ref"][q]; dp = rec["B"][q] - rec["A"][q]
    print(f"delta {q:3s}: RMS model {np.sqrt(np.mean(dm[w] ** 2)):.3f} / PSCAD {np.sqrt(np.mean(dp[w] ** 2)):.3f} / model - PSCAD {np.sqrt(np.mean((dm - dp)[w] ** 2)):.3f} {u}")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
    for i, (q, lab) in enumerate((("mad", "Madrid 400 kV [kV]"), ("f", "Iberian frequency [Hz]"), ("tie", "AC export [MW]"))):
        ax[i].plot(t, rec["A"][q], "k--", lw=1.2, label="PSCAD reference"); ax[i].plot(t, rec["B"][q], "r--", lw=1.2, label="PSCAD screen")
        ax[i].plot(t, mod["ref"][q], "k", lw=1, label="offline replay"); ax[i].plot(t, mod["var"][q], "r", lw=1, label="offline exc variant")
        ax[i].set_ylabel(lab); ax[i].grid(alpha=0.3)
    ax[0].legend(fontsize=8); ax[2].set_xlabel("report time [s after 12:32:00]"); ax[2].set_xlim(79, t[-1])
    fig.tight_layout(); fig.savefig(A.fig, dpi=110); print(A.fig)
