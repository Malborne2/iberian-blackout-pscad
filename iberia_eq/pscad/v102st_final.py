r"""Last changes of the start-up check cases (paper 2026-12-30): the v102 changes, then ONE of the two v112 parts.
v102st1 = + dormant delay timers (patch_delay_shunt.py); v102st2 = + second small-PV band at 500 kV (patch_pv2.py); v102st0 = v102 only (diff reference).
usage: python v102st_final.py --pscx <..\v102stN\v2.pscx>"""
import os, subprocess, sys
import night_common as n
HERE = os.path.dirname(os.path.abspath(__file__)); pscx = sys.argv[sys.argv.index("--pscx") + 1]
k = os.path.basename(os.path.dirname(os.path.abspath(pscx)))[-1]
n.final(102, pscx)
if k != "0":
    tool, args, ok = {"1": ("patch_delay_shunt.py", [], "delay timers on 15 zones"), "2": ("patch_pv2.py", ["--mw", "4447", "--v0", "500"], "second PV band on 13 buses")}[k]
    r = subprocess.run([sys.executable, os.path.join(HERE, tool), "--pscx", pscx, *args], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode or ok not in r.stdout: sys.exit(f"{tool} failed")
