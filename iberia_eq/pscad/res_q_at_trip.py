r"""Q / P of each named RES plant just before its trip, model vs [FR] sec 3.2.1.3 (RUNLOG S34 sec 18, agent claude-main).

usage: python iberia_eq/pscad/res_q_at_trip.py <stage-C run> --work <its build folder> [--prefix <B2 run>]
Converter-side P / Q from the dq channels (pu on Sbase): P = VD ID + VQ IQ, Q = VQ ID - VD IQ (sign: + = generating), taken 0.2 s before
the plant's TRIP flag (or at r 76.2 if it never trips). Each record is read with its own build's RES_Plant map (relay_report_thr.py).
[FR] values (MW / Mvar absorption lost): sec 3.2.1.3.1-3.2.1.3.13.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
# [FR] sec 3.2.1.3: event, MW, Mvar absorbed (lost). R5 Segovia = events 5a1 + 5a3 (both TS 1 Segovia).
FR = {"R1_Granada": ("3", 355.0, 165.0), "R2_Badajoz4a": ("4a", 582.0, 165.0), "R3_Badajoz4b": ("4b", 145.0, 37.0),
      "R4_Badajoz5b1": ("5b1", 118.0, 22.0), "R5_Segovia": ("5a1+5a3", 116.9, 38.8), "R6_Sevilla": ("5a2", 550.0, 195.0),
      "R7_BadajozTS3": ("5b4", 71.9, 16.0), "R8_Caceres": ("5b3", 37.5, 7.0)}
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", required=True); A = ap.parse_args()
bf = os.path.join(A.work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
t, c = load(os.path.join(RUNS, A.run), "v2"); r = t - 12
print(f"{'plant':16s} {'Sb':>7s} {'Kpf':>6s} | {'model P MW':>10s} {'Q Mvar':>7s} {'Q/P':>6s} @ r    | [FR] ev  MW    Mvar  Q/P")
tp = tq = fp = fq = 0.0
for i, v in zip(order, cl):
    nm = v[2][2:]
    if nm not in FR: continue
    sb, kpf = float(v[3]), float(v[10])
    n = min(len(r), *(len(c[f"{i}:{q}"]) for q in ("VD", "VQ", "ID", "IQ", "TRIP")))
    tr = np.asarray(c[f"{i}:TRIP"][:n]); k = np.argmax(tr > 0.5) if (tr > 0.5).any() else int(np.searchsorted(r[:n], 76.4))
    m = (r[:n] > r[k] - 0.4) & (r[:n] < r[k] - 0.2)
    vd, vq, id_, iq = (np.mean(np.asarray(c[f"{i}:{q}"][:n])[m]) for q in ("VD", "VQ", "ID", "IQ"))
    p, q = (vd * id_ + vq * iq) * sb, (vq * id_ - vd * iq) * sb
    ev, fmw, fmv = FR[nm]; tp += p; tq += q; fp += fmw; fq += fmv
    print(f"{nm:16s} {sb:7.2f} {kpf:6.3f} | {p:10.0f} {q:7.0f} {q / p if p else float('nan'):6.3f} @ {r[k]:5.2f} | {ev:7s} {fmw:5.0f} {fmv:6.1f} {-fmv / fmw:6.3f}")
print(f"{'sum':16s} {'':7s} {'':6s} | {tp:10.0f} {tq:7.0f} {tq / tp:6.3f}         | {'':7s} {fp:5.0f} {fq:6.1f} {-fq / fp:6.3f}")
