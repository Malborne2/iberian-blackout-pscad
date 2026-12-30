"""Emergent stage C of v102ge (paper 2026-12-30): starts only while v102r29 has not yet shown its swing (r 81.7); else it holds for confirmation.
usage: python night_cge.py <cpu> [go]"""
import glob, os, subprocess, sys
import night_common as n
t = 0.0
for f in glob.glob(n.W + "/v102r29c/v2.gf81_x86/v2_01.out") + glob.glob(n.W + "/v102r29/v2.gf81_x86/v2_01.out"):
    last = open(f).read().split("\n")[-3:]; t = max([t] + [float(x.split()[0]) for x in last if x.split()])
if t - 12 >= 81.7 and "go" not in sys.argv: sys.exit(f"HELD: v102r29 is at r {t - 12:.2f}; waiting for the paper session's confirmation")
print(f"v102r29 at r {t - 12:.2f}: start", flush=True); os.chdir(n.W + "/w36")
raise SystemExit(subprocess.run([sys.executable, n.HERE + "/make_stagec.py", "--base", "v102ge", "--pre-from", "v49", "--cpus", sys.argv[1], "--spec", n.HERE + "/stagec_night_geC.txt", "--only", "v102geC", "--dur-c", "100"]).returncode)
