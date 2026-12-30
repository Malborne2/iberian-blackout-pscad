r"""Final patch of the P1 cold case (paper 2026-12-30): v112_final.py, then patch_qlag.py with no plant named (Tqv = Qlim = 0 on every plant: output as before).
The P1 lag and limit are switched on at stage K by the res= values. usage: python v112q_final.py --pscx <case .pscx>"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); pscx = sys.argv[sys.argv.index("--pscx") + 1]
for tool, ok in (("v112_final.py", "delay timers on 15 zones"), ("patch_qlag.py", "droop lag/limit: Tqv 0 s, Qlim 0 pu on 0 of")):
    r = subprocess.run([sys.executable, os.path.join(HERE, tool), "--pscx", pscx], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode or ok not in r.stdout: sys.exit(f"{tool} failed")
