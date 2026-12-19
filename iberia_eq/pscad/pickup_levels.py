r"""Overvoltage pickup levels on a recorded path: how high each plant / zone voltage has been by given times (RUNLOG S34 sec 207).
A relay with hysteresis trips at first pickup + delay, so a level between 'max to r 77.3' (the peak after event 4a) and 'max to r 78' picks up in the second rise.
usage: python iberia_eq\pscad\pickup_levels.py <run> --prefix <B2 run> [--names R10_Malaga,A2_BAD]   (plants: 0.04 s lag; zones: no lag, as their stage 3)"""
import argparse, os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--prefix", required=True)
ap.add_argument("--names", default="R4_Badajoz5b1,R6_Sevilla,R5_Segovia,R7_BadajozTS3,R8_Caceres,R9_Cadiz,R10_Malaga,R11_Cuenca,A2_BAD,A3_CAC,A4_SCE,A8_PTS,A1_WAN"); A = ap.parse_args()
def inst(run):
    bf = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    return {v.split(",")[2].strip()[2:]: (i, v.split(",")) for i, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S))}
rd = lambda n: load(os.path.join(os.environ["PSCAD_RUNS"], n), "v2"); (t, c), (tp, cp) = rd(A.run), rd(A.prefix); r, rp = t - 12, tp - 12; I, P = inst(A.run), inst(A.prefix)
C = (76.0, 76.4, 76.7, 77.0, 77.3, 77.5, 77.7, 77.8, 77.9, 78.0, 78.2, 78.5); print(f"{'':14s} {'set':>6s} {'delay':>5s} pickup | highest level [kV] reached by r " + " ".join(f"{q:6.1f}" for q in C))
for n in A.names.split(","):
    i, v = I[n]; m = (rp > 70) & (rp < r[0]); x = np.r_[rp[m], r]; a = np.r_[cp[P[n][0] + ":VDF"][m], c[i + ":VDF"]] * 400; z3 = n[0] == "A"
    if not z3:
        f = np.empty_like(a); f[0] = a[0]
        for j in range(1, len(a)): f[j] = f[j - 1] + (a[j] - f[j - 1]) * 0.025
        a = f
    M = np.maximum.accumulate(a); th, dl = float(v[18 if z3 else 14]) * 400, float(v[19 if z3 else 15]); q = np.flatnonzero(M > th); print(f"{n:14s} {th:6.1f} {dl:5.2f} {x[q[0]] if len(q) else np.nan:6.2f} |{'':33s}" + " ".join(f"{M[np.searchsorted(x, w) - 1]:6.1f}" for w in C))
