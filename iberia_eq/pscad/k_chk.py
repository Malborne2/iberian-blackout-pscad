"""4a in a stage K record: lagged relay voltage above the limit before r 55? usage: python k_chk.py <record> <case> (claude-main 2027-01-02)"""
import sys
import numpy as np
import v112_run as v
r, d = v.lagged(sys.argv[1], sys.argv[2]); y = d["T_R2_Badajoz4a"]; m = r > 1.0
for vt in (1.0731, 1.0746): print(f"{vt}: highest 4a signal r 1-{r[-1]:.2f}: {y[m].max():.5f}; samples above the limit: {int((y[m] >= vt).sum())}")
t, c = v.load(f"{v.W}/v2_runs/{sys.argv[1]}", "v2")
for f in ("T_R1_Granada", "T_R2_Badajoz4a"): print(f, "operated" if np.max(np.asarray(c[f], float)) > 0.5 else "not operated")
