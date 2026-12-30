r"""Scatter of the cold start: 400 kV voltages and exchange of stage A records against the first one (RUNLOG sec 206, claude-paper). usage: a_scatter.py <record folder> ..."""
import sys, numpy as np; from legacy_out import load
from concurrent.futures import ThreadPoolExecutor
def one(d):
    t, c = load(d, "v2"); t = np.asarray(t); X = [x for x in (1.8, 3, 4, 6, 8, 9.2, 11.5) if x < t[-1] - .15]; at = lambda y, x: float(np.mean(y[(t > x - .15) & (t < x + .15)])); o = {}
    for b in "SCE GRA BAD MAD N CAT CAR".split():
        if f"V_{b}[1]" in c: y = np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float)[:len(t)]**2 for i in (1, 2, 3))); o[b] = [at(y, x) for x in X]
    o["PFR"] = [at(np.asarray(c["PFR"], float)[:len(t)], x) for x in X]; return d.replace("\\", "/").rstrip("/").split("/")[-1], X, o
R = [one(d) for d in sys.argv[1:]]; r0 = R[0]; print(r0[0], {k: [round(x, 1) for x in v] for k, v in r0[2].items()})
for n, X, o in R[1:]: print(n, "minus", r0[0], "at t", X); [print("   %-4s" % k, " ".join("%+7.2f" % (x - y) for x, y in zip(o[k], r0[2][k]))) for k in o]
