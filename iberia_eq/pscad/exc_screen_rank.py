r"""Rank an exc=1 lever screen (RUNLOG S34c sec 77, agent claude-main): per variant, the Madrid minimum and its shift vs the group's
own replay, Iberian f<49.5 / 49 shift, and the relay-safety check: max |dV| (model variant - replay) on the over-voltage relay
buses BAD / CAC / SE / GRA / SCE before r --tpre (a PSCAD lever that raises these voltages pre-cascade trips the RES relays earlier,
which the open-loop replay cannot show: v36gqpc, Malaga 77.59 instead of 78.85). Total score: fns_fidelity.py.

usage: python iberia_eq/pscad/exc_screen_rank.py dumps/s34xs_<run> [--tpre 79.3]
"""
import argparse, glob, os
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("pre"); ap.add_argument("--tpre", type=float, default=79.3); A = ap.parse_args()
def cross(t, f, x):
    j = np.flatnonzero((f < x) & (t > 79.0)); return t[j[0]] if len(j) else np.nan
print(f"{'variant':22s} {'MADmin':>7s} {'dMin':>6s} {'dtMin':>6s} {'df49.5':>7s} {'df49':>6s} {'pre-dV max kV':>13s}")
for b in sorted(glob.glob(A.pre + "_g*_base.npz")):
    B = np.load(b); t = B["t"]; m = (t > 79.5) & (t < 81.6)
    for f in sorted(glob.glob(b.replace("_base.npz", "_*.npz"))):
        if f == b: continue
        V = np.load(f); jb, jv = np.argmin(np.where(m, B["mod_MAD"], 1e9)), np.argmin(np.where(m, V["mod_MAD"], 1e9))
        pre = t < A.tpre; dv = max(float(np.max(np.abs(V["mod_" + x][pre] - B["mod_" + x][pre]))) for x in ("BAD", "CAC", "SE", "GRA", "SCE"))
        print(f"{os.path.basename(f)[:-4].split('_', 3)[-1]:22s} {V['mod_MAD'][jv]:7.1f} {V['mod_MAD'][jv] - B['mod_MAD'][jb]:+6.1f} {t[jv] - t[jb]:+6.2f} "
              f"{cross(t, V['mod_fIb'], 49.5) - cross(t, B['mod_fIb'], 49.5):+7.2f} {cross(t, V['mod_fIb'], 49.0) - cross(t, B['mod_fIb'], 49.0):+6.2f} {dv:13.1f}")
