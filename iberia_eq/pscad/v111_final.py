r"""Last changes of the v111 case (paper 2026-12-30): the v102 changes, then the new start load flow catsplit_lf_v111.json
(lf_fresh.py on the v102 case, RES 0.9, every unit at design power). patch_lfstate must be last. usage: python v111_final.py --pscx <case .pscx>"""
import os, re, subprocess, sys
import night_common as n
HERE = os.path.dirname(os.path.abspath(__file__)); pscx = sys.argv[sys.argv.index("--pscx") + 1]
n.final(102, pscx)
r = subprocess.run([sys.executable, os.path.join(HERE, "patch_lfstate.py"), "--pscx", pscx, "--old", "catsplit_lf_ls25.json", "--new", "catsplit_lf_v111.json"], capture_output=True, text=True); print(r.stdout, r.stderr)
if r.returncode or not re.search(r"^23 units moved", r.stdout, re.M) or r.stdout.count(", kept") != 2: sys.exit("patch_lfstate: expected 23 units moved and 2 kept")
