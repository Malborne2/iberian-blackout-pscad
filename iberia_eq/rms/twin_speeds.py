r"""Twin machine speeds around separation (S31 sec 102): does the twin show the internal Iberian split seen in PSCAD?

usage: python iberia_eq\rms\twin_speeds.py sweep\cal_c10_g15_03.npz [--times 91.5 92 92.4 92.8 93 93.2 93.4 93.6 93.75]
Prints each unit's frequency (Hz) at the given real times (r = t - 12) and the spread of the conventional units G4..G8.
"""
import argparse
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("npz")
ap.add_argument("--times", type=float, nargs="+", default=[91.5, 92.0, 92.4, 92.8, 93.0, 93.2, 93.4, 93.6, 93.75]); a = ap.parse_args()
d = np.load(a.npz); t = d["t"]; w = d["w"] * 50; u = [s.split()[0] for s in d["units"]]
print("   r   " + " ".join(f"{n:>6s}" for n in u[:9]))
for x in a.times:
    i = min(np.searchsorted(t, x), len(t) - 1)
    print(f"{t[i] - 12:6.2f} " + " ".join(f"{v:6.2f}" for v in w[i, :9]) + f" | G4..G8 spread {np.ptp(w[i, 3:8]):.2f} Hz")
