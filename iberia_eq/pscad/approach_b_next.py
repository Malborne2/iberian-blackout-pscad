r"""Approach B, step 2 (RUNLOG S34 sec 25, agent claude-main): the emergent stage-C spec from a forced-path spec line and the
relay_report_thr.py output.

usage: python iberia_eq/pscad/approach_b_next.py <spec> <forced name> <rrt output file> <emergent name> > <new spec>
Copies the forced line, replaces rvt with the fitted thresholds, drops rforce (the named relays then act on their own).
"""
import re, sys
spec, fname, rrt, ename = sys.argv[1:5]
line = next(l for l in open(spec, encoding="utf-8") if l.split("|")[0].strip() == fname)
rvt = next(l.strip() for l in open(rrt, encoding="utf-8") if l.startswith("rvt="))
kv = line.split("|", 1)[1].split()
kv = [rvt if k.startswith("rvt=") else k for k in kv if not k.startswith("rforce=")]
print(f"# approach B step 2 from {fname} ({rrt})")
print(f"{ename} | " + " ".join(kv))
