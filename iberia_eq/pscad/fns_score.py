r"""Validation score of fullnet_swing.py replays against their own PSCAD record (RUNLOG S34 sec 2, agent claude-main).

usage: FULLNET_DUMP=dumps/<tag> python iberia_eq\pscad\fullnet_swing.py <run> ... --var ...   (writes dumps/<tag>_<variant>.npz)
       python iberia_eq\pscad\fns_score.py dumps/<tag> [--win 79.6 81.0 81.0 82.0]
Per variant and window: RMS error replay - record of
  w   unit speeds G1, G2, G3, CEW [Hz]          V   |V| of the 18 dumped 400 kV buses [kV]
  res RES P total [MW]                          pe  Iberian SyncUnit P total [MW]
A replay is a valid lever-screening model of a run only when its base (no lever) reproduces that run: compare against the
v18 validation level (RUNLOG S31 sec 120).
"""
import argparse, glob, os
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--win", nargs="+", type=float, default=[79.6, 80.5, 80.5, 81.0, 81.0, 82.0])
A = ap.parse_args()
W = list(zip(A.win[0::2], A.win[1::2]))
print(f"{'variant':12s} " + "  ".join(f"[{a:.1f}-{b:.1f}]  w Hz   V kV  res MW   pe MW" for a, b in W))
for f in sorted(glob.glob(A.tag + "_*.npz")):
    d = np.load(f); t = d["t"]; nm = os.path.basename(f)[len(os.path.basename(A.tag)) + 1:-4]
    us = [k[7:] for k in d.files if k.startswith("mod_uw_") and k[7:] in ("G1", "G2", "G3", "CEW")]
    bs = [k[4:] for k in d.files if k.startswith("rec_") and ("mod_" + k[4:]) in d.files and k[4:] not in ("f", "f_t")]
    row = []
    for a, b in W:
        m = (t >= a) & (t < b)
        if not m.any(): row.append("   (no data)                       "); continue
        ew = np.sqrt(np.nanmean([np.nanmean((d["mod_uw_" + u][m] - d["mod_urw_" + u][m]) ** 2) for u in us]))
        ev = np.sqrt(np.nanmean([np.nanmean((d["mod_" + x][m] - d["rec_" + x][m]) ** 2) for x in bs]))
        er = np.sqrt(np.nanmean((d["mod_resP"][m] - d["mod_recResP"][m]) ** 2)); ep = np.sqrt(np.nanmean((d["mod_sumPe"][m] - d["mod_recSumPe"][m]) ** 2))
        row.append(f"            {ew:6.3f} {ev:6.1f} {er:7.0f} {ep:7.0f}")
    print(f"{nm:12s} " + "  ".join(row))
