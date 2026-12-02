r"""Run a twin job list in parallel and rank it (S31 sec 82).
usage: python iberia_eq\rms\grid.py sweep\grid_r1.txt [--jobs 16]
Job line: <tag>;<env assignments, space-separated; underscores in values become spaces in rt2.sh OOS2>;<aggregate stages>;<extra options>
Each job runs `sh em3.sh <tag> "<stages>" "<extra>"` with the env; at the end score_all.py ranks all tags (-> <list>.rank.txt)."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); fn = sys.argv[1]; J = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 16
jobs = [ln.rstrip("\n").split(";") for ln in open(fn, encoding="utf-8") if ln.strip() and not ln.startswith("#")]
def run(j):
    tag, envs, st, ex = (j + ["", "", ""])[:4]; e = dict(os.environ)
    for kv in envs.split(): k, v = kv.split("=", 1); e[k] = v
    subprocess.run(["sh", "em3.sh", tag, st, ex], cwd=H, env=e, capture_output=True); return tag
with ThreadPoolExecutor(J) as ex: tags = list(ex.map(run, jobs))
r = subprocess.run([sys.executable, "score_all.py", *tags, "--sort"], cwd=H, capture_output=True, text=True).stdout
open(fn.replace(".txt", ".rank.txt"), "w").write(r); print(r)
