r"""Last changes of the v100 case (paper 2026-12-29, paper RUNLOG sec 148): v97 (patch_v97.py) + load P exponent 2.0 at CAT only (others stay 0.8)
+ core knee 1.21, both from r 0. Load gain from the settled voltage of v97a.
usage: python v100_final.py --pscx <case .pscx>"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); A = ap.parse_args()
def run(*x):
    r = subprocess.run([sys.executable, os.path.join(HERE, x[0]), "--pscx", A.pscx, *x[1:]], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode: sys.exit(f"{x[0]} failed")
    return r.stdout
run("patch_v97.py")
if "on 16 loads" not in run("patch_alpha76.py", "--alpha", "0.8", "--old", "0.8", "--zone", "CAT:2.0", "--run", r"C:\PSCAD_work\claude-main\v2_runs\v97a"): sys.exit("patch_alpha76: not 16 loads")
run("patch_core.py", "--es", "95", "--pt", "40.7", "--knee", "1.21", "--xair", "0.2")
