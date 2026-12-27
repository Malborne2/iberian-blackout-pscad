r"""Dormancy check before v80kgCp (paper 2026-12-27): in the B2 record v80kgb no changed relay's voltage (VDF, 20 ms mean) is above its new threshold before r 76.
Exit 1 if one is, so the queued job does not start."""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
W = r"C:\PSCAD_work\claude-main"; B = W + r"\v80kg\v2.gf81_x86" + "\\"
NEW = {161.11: 1.0976, 130.0: 1.0376, 170.0: 1.0868, 588.89: 1.0907}
t, c = load(W + r"\v2_runs\v80kgb", "v2"); r = t - 12
fs = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); mp = open(B + "v2.map", encoding="latin-1").read()
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp))); assert len(cl) == len(od)
m = r < 76.0; n = max(1, int(round(0.02 / (t[1] - t[0])))); bad = []; seen = 0
for p, u in zip(cl, od):
    S = float(p[3])
    for s, th in NEW.items():
        if abs(S - s) < 0.01:
            v = np.convolve(np.asarray(c[u + ":VDF"], float), np.ones(n) / n, "same")[m][n:-n]; seen += 1
            print(f"plant {S:7.2f}: max {v.max():.4f} pu over r {r[m][0]:.1f}-76, new threshold {th}  {'ABOVE' if v.max() > th else 'ok'}")
            if v.max() > th: bad.append(S)
assert seen == len(NEW), f"{seen} of {len(NEW)} plants found"
print("DORMANCY FAIL " + str(bad) if bad else "dormancy check PASS"); sys.exit(1 if bad else 0)
