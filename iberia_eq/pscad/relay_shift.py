r"""Shift of every plant's lagged relay voltage between the K records of two chains, to carry relay settings over (RUNLOG sec 194, claude-paper).
usage: relay_shift.py <base K record>=<build> <new K record>=<build> [r0 r1]    settings of the base: v102ge2 (Granada 1.0342 / 0.5 s, Badajoz 4a 1.0772 / 11 s)"""
import sys, numpy as np; from scipy.signal import lfilter; from legacy_out import load; import importlib.util, io, contextlib, re
W = "C:/PSCAD_work/claude-main"
def calls(b):
    bf = f"{W}/{b}/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    return [[q.strip() for q in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)], list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
def get(s):
    rec, b = s.split("="); cl, o = calls(b); t, c = load(f"{W}/v2_runs/{rec}", "v2"); r = np.asarray(t) - 12; al = .001 / .151; d = {}
    for n, a in zip(o, cl): v = np.asarray(c[n + ":VDF"], float)[:len(r)]; d[a[2]] = lfilter([al], [1, al - 1], v, zi=[v[0] * (1 - al)])[0]
    return r, d
(r, A), (q, B) = get(sys.argv[1]), get(sys.argv[2]); a, b = [float(x) for x in sys.argv[3:5]] or (51, 54.9)
for k in ("T_R1_Granada", "T_R2_Badajoz4a", "T_R3_Badajoz4b", "T_R4_Badajoz5b1", "T_R6_Sevilla", "T_R11_Cuenca"):
    m = lambda x, y: y[k][(x >= a) & (x < b)]; u, v = m(r, A), m(q, B); print(f"{k:16s} base mean {u.mean():.4f} max {u.max():.4f} | new mean {v.mean():.4f} max {v.max():.4f} | shift mean {v.mean()-u.mean():+.4f} max {v.max()-u.max():+.4f} | last 0.5 s {B[k][q>q[-1]-.5].mean()-A[k][r>r[-1]-.5].mean():+.4f}")
