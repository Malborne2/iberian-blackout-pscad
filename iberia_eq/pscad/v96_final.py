r"""Last changes of the v96 case, after every other patch and --set (paper 2026-12-28, paper RUNLOG sec 60): patch_vmf.py, then patch_lfstate.py
(must be last: other patches find units by the old start angle). Stops unless 2 relay inputs change and 24 units move with 2 kept.
usage: python v93_final.py --pscx <case .pscx>"""
import argparse, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); A = ap.parse_args()
def run(*x):
    r = subprocess.run([sys.executable, os.path.join(HERE, x[0]), "--pscx", A.pscx, *x[1:]], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode: sys.exit(f"{x[0]} failed")
    return r.stdout
if "2 relay inputs VDF -> VMF" not in run("patch_vmf.py"): sys.exit("patch_vmf: not 2 labels")
o = run("patch_lfstate.py", "--old", "catsplit_lf_ls25.json", "--new", "catsplit_lf_v96.json")
if not re.search(r"^24 units moved", o, re.M) or o.count(", kept") != 2: sys.exit("patch_lfstate: expected 24 units moved and 2 kept")
o = run("patch_pmec.py", "--lf", "catsplit_lf_v96.json", "--set", "290.0@CYL=0.183,760.0@CYL=-0.265")
if o.count("Pmec ") != 2: sys.exit("v96_final: patch_pmec did not report 2 units")
