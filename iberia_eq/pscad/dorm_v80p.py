r"""Dormancy check before v80kgCp (paper 2026-12-27): every changed relay is dormant in the B2 record v80kgb before r 76: its timer cannot complete.
Criterion (paper 2026-12-28): the longest continuous time of VDF (20 ms mean) above the new threshold is under half the new delay, and VDF is not above it
in the last 0.5 s before r 76. The relay (XONDLAY, no hysteresis) resets when the voltage drops. Exit 1 if a plant fails, so the queued job does not start."""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
BUILD = sys.argv[1] if len(sys.argv) > 1 else "v80kg"                 # 2026-12-29: also v97kg (usage: dorm_v80p.py [build])
W = r"C:\PSCAD_work\claude-main"; B = W + "\\" + BUILD + r"\v2.gf81_x86" + "\\"
NEW = {161.11: (1.0976, 0.20), 130.0: (1.0376, 1.30), 170.0: (1.0868, 2.05), 588.89: (1.0907, 1.20)}   # Vt1 [pu], Tt1 [s]
if len(sys.argv) > 2:                                           # 2026-12-29: <built case>: Vt1 / Tt1 of the nine named plants as built (emergent trips)
    NEW = {}
    for u_ in re.findall(r"<User[^>]*>.*?</User>", open(sys.argv[2] + r"\v2.pscx", encoding="utf-8").read(), flags=re.S):
        if ":RES_Plant" not in u_: continue
        p_ = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', u_)); S_ = round(float(p_["Sbase"]), 2)
        if S_ in (161.11, 131.11, 611.11, 130.0, 120.0, 87.22, 170.0, 171.11, 588.89): NEW[S_] = (float(p_["Vt1"]), float(p_["Tt1"]))
    assert len(NEW) == 9, f"{len(NEW)} of 9 named plants in {sys.argv[2]}"
t, c = load(W + "\\v2_runs\\" + BUILD + "b", "v2"); r = t - 12
fs = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); mp = open(B + "v2.map", encoding="latin-1").read()
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp))); assert len(cl) == len(od)
m = r < 76.0; n = max(1, int(round(0.02 / (t[1] - t[0])))); bad = []; seen = 0
for p, u in zip(cl, od):
    S = float(p[3])
    for s, (th, tt) in NEW.items():
        if abs(S - s) < 0.01:
            v = np.convolve(np.asarray(c[u + ":VDF"], float), np.ones(n) / n, "same")[m][n:-n]; rr = r[m][n:-n]; seen += 1
            a = v > th; d = np.diff(np.r_[0, a.astype(int), 0]); i0 = np.where(d == 1)[0]; i1 = np.where(d == -1)[0]
            longest = max((i1 - i0) * (t[1] - t[0]), default=0.0); last = rr[i1[-1] - 1] if len(i1) else None
            ok = longest < tt / 2 and (last is None or last < 76.0 - 0.5)
            print(f"plant {S:7.2f}: max {v.max():.4f} pu over r {rr[0]:.1f}-76, new threshold {th}, delay {tt:.2f} s, longest above {longest:.3f} s, "
                  f"last above {'never' if last is None else f'r {last:.3f}'}  {'ok' if ok else 'FAIL'}")
            if not ok: bad.append(S)
assert seen == len(NEW), f"{seen} of {len(NEW)} plants found"
print("DORMANCY FAIL " + str(bad) if bad else "dormancy check PASS"); sys.exit(1 if bad else 0)
