"""Granada and 4a at r 55.0-55.6: test stage G (v112rG4p2b) against v112r2's stopped stage G, each with its own build.
usage: python gvr.py (claude-main 2027-01-02)"""
import re
import numpy as np
from scipy.signal import lfilter
import v112_run as v
from r_trips_lib import out_channels
def build(case):
    bf = f"{v.W}/{case}/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    cl = [[x.strip().strip("'") for x in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
    return bf, {a[2]: o + ":VDF" for o, a in zip(order, cl)}
F = ("T_R1_Granada", "T_R2_Badajoz4a")
bf, nm = build("v112r2"); s = out_channels(bf, set(nm.values())); new = {f: s[nm[f]] for f in F}
_, ng = build("v112rG4p2"); t, c = v.load(f"{v.W}/v2_runs/v112rG4p2b", "v2"); r = np.asarray(t) - 12
old = {f: (r, np.asarray(c[ng[f]], float)[:len(r)]) for f in F}
g = np.arange(55.05, 55.55, 0.001)
for f in F:
    a = np.interp(g, *old[f]); b = np.interp(g, *new[f])
    print(f"{f}: test mean {a.mean():.5f}, v112r2 mean {b.mean():.5f}, difference {b.mean() - a.mean():+.5f} pu (range {(b - a).min():+.5f} to {(b - a).max():+.5f})")
