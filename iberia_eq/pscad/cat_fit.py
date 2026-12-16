r"""Score offline dumps against [FR] Fig 3-14 (Santa Llogaia 400 kV ~ model bus CAT) and the Madrid minimum (RUNLOG S34c sec 107).
usage: python iberia_eq/pscad/cat_fit.py <dump prefix>   -> one line per variant: CAT kV at r 78.5/79/79.5/80.5/81 (report
404.8/398.7/385.8/361.7/356.3), CAT min, MAD min, and the RMS CAT error over those points.
"""
import glob, os, sys
import numpy as np
REP = {78.5: 404.8, 79.0: 398.7, 79.5: 385.8, 80.5: 361.7, 81.0: 356.3}
print("variant      " + " ".join(f"{k:>6.1f}" for k in REP) + "  CATmin  MADmin  rmsCAT")
for f in sorted(glob.glob(sys.argv[1] + "_*.npz")):
    d = np.load(f); r = d["t"] - 12.0 if d["t"].max() > 85 else d["t"]
    kv = lambda k: d[k] * (400.0 if d[k].max() < 3 else 1.0)
    cat, mad = kv("mod_CAT"), kv("mod_MAD"); m = (r > 79.0) & (r < 81.6)
    pts = [float(np.interp(x, r, cat)) for x in REP]
    rms = np.sqrt(np.mean((np.array(pts) - np.array(list(REP.values()))) ** 2))
    print(f"{os.path.basename(f)[len(os.path.basename(sys.argv[1])) + 1:-4]:12s} " + " ".join(f"{p:6.1f}" for p in pts)
          + f"  {cat[m].min():6.1f}  {mad[m].min():6.1f}  {rms:6.1f}")
