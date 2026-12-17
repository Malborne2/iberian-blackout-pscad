r"""Approach B, step 2 (RUNLOG S34 sec 25, agent claude-main): the emergent stage-C spec from a forced-path spec line and the
relay_report_thr.py output.

usage: python iberia_eq/pscad/approach_b_next.py <spec> <forced name> <rrt output file> <emergent name> > <new spec>
Copies the forced line, replaces rvt with the fitted thresholds, drops rforce (the named relays then act on their own).
S34 sec 161 (owner: emergent without delay): adds tforce per named relay. A relay whose fitted threshold trips within
--free-tol s (default 0.1) of its report time on the forced path is freed (Tforce off: emergent); the others keep a forced
fallback at the report time (Tforce, relay kept: trips at the earlier of the two). --inherit: old behaviour (no tforce key;
Tforce whatever the base build carries). The split is printed as a comment line.
"""
import re, sys
args = [a for a in sys.argv[1:] if not a.startswith("--")]; spec, fname, rrt, ename = args[:4]
tol = float(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--free-tol=")), 0.1)); inherit = "--inherit" in sys.argv
line = next(l for l in open(spec, encoding="utf-8") if l.split("|")[0].strip() == fname)
rvt = next(l.strip() for l in open(rrt, encoding="utf-8") if l.startswith("rvt="))
kv = line.split("|", 1)[1].split()
kv = [rvt if k.startswith("rvt=") else k for k in kv if not k.startswith("rforce=")]
free, forced = [], []
if not inherit:
    for l in open(rrt, encoding="utf-8"):
        m_ = re.match(r"(R\d+_\S+)\s+Sb\s+([\d.]+).*trip on record ([\d.]+|-) \(report ([\d.]+)", l)
        if not m_: continue
        nm, sb, tr, rp = m_.group(1), float(m_.group(2)), m_.group(3), float(m_.group(4))
        (free if tr != "-" and abs(float(tr) - rp) <= tol else forced).append((nm, sb, rp, tr))
    kv.append("tforce=" + ",".join([f"{sb:g}:1e6" for _, sb, _, _ in free] + [f"{sb:g}:{rp}" for _, sb, rp, _ in forced]))
print(f"# approach B step 2 from {fname} ({rrt})")
if not inherit: print(f"# emergent (|trip - report| <= {tol} s): {[n for n, *_ in free]}; forced fallback at report time: {[(n, t) for n, _, _, t in forced]}")
print(f"{ename} | " + " ".join(kv))
