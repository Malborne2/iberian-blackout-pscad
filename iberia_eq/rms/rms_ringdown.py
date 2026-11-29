r"""Ring-down comparison PSCAD vs RMS (S31 sec 2, V5 design gate 5.2.3): mode frequency and damping after a step.

usage: python iberia_eq\rms\rms_ringdown.py rd_v4b_20s iberia_eq\rms\out_rd_v4b_q-1.npz [more .npz] --t0 12 [--t1 20] [--sig ptie|f]
Fits x(t) = c + a e^(-sigma t) cos(2 pi f t + phi) (+ a second decaying cosine) to the signal from t0 + 0.3 s to t1:
the tie P (PFR, 20 ms mean) or the mean unit frequency. Prints f, damping ratio and the fit quality for PSCAD and each
RMS run; figure figs/rms_ringdown_<tag>.png. PSCAD series come from pscad_ref.py (cached ref_<tag>.npz).
"""
import argparse, os, sys
import numpy as np
from scipy.optimize import least_squares
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pscad_ref import ref

ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("npz", nargs="*"); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--t1", type=float, default=20.0); ap.add_argument("--sig", default="ptie"); a = ap.parse_args()


def fit(t, y):
    s = (t >= a.t0 + 0.3) & (t <= a.t1); t, y = t[s] - a.t0, y[s]
    def model(p):
        c, a1, s1, f1, p1, a2, s2, f2, p2 = p
        return c + a1 * np.exp(-s1 * t) * np.cos(2 * np.pi * f1 * t + p1) + a2 * np.exp(-s2 * t) * np.cos(2 * np.pi * f2 * t + p2)
    best = None
    for f0 in (0.25, 0.32, 0.4):
        p0 = [y.mean(), np.ptp(y) / 2, 0.1, f0, 0.0, np.ptp(y) / 10, 0.5, 0.6, 0.0]
        r = least_squares(lambda p: model(p) - y, p0, bounds=([-np.inf, 0, -2, 0.1, -np.pi, 0, -2, 0.45, -np.pi], [np.inf, np.inf, 5, 0.45, np.pi, np.inf, 5, 1.5, np.pi]))
        if best is None or r.cost < best.cost: best = r
    c, a1, s1, f1, p1, a2, s2, f2, p2 = best.x
    z = s1 / np.hypot(s1, 2 * np.pi * f1) * 100; rms = np.sqrt(np.mean(best.fun ** 2)) / max(np.ptp(y), 1e-9)
    return t + a.t0, y, f1, z, rms, model(best.x)


fig, ax = plt.subplots(figsize=(10, 5)); out = []
R = ref(a.tag); tp = R["t"]; yp = R["Ptie"] if a.sig == "ptie" else R["w"].mean(1) * 50
t_, y_, f, z, q, m = fit(tp, yp); out.append(f"PSCAD {a.tag}: f {f:.3f} Hz, damping {z:.2f} % (fit rms {q:.3f} of p-p)")
ax.plot(tp, yp, c="k", lw=1.2, label=f"PSCAD {a.tag}: {f:.3f} Hz, {z:.1f} %")
for fn in a.npz:
    o = np.load(fn); mo = np.array([not (u.startswith("M") and u != "Morocco") and not u.startswith("CE") for u in o["units"]])
    yr = o["Ptie"] if a.sig == "ptie" else o["w"][:, mo].mean(1) * 50
    t_, y_, f, z, q, m = fit(o["t"], yr); out.append(f"RMS {os.path.basename(fn)}: f {f:.3f} Hz, damping {z:.2f} % (fit rms {q:.3f})")
    ax.plot(o["t"], yr, lw=1, label=f"RMS {os.path.basename(fn)}: {f:.3f} Hz, {z:.1f} %")
ax.axvline(a.t0, c="grey", ls=":"); ax.set_xlim(a.t0 - 1, a.t1); ax.grid(alpha=.3); ax.legend(fontsize=8)
ax.set_ylabel("tie P [MW]" if a.sig == "ptie" else "mean unit f [Hz]"); ax.set_xlabel("t [s]")
ax.set_title(f"ring-down after the step at {a.t0:g} s: PSCAD vs RMS"); fig.tight_layout()
fp = os.path.join(HERE, "..", "pscad", "figs", f"rms_ringdown_{a.tag}.png"); fig.savefig(fp, dpi=110)
txt = "\n".join(out); print(txt); print(fp); open(os.path.join(HERE, "rms_ringdown.txt"), "a", encoding="utf-8").write(txt + "\n")
