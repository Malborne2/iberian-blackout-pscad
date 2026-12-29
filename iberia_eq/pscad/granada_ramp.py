r"""Voltage of the Granada relay before the trip at r 57.22 in several records (RUNLOG sec 154, agent claude-paper).
usage: python granada_ramp.py <run> [<run> ...]    rms of V_GRA and V_GRA_TS (0.1 s means, change from r 55.5) """
import os, sys, numpy as np
from legacy_out import load
T = [55.1, 55.5, 56, 56.4, 56.8, 57.0, 57.1, 57.2, 57.3, 57.5]; print(" " * 24 + " ".join(f"{x:6.1f}" for x in T))
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t) - 12; n = max(1, int(.1 / np.median(np.diff(r))))
    for k in ("V_GRA", "V_GRA_TS"):
        if k + "[1]" in c: v = np.convolve(np.sqrt(sum(np.asarray(c[f"{k}[{j}]"]) ** 2 for j in (1, 2, 3)))[:len(r)], np.ones(n) / n)[:len(r)]; print(f"{run:14s} {k:9s}" + " ".join(f"{np.interp(x, r, v):6.1f}" for x in T))
