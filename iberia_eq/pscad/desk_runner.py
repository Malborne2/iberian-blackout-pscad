r"""Desktop job runner for agents working over SSH (RUNLOG S32, agent claude-mac).

Why: PSCAD started from an SSH session runs in Windows session 0. It can take a licence certificate there, but it cannot
detect its Fortran compiler ("Unable to retrieve detected software"), so nothing builds. Jobs must start from the logged-in
desktop. This runner is started once, by the owner, in a Git Bash window on the desktop. It runs every job file that
appears in the inbox, from that desktop session.

usage (in Git Bash on the PC desktop):  python iberia_eq/pscad/desk_runner.py [--root C:/PSCAD_work/claude-mac]
  <root>/inbox/<name>.job   one bash command line (run from <root>/repo with Git Bash); written over SSH
  <root>/running/<name>.job while it runs; <root>/done/<name>.job + '# exit N' when it ends
  <root>/logs/<name>.log    stdout + stderr of the job
Jobs start at once and run in parallel (PSCAD slot limits are the job's own business: use queue_runner.py for batches).
Stop the runner with Ctrl+C (running jobs keep going). Only files in <root>/inbox are run: keep that folder private.
"""
import argparse, os, subprocess, time
ap = argparse.ArgumentParser(); ap.add_argument("--root", default="C:/PSCAD_work/claude-mac"); a = ap.parse_args()
BASH = "C:/Program Files/Git/bin/bash.exe"
D = {k: os.path.join(a.root, k) for k in ("inbox", "running", "done", "logs")}
for d in D.values(): os.makedirs(d, exist_ok=True)
REPO = os.path.join(a.root, "repo"); jobs = {}
print(f"desk_runner: watching {D['inbox']} (Ctrl+C to stop)", flush=True)
while True:
    for f in sorted(os.listdir(D["inbox"])):
        if not f.endswith(".job"): continue
        src, run = os.path.join(D["inbox"], f), os.path.join(D["running"], f)
        try: os.replace(src, run)
        except OSError: continue                                   # still being written / taken
        cmd = open(run, encoding="utf-8").read().strip()
        log = open(os.path.join(D["logs"], f[:-4] + ".log"), "w", encoding="utf-8")
        jobs[f] = (subprocess.Popen([BASH, "-lc", cmd], cwd=REPO, stdout=log, stderr=subprocess.STDOUT), log, time.time())
        print(time.strftime("%H:%M:%S"), "start", f, "|", cmd[:150], flush=True)
    for f, (p, log, t0) in list(jobs.items()):
        if p.poll() is None: continue
        log.close(); run = os.path.join(D["running"], f)
        with open(run, "a", encoding="utf-8") as h: h.write(f"\n# exit {p.returncode} after {time.time() - t0:.0f} s\n")
        os.replace(run, os.path.join(D["done"], f)); del jobs[f]
        print(time.strftime("%H:%M:%S"), "end  ", f, "exit", p.returncode, flush=True)
    time.sleep(2)
