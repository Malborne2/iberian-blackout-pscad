"""Granada and 4a channels of stage K record v112rkb1, identified by continuity into the stopped stage G run v112r2b (.out of
the v112r2 work folder, whose own build maps plant -> Sbase). usage: python join_chk.py (claude-main 2027-01-02)"""
import re
import numpy as np
from scipy.signal import lfilter
import v112_run as v
from r_trips_lib import out_channels
bf = f"{v.W}/v112r2/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
cl = [[x.strip().strip("'") for x in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
name = {o: a[2] for o, a in zip(order, cl)}
s = out_channels(bf, {o + ":VDF" for o in name} | {"T_R1_Granada", "T_R2_Badajoz4a"})
t, c = v.load(f"{v.W}/v2_runs/v112rkb1", "v2"); r = np.asarray(t) - 12
K = {k: np.asarray(x, float)[:len(r)] for k, x in c.items() if k.endswith(":VDF")}
print("flags in v112r2b:", {f: (round(float(s[f][0][np.flatnonzero(s[f][1] > .5)[0]]), 3) if (s[f][1] > .5).any() else None) for f in ("T_R1_Granada", "T_R2_Badajoz4a")}, "to r", round(float(s["T_R1_Granada"][0][-1]), 2))
al = .001 / .151; lag = lambda x: lfilter([al], [1, al - 1], x, zi=[x[0] * (1 - al)])[0]
for f in ("T_R1_Granada", "T_R2_Badajoz4a"):
    o = next(o for o, n in name.items() if n == f); rc, yc = s[o + ":VDF"]
    ranked = sorted((abs(float(x[-1]) - float(yc[0])), k) for k, x in K.items()); k = ranked[0][1]
    y = lag(K[k]); m = r > 1
    print(f"{f}: G {o}, K {k} (join {ranked[0][0]:.5f}, next {ranked[1][0]:.5f}); lagged max r 1-55 {y[m].max():.5f}, at end {y[-1]:.5f}", end="")
    for vt in ((1.0310,) if "Granada" in f else (1.0731, 1.0746)):
        i = len(y) - 1
        while i >= 0 and y[i] >= vt: i -= 1
        print(f"; above {vt}: {int((y[m] >= vt).sum())} samples" + (f", without a break since r {r[i + 1]:.3f}" if i < len(y) - 1 else ""), end="")
    print()
