"""First operate time of the Granada and Badajoz 4a relay flags: finished records and the running stage (.out of the work
folder). usage: python r_flags.py <tag> ...   a tag that has no record yet is read as <work case>=<case>. (claude-main 2027-01-02)"""
import sys
import numpy as np
import v112_run as v
from r_trips_lib import out_channels
F = ("T_R1_Granada", "T_R2_Badajoz4a")
def first(r, x):
    i = np.flatnonzero(x > 0.5); return None if not i.size else round(float(r[i[0]]), 3)
for tag in sys.argv[1:]:
    if tag.startswith("="):
        s = out_channels(f"{v.W}/{tag[1:]}/v2.gf81_x86", set(F))
        print(tag[1:], "running", f"r {s[F[0]][0][0]:.2f}-{s[F[0]][0][-1]:.2f}", {k[2:]: first(*s[k]) for k in F})
    else:
        t, c = v.load(f"{v.W}/v2_runs/{tag}", "v2"); r = np.asarray(t) - 12
        print(tag, f"r {r[0]:.2f}-{r[-1]:.2f}", {k[2:]: first(r, np.asarray(c[k], float)[:len(r)]) for k in F})
