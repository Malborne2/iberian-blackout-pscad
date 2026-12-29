"""Do the patched exciter references act? VREFO - DVR in the first output sample is the value the hold block holds (paper order 2026-12-29).
usage: held_check.py <run folder> <original .snp> <patched .snp> <case gf81 folder>"""
import sys, re, numpy as np
from legacy_out import load
import snap_setpoint as sp
run, orig, pat, case = sys.argv[1:5]
t, c = load(run, "v2"); so = sp.slots(case)[0]; O, T = sp.R(orig), sp.R(pat); F = sp.sec(O, "STOF")
rt = [(sp.val(O, F[i-1]), sp.val(T, F[i-1])) for l, i, v in so if v == "RT_7" and l.startswith("SyncUnit")]
ch = [p for p in rt if p[0] != p[1]]
G = sorted({n.split(":")[0] for n in c if re.match(r"SyncUnit\(\d+\):", n)})
v = np.array([c[g+":VREFO"][0] - c[g+":DVR"][0] for g in G])
new = np.array([n for o, n in rt]); d = np.array([np.abs(new - x).min() for x in v])
got = sum(1 for o, n in ch if np.abs(v - n).min() < np.abs(v - o).min())
print(f"first sample t {t[0]:.3f}: VREFO-DVR is within {d.max():.2e} of a new set-point for all {len(G)} units; {got} of {len(ch)} changed set-points are nearer the new than the old value")
