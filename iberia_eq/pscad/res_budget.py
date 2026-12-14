r"""RES generation lost since r 76.2 in PSCAD stage-C runs against the report's accumulated imbalance (S31 sec 122).

usage: python iberia_eq\pscad\res_budget.py <run> [<run> ...] --work-of <run>=<build folder> ...
RES_Plant output P = (VD ID + VQ IQ) x Sbase (plant identity by CALL order, slip_centre_op.resmap with RESMAP_CALLS) summed;
report: data/targets_fig3-7a.csv cum_imbalance_MW (Fig 3-7a; its value at r 76.2 subtracted). Printed every 0.5 s.
"""
import argparse, csv, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, WORK
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7a.csv"), encoding="utf-8")))
cols = list(rows[0].keys()); tk = "r_s" if "r_s" in cols else cols[0]
RT = np.array([float(x[tk]) for x in rows]); RI = np.array([float(x["cum_imbalance_MW"]) if x["cum_imbalance_MW"] else np.nan for x in rows])
TS = np.arange(76.5, 82.51, 0.5)                                 # S34c sec 60: to r 82.5 (Fig 3-7b reference)
print(f"report column '{tk}' range {RT.min():.1f}-{RT.max():.1f}")
rep0 = np.interp(76.2, RT, RI)
print("r      | report " + " ".join(f"{a:>10s}" for a in A.runs))
res = {}
for run in A.runs:
    work = os.path.join(WORK, re.sub(r"c$", "", run), "v2.gf81_x86")
    mp = open(os.path.join(work, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(work, "Main.f"), encoding="latin-1").read())
    sb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - 12
    P = sum((c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * s for i, s in zip(order, sb))
    P = np.convolve(P, np.ones(20) / 20, mode="same"); p0 = np.interp(76.2, r, P)
    res[run] = [p0 - np.interp(x, r, P) for x in TS]
for j, x in enumerate(TS):
    print(f"{x:6.2f} | {np.interp(x, RT, RI) - rep0:6.0f} " + " ".join(f"{res[a][j]:10.0f}" for a in A.runs))
