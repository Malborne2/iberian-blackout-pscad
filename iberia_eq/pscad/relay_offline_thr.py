r"""Named-relay thresholds from an offline closed-loop path (RUNLOG S32 sec 15, agent claude-mac).

usage: python iberia_eq/pscad/relay_offline_thr.py <run> <dump.npz> [--work <build folder>] [--eps 0.0002]
relay_report_thr.py (S31 sec 122) sets each threshold on the recorded path; once the first relay moves, the path changes and
the relays bunch again (cmD6: all ten within 0.75 s vs 2.5 s in Table 3-3). Here the path is the fullnet_swing.py run with
rshift=1 (every named plant retimed to its report time, FULLNET_DUMP): the voltages the grid would have if the cascade
followed Table 3-3. Plant VDF on that path = model 400 kV bus voltage / 400 + the plant's recorded VDF - bus offset (taken at
the record time the retimed plant is replayed from, so its own pre-trip state is kept). VMF = lag(VDF, Trel); threshold =
VMF at t_rep - Tt1 minus --eps, raised above the highest level held for Tt1 before (as relay_report_thr.py).
Prints the make_stagec key rvt=Sbase:pu,.. and, per relay, the trip time it gives on the offline path.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("dump"); ap.add_argument("--work"); ap.add_argument("--eps", type=float, default=0.0002)
ap.add_argument("--delay", type=float, help="kV: delay design (sec 17): threshold = min VMF over [t_rep - --win, t_rep] - this margin, "
                "Tt1 = t_rep - pick-up time (start of the last run above the threshold); prints rvt= and rtt=")
ap.add_argument("--win", type=float, default=0.6)
A = ap.parse_args()
from legacy_out import WORK as _W
A.work = A.work or os.path.join(_W, re.sub(r"(c|c1|c2)$", "", A.run))
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.820, "R4_Badajoz5b1": 77.520, "R7_BadajozTS3": 78.360, "R5_Segovia": 77.940,
        "R8_Caceres": 78.410, "R6_Sevilla": 77.780, "R11_Cuenca": 78.951, "R10_Malaga": 78.846, "R9_Cadiz": 78.680}   # Table 3-3
BUS = {"R2_Badajoz4a": "BAD-TS", "R3_Badajoz4b": "BAD-TS", "R4_Badajoz5b1": "BAD-TS", "R7_BadajozTS3": "BAD-TS", "R6_Sevilla": "WAN-TS",
       "R9_Cadiz": "WAN-TS", "R8_Caceres": "CAC", "R5_Segovia": "CYL", "R10_Malaga": "GRA", "R11_Cuenca": "VAL"}   # as vpath_check.py
bf = os.path.join(A.work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
rec = os.environ.get("PSCAD_RECORDS")
t, c = load(os.path.join(rec, A.run) if rec else os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12
d = np.load(A.dump); td = d["t"]
keys = []
for i, v in zip(order, cl):
    nm = v[2][2:]
    if nm not in REPT: continue
    Sb, vt1, tt1, trel = float(v[3]), float(v[14]), float(v[15]), float(v[28])
    tr = REPT[nm]; b = BUS[nm]
    trec = r[np.argmax(c[f"T_{nm}"] > 0.5)] if (c[f"T_{nm}"] > 0.5).any() else None
    sh = (trec - tr) if trec is not None else 0.0
    m = (td >= td[0]) & (td <= tr + 0.05); tt = td[m]; dt = tt[1] - tt[0]
    off = np.interp(tt + sh, r, c[i + ":VDF"]) - np.interp(tt + sh, td, d["rec_" + b], left=np.nan) / 400.0
    if np.isnan(off).any():                                     # replay time before the dump window: offset from the record bus
        off = np.where(np.isnan(off), off[~np.isnan(off)][0], off)   # (the offset is near constant before the trip)
    vdf = d["mod_" + b][m] / 400.0 + off; vmf = np.zeros_like(vdf); vmf[0] = vdf[0]
    for k in range(1, len(vdf)): vmf[k] = vmf[k - 1] + (vdf[k] - vmf[k - 1]) * dt / max(trel, dt)
    if A.delay is not None:                                      # sec 17: delay design, robust to a few kV of path error
        k1 = int(np.searchsorted(tt, tr)); k0 = int(np.searchsorted(tt, max(tt[0], tr - A.win)))
        thr = float(vmf[k0:k1 + 1].min()) - A.delay / 400.0; kc = k1
        while kc > 0 and vmf[kc - 1] > thr: kc -= 1
        tpu = tt[kc]; ttn = max(0.1, tr - tpu)
        run = 0.0; early = 0.0                                   # longest earlier run above thr (must stay < Tt1)
        for k in range(kc - 1):
            run = run + dt if vmf[k] > thr else 0.0; early = max(early, run)
        keys.append((f"{Sb:g}:{thr:.4f}", f"{Sb:g}:{ttn:.2f}"))
        print(f"{nm:14s} Vt1 {vt1:.4f} -> {thr:.4f} ({(thr - vt1) * 400:+5.1f} kV), Tt1 {tt1:.2f} -> {ttn:.2f} (pick-up {tpu:.2f}, report {tr}); "
              f"longest earlier run above {early:.2f} s{'  ** too long' if early >= ttn else ''}; record trip {trec if trec is None else round(trec, 2)}")
        continue
    kr = int(np.searchsorted(tt, tr - tt1)); thr = vmf[kr] - A.eps
    n = max(1, int(round(tt1 / dt))); held = max((vmf[k:k + n].min() for k in range(0, max(1, kr - n))), default=-1)
    thr = max(thr, held + A.eps); tm = 0.0; trip = None
    for k in range(len(vmf)):
        tm = tm + dt if vmf[k] > thr else 0.0
        if tm >= tt1: trip = tt[k]; break
    keys.append(f"{Sb:g}:{thr:.4f}")
    print(f"{nm:14s} Sb {Sb:7.2f} Tt1 {tt1:.2f} Vt1 {vt1:.4f} -> {thr:.4f} ({(thr - vt1) * 400:+5.1f} kV); record trip {trec if trec is None else round(trec, 2)}, "
          f"offline-path trip {trip if trip is None else round(trip, 2)} (report {tr}); margin above earlier held max {(vmf[kr] - held) * 400:+.1f} kV")
if A.delay is not None: print("rvt=" + ",".join(k[0] for k in keys) + " rtt=" + ",".join(k[1] for k in keys))
else: print("rvt=" + ",".join(keys))
