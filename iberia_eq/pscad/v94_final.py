r"""Last changes of the v94 case (lines x1.10), after every other patch and --set (paper 2026-12-28, paper RUNLOG sec 66): patch_vmf.py, patch_lfstate.py
(catsplit_lf_v94b.json), patch_pmec.py on the two CYL units. Stops unless 2 relay inputs change and 24 units move with 2 kept.
usage: python v94_final.py --pscx <case .pscx>"""
import argparse, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); A = ap.parse_args()
def run(*x):
    r = subprocess.run([sys.executable, os.path.join(HERE, x[0]), "--pscx", A.pscx, *x[1:]], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode: sys.exit(f"{x[0]} failed")
    return r.stdout
if "2 relay inputs VDF -> VMF" not in run("patch_vmf.py"): sys.exit("patch_vmf: not 2 labels")
o = run("patch_lfstate.py", "--old", "catsplit_lf_ls25.json", "--new", "catsplit_lf_v94b.json")
if not re.search(r"^24 units moved", o, re.M) or o.count(", kept") != 2: sys.exit("patch_lfstate: expected 24 units moved and 2 kept")
o = run("patch_pmec.py", "--lf", "catsplit_lf_v94b.json", "--set", "290.0@CYL=0.125,760.0@CYL=-0.181")
if o.count("Pmec ") != 2: sys.exit("v94_final: patch_pmec did not report 2 units")
