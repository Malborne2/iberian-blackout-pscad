r"""Named-relay thresholds that make each Table 3-3 relay trip at its report time on a recorded stage-C trajectory (S31 sec 122).

usage: python iberia_eq\pscad\relay_report_thr.py <run> --work <build folder>
For each named RES relay (R2-R11): VMF = lag(VDF, Trel) from the record; the threshold is VMF just before the report time minus
0.0002 pu, raised above the highest VMF the relay saw for Tt1 before that (so it cannot trip earlier on the recorded path).
Prints the make_stagec key rvt=Sbase:pu,.. and the trip time it gives on the record (the real run's path differs once the first
relay moves, so these are starting values).
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", help="build folder (default <PSCAD work root>/<run without its stage suffix>)")
ap.add_argument("--prefix", help="S33 sec 10 (claude-mac): stage-B record (e.g. v26g0608b) whose VDF before r 76 initialises VMF; without it VMF starts at the first raw VDF sample of the stage-C record (r 76.05), a start-up transient the guard then treats as a level already seen")
A = ap.parse_args()
if not A.work:                                                   # sec 124: default build folder under the work root
    from legacy_out import WORK as _W; A.work = os.path.join(_W, re.sub(r"(c|c1|c2)$", "", A.run))
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.820, "R4_Badajoz5b1": 77.520, "R7_BadajozTS3": 78.360, "R5_Segovia": 77.940,
        "R8_Caceres": 78.410, "R6_Sevilla": 77.780, "R11_Cuenca": 78.951, "R10_Malaga": 78.846, "R9_Cadiz": 78.680}   # Table 3-3
bf = os.path.join(A.work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12; m = r >= 76.0; rr = r[m]; dt = rr[1] - rr[0]
keys = []
PB = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.prefix), "v2") if A.prefix else None
PMAP = {}                                                        # S34 sec 35 (claude-main): the prefix record is another build and PSCAD
if PB is not None:                                               # renumbers RES_Plant(n) per build: map prefix plants to this record's
    from scipy.optimize import linear_sum_assignment             # by state continuity at the snapshot (VDF, ID, IQ)
    pt_ = PB[0] - 12; r0_ = rr[0]
    up = sorted({k.split(":")[0] for k in PB[1] if k.startswith("RES_Plant(") and k.endswith(":VDF")})
    uc = sorted({k.split(":")[0] for k in c if k.startswith("RES_Plant(") and k.endswith(":VDF")})
    def st_(cc, tt, u, side):
        n_ = min(len(tt), *(len(cc[f"{u}:{q}"]) for q in ("VDF", "ID", "IQ")))
        w_ = (tt[:n_] >= r0_ - 0.05) & (tt[:n_] < r0_) if side < 0 else (tt[:n_] >= r0_) & (tt[:n_] < r0_ + 0.05)
        return np.array([np.mean(np.asarray(cc[f"{u}:{q}"][:n_])[w_]) for q in ("VDF", "ID", "IQ")])
    cost = np.array([[np.abs(st_(PB[1], pt_, a_, -1) - st_(c, r, b_, +1)).sum() for b_ in uc] for a_ in up])
    ri_, ci_ = linear_sum_assignment(cost); PMAP = {uc[j]: up[i_] for i_, j in zip(ri_, ci_)}
    print(f"prefix {A.prefix} mapped to this record by continuity: max state mismatch {cost[ri_, ci_].max():.4f}")
    for i_, j in zip(ri_, ci_):                                 # sec 152: per-plant mismatch, worst first
        if cost[i_, j] > 0.05: sys.exit(f"relay_report_thr: REFUSED: {up[i_]} -> {uc[j]} state jump {cost[i_, j]:.4f} > 0.05 at the stage-C restart (VDF/ID/IQ before {st_(PB[1], pt_, up[i_], -1).round(4)}, after {st_(c, r, uc[j], +1).round(4)}): the prefix stage was built with other values (S34 sec 152/153)")
        if cost[i_, j] > 0.02: print(f"  mapping {up[i_]} -> {uc[j]}: mismatch {cost[i_, j]:.4f} (VDF/ID/IQ before {st_(PB[1], pt_, up[i_], -1).round(4)}, after {st_(c, r, uc[j], +1).round(4)})")
for i, v in zip(order, cl):
    nm = v[2][2:]
    if nm not in REPT: continue
    Sb, vt1, tt1, trel = float(v[3]), float(v[14]), float(v[15]), float(v[28])
    vdf = c[i + ":VDF"][m]; vmf = np.zeros_like(vdf); vmf[0] = vdf[0]
    if A.prefix:                                                 # sec 10: VMF carried through the prefix's last 2 s (as the PSCAD filter is)
        pb = PB[1][PMAP.get(i, i) + ":VDF"]; pr = PB[0] - 12; jm = (pr >= rr[0] - 2.0) & (pr < rr[0]); x_ = pb[jm][0]
        for v_ in pb[jm][1:]: x_ = x_ + (v_ - x_) * dt / max(trel, dt)
        vmf[0] = x_ + (vdf[0] - x_) * dt / max(trel, dt)
    for k in range(1, len(vdf)): vmf[k] = vmf[k - 1] + (vdf[k] - vmf[k - 1]) * dt / max(trel, dt)
    kr = int(np.searchsorted(rr, REPT[nm] - tt1)); thr = vmf[kr] - 0.0002
    # highest level held for tt1 before: running min over tt1 windows
    n = max(1, int(round(tt1 / dt))); held = max((vmf[k:k + n].min() for k in range(0, max(0, kr - n))), default=-1)  # S34 sec 152: only windows ending before the target window (the first relay, R2, had its own target window counted as 'earlier', which pushed it onto the path after its own forced trip)
    thr = max(thr, held + 0.0002)
    tm = 0.0; trip = None
    for k in range(len(vmf)):
        tm = tm + dt if vmf[k] > thr else 0.0
        if tm >= tt1: trip = rr[k]; break
    keys.append(f"{Sb:g}:{thr:.4f}")
    print(f"{nm:14s} Sb {Sb:7.2f} Vt1 {vt1:.4f} -> {thr:.4f} ({(thr - vt1) * 400:+.1f} kV); trip on record {trip if trip else '-'} (report {REPT[nm]}, was {next((rr[k] for k in range(len(vmf)) if False), '')})")
print("rvt=" + ",".join(keys))
