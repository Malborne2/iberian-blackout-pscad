"""Held (sampled) values of machines and plants in several snapshots, matched by component label (RUNLOG sec 164, agent claude-paper).
usage: python snap_held.py <reference>.snp:<build gf81 folder> <other>.snp:<build> ..."""
import sys, collections, numpy as np
from snap_setpoint import R, sec, val, slots
D = []
for a in sys.argv[1:]:
    p, c = a.rsplit(":", 1) if a.count(":") < 3 else (":".join(a.split(":")[:2]), ":".join(a.split(":")[2:])); L = R(p); so, nb, _ = slots(c); F = sec(L, "STOF"); print(p.split("/")[-1], "slots", len(so), "STOF", nb, len(F)); n = collections.Counter(); d = {}
    for lab, i, v in so:
        s = lab.split(" ", 1); q = (s[0], s[1] if len(s) > 1 else "", v); q = (*q, n[q]); n[(q[0], q[1], v)] += 1; d[q] = val(L, F[i - 1])
    D.append(d)
R0 = D[0]; print("reference value, then difference of each other snapshot")
for q in sorted(R0):
    w = [d.get(q, np.nan) - R0[q] for d in D[1:]]
    if max(abs(x) for x in w) > 2e-4 or any(np.isnan(w)): print(f"{q[0][:12]:12s} {q[1][:26]:26s} {q[2]:6s} {R0[q]:9.5f}  " + " ".join(f"{x:+9.5f}" for x in w))
