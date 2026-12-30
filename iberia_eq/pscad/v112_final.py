r"""Last changes of the v112 case (paper 2026-12-30): the v102 changes, then the second small-PV band (patch_pv2.py, values from
v112_values.txt: "MW v0" with v0 one number or BUS:kV,..; v1 = v0 + 6 kV. Base v105 = the same cold case with --dg 0 (job line)) and the dormant P2s delay timers (patch_delay_shunt.py). usage: python v112_final.py --pscx <case .pscx>"""
import os, subprocess, sys
import night_common as n
HERE = os.path.dirname(os.path.abspath(__file__)); pscx = sys.argv[sys.argv.index("--pscx") + 1]
mw, v0 = open(os.path.join(HERE, "v112_values.txt"), encoding="utf-8").read().split()
n.final(102, pscx)
for tool, args, ok in (("patch_pv2.py", ["--mw", mw, "--v0", v0], "second PV band on 13 buses"), ("patch_delay_shunt.py", [], "delay timers on 15 zones")):
    r = subprocess.run([sys.executable, os.path.join(HERE, tool), "--pscx", pscx, *args], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode or ok not in r.stdout: sys.exit(f"{tool} failed")
