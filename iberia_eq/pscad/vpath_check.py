r"""Can each named relay trip at its report time on a given voltage path? (RUNLOG S32 sec 14, agent claude-mac)

usage: python iberia_eq/pscad/vpath_check.py <dump.npz> [<dump.npz> ...] [--rec]
Input: fullnet_swing.py dumps (FULLNET_DUMP=<prefix> ... -> <prefix>_<variant>.npz: t, mod_<bus>, rec_<bus> in kV).
A relay with threshold Vt and delay Tt trips at its Table 3-3 time t_rep only if its bus voltage is at Vt around t_rep and
has not stayed above Vt for Tt earlier. On a bus-voltage path the best achievable margin is
    m = V(t_rep) - max V(t) over [76.2, t_rep - Tt]     (> 0: a threshold exists; < 0: the path rises too early)
Bus = the relay's 400 kV bus (Badajoz relays BAD-TS, Sevilla / Cadiz WAN-TS, Caceres CAC, Segovia CYL, Malaga GRA, Cuenca VAL);
Tt = 0.15 s (Trel) for all. Also prints the 400 kV maximum over the Spanish buses vs Fig 3-7a (Vmax_400kV, digitised).
--rec: use the recorded (PSCAD) path stored in the dump instead of the model path.
"""
import argparse, csv, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REL = [("R2 4a", "BAD-TS", 76.443), ("R3 4b", "BAD-TS", 76.82), ("R4 5b1", "BAD-TS", 77.52), ("R6 Sevilla", "WAN-TS", 77.78),
       ("R5 Segovia", "CYL", 77.94), ("R7 BadTS3", "BAD-TS", 78.36), ("R8 Caceres", "CAC", 78.41), ("R9 Cadiz", "WAN-TS", 78.68),
       ("R10 Malaga", "GRA", 78.846), ("R11 Cuenca", "VAL", 78.951)]
ES = ["WAN", "WAN-TS", "BAD", "BAD-TS", "CAC", "SCE", "GRA", "MAD", "CYL", "NW", "N", "ARA", "CAT", "CAT-S", "VAL", "SE"]
ap = argparse.ArgumentParser(); ap.add_argument("dumps", nargs="+"); ap.add_argument("--rec", action="store_true"); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7a.csv"), encoding="utf-8")))
RT = np.array([float(x["t_sim_s"]) for x in rows]); RV = np.array([float(x["Vmax_400kV"]) if x["Vmax_400kV"] else np.nan for x in rows])
for f in A.dumps:
    d = np.load(f); t = d["t"]; pre = "rec_" if A.rec else "mod_"
    V = {b: d[pre + b] for b in ES if pre + b in d.files}
    print(f"\n{os.path.basename(f)} ({'recorded' if A.rec else 'model'} path)")
    vmax = np.max(np.array([V[b] for b in V]), axis=0)
    print("  400 kV max model / Fig 3-7a at r " + "  ".join(f"{x:g}: {np.interp(x, t, vmax):.0f}/{np.interp(x, RT, RV):.0f}" for x in (76.5, 77, 77.5, 78, 78.5, 79, 79.5) if x <= t[-1]))
    tot = 0.0
    for nm, b, tr in REL:
        if b not in V or tr > t[-1]: continue
        m = (t >= 76.2) & (t <= tr - 0.15)
        vr = float(np.interp(tr, t, V[b])); vp = float(V[b][m].max()) if m.any() else np.nan; mg = vr - vp; tot += min(0.0, mg)
        print(f"  {nm:11s} {b:6s} V(t_rep {tr:6.2f}) {vr:6.1f} kV, earlier max {vp:6.1f} -> margin {mg:+5.1f} kV {'OK' if mg > 0 else 'TOO EARLY'}")
    print(f"  sum of negative margins {tot:+.1f} kV (0 = every relay can trip at its report time)")
