r"""Where a fullnet_swing replay drifts from its PSCAD record, term by term (RUNLOG S34 sec 3, agent claude-main).

usage: python iberia_eq\pscad\fns_diag.py dumps/<tag>_<variant>.npz [--at 79.8 80 80.2 80.4 80.6 80.8 81 81.2]
Replay - record of: Iberian median speed [mHz], CE speed [mHz], Iberian SyncUnit electrical P (sumPe) and mechanical P (sumPm)
[MW], RES P [MW], AC tie export model vs recorded PFR [MW], bus |V| CAT / CAT-S / N / ARA / MAD [kV], border angle MAD - CEW [deg].
The machine accelerating power is sumPm - sumPe: a replay that falls faster than PSCAD has a larger Pe - Pm, and this shows which
network term (tie, RES, voltages -> loads) carries it.
"""
import argparse
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("--at", nargs="+", type=float, default=[79.8, 80.0, 80.2, 80.4, 80.6, 80.8, 81.0, 81.2])
A = ap.parse_args(); d = np.load(A.npz); t = d["t"]
g = lambda k, x: float(np.interp(x, t, d[k])) if k in d.files else np.nan
print("   r   | fIb mHz | fCE mHz |  Pe MW   Pm MW  Pm-Pe rec | RES MW |  tie AC mod / rec  | V kV CAT CAT-S N ARA MAD (mod-rec) | angle MAD-CEW mod / rec")
for x in A.at:
    pe, pr = g("mod_sumPe", x), g("mod_recSumPe", x); pm = g("mod_sumPm", x)
    print(f" {x:6.2f} | {1000 * (g('mod_fIb', x) - g('mod_recFIb', x)):+7.0f} | {1000 * (g('mod_fCE', x) - g('mod_recFCE', x)):+7.0f} | "
          f"{pe - pr:+6.0f} {pm - pr:+7.0f} {pm - pe:+7.0f} | {g('mod_resP', x) - g('mod_recResP', x):+6.0f} | {g('mod_tieAC', x):7.0f} / {g('mod_recPfr', x):7.0f} | "
          + " ".join(f"{g('mod_' + b, x) - g('rec_' + b, x):+4.0f}" for b in ("CAT", "CAT-S", "N", "ARA", "MAD"))
          + f" | {g('mod_amc', x):+6.0f} / {g('mod_recAmc', x):+6.0f}")
