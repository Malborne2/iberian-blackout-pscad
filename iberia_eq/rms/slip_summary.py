r"""Loss-of-synchronism and frequency timing of twin replays (S31 sec 59): MAD - CE-West angle 90°, Iberian mean
frequency crossings 49.5 / 49.0 / 48.0 Hz, against [FR] (79.62 / 80.18 / 80.60 / 82.04 s).
usage: python iberia_eq\rms\slip_summary.py <tag> ..."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for tg in sys.argv[1:]:
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tg}.npz"), allow_pickle=True); t = d["t"]; r = (t - 12 if t[-1] > 50 else np.where(t < 27.2, (t - 12) * 5, 76 + (t - 27.2)))
    bl = [str(b) for b in d["buses"]]; ul = [str(u) for u in d["units"]]; ok = np.cumprod(np.all(np.abs(d["V"]) < 800, axis=1)).astype(bool)
    ib = [i for i, u in enumerate(ul) if not u.startswith(("CE", "Morocco"))]; f = 50 * d["w"][:, ib].mean(1)
    a = np.unwrap(np.deg2rad(d["A"][:, bl.index("MAD")] - d["A"][:, bl.index("CEW")])) * 180 / np.pi
    cr = lambda th: next((f"{r[k]:.2f}" for k in range(len(r)) if ok[k] and r[k] > 70 and f[k] < th), "-")
    k90 = next((f"{r[k]:.2f}" for k in range(len(r)) if r[k] > 70 and abs(a[k]) > 90), "-")
    print(f"{tg:14s} 90° {k90:>6s} | f < 49.5 {cr(49.5):>6s}  49.0 {cr(49.0):>6s}  48.0 {cr(48.0):>6s}   (report 79.62 | 80.18 80.60 82.04)")
