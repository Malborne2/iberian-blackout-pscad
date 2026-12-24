r"""Reactive power absorbed by the P2 automatic reactors (patch_auto_shunt.py), recomputed from a run's record (RUNLOG S36 sec 31).

usage: python iberia_eq\pscad\auto_shunt_mvar.py <run> <build> [--csv out.csv] [--every 0.1]
Reads the AR / AV1 / AV2 / CV values of every v2:varrlc0 load branch from <build>\v2.pscx and the zone voltages V_<bus> of <run>;
VF = 40 ms mean of the 400 kV magnitude (the branch uses the meter's 20 ms + 20 ms filtered value). Per bus:
  Q = AR x min(1, max(0, (VF - AV1) / (AV2 - AV1))) x VF^2   [Mvar, VF in pu of 400 kV]
Prints the total and the largest buses at --every s steps from r 76; --csv writes r and every bus.
"""
import argparse, csv, os, re, sys
import numpy as np
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("build"); ap.add_argument("--csv"); ap.add_argument("--every", type=float, default=0.5); ap.add_argument("--hvdc", action="store_true", help="P6a (patch_hvdc_q): HQ / HV1 / HV2 instead of AR / AV1 / AV2")
ap.add_argument("--statcom", action="store_true", help="P4b (patch_statcom): SQ / SV1 / SV2, Q ~ VF"); A = ap.parse_args()
KR, K1, K2 = ("HQ", "HV1", "HV2") if A.hvdc else ("SQ", "SV1", "SV2") if A.statcom else ("AR", "AV1", "AV2")
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
root = ET.parse(os.path.join(W, A.build, "v2.pscx")).getroot(); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
pv = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}
B = []
for u in sch.findall("User"):
    if u.get("defn") != "v2:varrlc0": continue
    q = pv(u)
    if float(q.get(KR, "0") or 0) > 0: B.append((re.sub(r"^LLoad_", "", q["L"]), q["CV"][3:], float(q[KR]), float(q[K1]), float(q[K2])))
if not B: sys.exit(f"no {KR} > 0 in this build")
t, c = load(os.path.join(RUNS, A.run), "v2"); r = t - 12; n = max(1, int(0.04 / (t[1] - t[0])))
Q = {}
for b, m, ar, v1, v2 in B:
    vf = np.convolve(np.sqrt(sum(c[f"V_{m}[{i}]"] ** 2 for i in (1, 2, 3))), np.ones(n) / n, "same") / 400.0
    Q[b] = ar * np.clip((vf - v1) / (v2 - v1), 0.0, 1.0) * (vf if A.statcom else vf ** 2)
tot = sum(Q.values()); T = np.arange(76.0, r[-1], A.every)
print(f"{A.run}: {len(B)} reactor buses, rating {sum(x[2] for x in B):.0f} Mvar; absorbed Mvar from r 76")
for x in T:
    i = np.argmin(abs(r - x)); top = sorted(((v[i], b) for b, v in Q.items()), reverse=True)[:3]
    print(f"  r {x:5.1f}  total {tot[i]:7.0f}   " + "  ".join(f"{b} {v:5.0f}" for v, b in top))
if A.csv:
    k = r >= 76.0; ks = sorted(Q)
    with open(A.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["r", "total"] + ks)
        for i in np.where(k)[0][:: max(1, int(0.01 / (t[1] - t[0])))]: w.writerow([f"{r[i]:.3f}", f"{tot[i]:.1f}"] + [f"{Q[b][i]:.1f}" for b in ks])
    print("csv", A.csv)
