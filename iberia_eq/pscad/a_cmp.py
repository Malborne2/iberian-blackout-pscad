r"""Stage A records of two chains side by side, matched without unit numbers: Carmona, exchange, and per-unit Q / field reference sorted by value (RUNLOG sec 206, claude-paper). usage: a_cmp.py <run> <run> ..."""
import sys, numpy as np; from legacy_out import load
from concurrent.futures import ThreadPoolExecutor as T
def one(n):
    t, c = load("C:/PSCAD_work/claude-main/v2_runs/" + n, "v2"); t = np.asarray(t); L = len(t); o = {}
    at = lambda y, x: float(np.mean(np.asarray(y, float)[:L][(t > x - .15) & (t < x + .15)]))
    X = (1, 2, 3, 4, 6, 8, 10, 11.8); v = np.sqrt(sum(np.asarray(c[f"V_CAR[{i}]"], float)[:L]**2 for i in (1, 2, 3))) if "V_CAR[1]" in c else None; s = np.sqrt(sum(np.asarray(c[f"V_SCE[{i}]"], float)[:L]**2 for i in (1, 2, 3)))
    o["V_SCE"] = [round(at(s, x), 1) for x in X]; o["PFR"] = [round(at(c["PFR"], x)) for x in X]
    u = [k[:-5] for k in c if k.startswith("SyncUnit") and k.endswith(":QOUT")]
    o["units"] = sorted((round(at(c[k + ":POUT"], 11.8), 3), round(at(c[k + ":QOUT"], 2), 3), round(at(c[k + ":QOUT"], 11.8), 3), round(at(c[k + ":VREFO"], 2), 4), round(at(c[k + ":VREFO"], 11.8), 4)) for k in u); return n, o
for n in sys.argv[1:]:
    n, o = one(n); print(n, "V_SCE", o["V_SCE"], "PFR", o["PFR"]); print("   P end, Q 2 s, Q end, Vref 2 s, Vref end:", *o["units"], sep="\n      ")
