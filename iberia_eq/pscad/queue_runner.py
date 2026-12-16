r"""Dependency queue for unattended PSCAD batches (S31 sec 116): starts each job when its dependencies are met and a PSCAD
slot and a CPU are free; at most --slots PSCAD runs at once (the machine refuses an 8th solver: sec 111).

usage: python iberia_eq\pscad\queue_runner.py <jobs file> [--slots 7] [--cpus 0,1,2,3,4,5,6] [--dry]
Jobs file, one job per line ('#' comments):   id | slot | deps | command
  slot: 1 = uses one PSCAD run (gets a CPU, substituted for {cpu}), 0 = analysis only (no slot, no CPU)
  deps: comma list of 'job:<id>' (that job ended, any exit code) and file paths (must exist); '-' = none
  command: run with bash from the repository root; stdout + stderr to iberia_eq/pscad/q_<jobs file stem>_<id>.log
Log: iberia_eq/pscad/<jobs file stem>.log (start / end / exit code per job). Free slots are also limited by the v2.exe count
(another session's runs count). Ends when every job has ended or can never start (a missing file dependency after all
jobs that could create it ended is reported and skipped).
"""
import argparse, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("jobs"); ap.add_argument("--slots", type=int, default=7)
ap.add_argument("--cpus", default="0,2,4,6,8,10,12")   # one logical CPU per physical core (SMT siblings are adjacent), fast first; ap.add_argument("--dry", action="store_true"); A = ap.parse_args()
stem = os.path.splitext(os.path.basename(A.jobs))[0]; LOG = os.path.join(HERE, f"{stem}.log")
def log(m):
    line = time.strftime("%H:%M:%S ") + m; print(line, flush=True)
    if not A.dry: open(LOG, "a", encoding="utf-8").write(line + "\n")
J = []
for ln in open(A.jobs, encoding="utf-8"):
    if not ln.strip() or ln.lstrip().startswith("#"): continue
    jid, slot, deps, cmd = (x.strip() for x in ln.split("|", 3))
    J.append({"id": jid, "slot": int(slot), "deps": [] if deps == "-" else [d.strip() for d in deps.split(",")], "cmd": cmd, "state": "wait"})
ids = {j["id"] for j in J}
for j in J:
    for d in j["deps"]:
        if d.startswith("job:") and d[4:] not in ids: sys.exit(f"{j['id']}: unknown dependency {d}")
cpus = A.cpus.split(","); busy = {}
BASH = "C:/Program Files/Git/bin/bash.exe"                       # sec 116: plain "bash" from Windows is WSL (no numpy): failed batch 1
chk = subprocess.run([BASH, "-c", "python -c 'import numpy, pandapower; print(1)'"], cwd=ROOT, capture_output=True, text=True)
if chk.stdout.strip() != "1": sys.exit(f"job shell check failed (numpy / pandapower not importable in {BASH}): {chk.stderr[-300:]}")
def v2exe():
    try: return subprocess.run(["tasklist", "/FI", "IMAGENAME eq v2.exe"], capture_output=True, text=True).stdout.count("v2.exe")
    except Exception: return 0
def ready(j):
    st = {x["id"]: x["state"] for x in J}
    return all((st[d[4:]] in ("done", "failed")) if d.startswith("job:") else os.path.exists(d) for d in j["deps"])
if A.dry:
    for j in J: print(f"{j['id']:12s} slot {j['slot']} deps {j['deps']}\n    {j['cmd'][:220]}")
    sys.exit(0)
early = []
# S32 sec 15 (claude-mac): starts of every queue go to one shared file, so parallel queues see each other's young jobs
# (F5 refused: two queues started solvers in the same 20 s); a PSCAD job that fails within 150 s is retried (up to 3 times,
# 5 min later) instead of being lost: a refused 8th solver or a licence hiccup must not kill an unattended night.
# S33 (claude-main): one machine-wide file C:\PSCAD_work\queue_starts.txt, not one per PSCAD_WORK: agents with their own
# run roots (C:\PSCAD_work\<agent>) did not see each other's starts. Env PSCAD_QUEUE_STARTS overrides.
STARTS = os.environ.get("PSCAD_QUEUE_STARTS") or (os.path.join(r"C:\PSCAD_work", "queue_starts.txt") if os.path.isdir(r"C:\PSCAD_work")
                                                  else os.path.join(os.environ.get("PSCAD_WORK", ROOT), "queue_starts.txt"))
def cpus_in_use():                                               # S34 sec 118: parallel queues all handed out cpu 0
    out = set()
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process v2 -EA SilentlyContinue | % { [int64]$_.ProcessorAffinity }"],
                           capture_output=True, text=True).stdout.split()
        for a in map(int, r):
            if a and not (a & (a - 1)): out.add(str(a.bit_length() - 1))
        for x in open(STARTS):
            f = x.split()
            if len(f) > 2 and time.time() - float(f[0]) < 180: out.add(f[2])
    except Exception: pass
    return out
def young_all():
    try: return sum(1 for x in open(STARTS) if time.time() - float(x.split()[0]) < 180)
    except Exception: return 0
log(f"queue {A.jobs}: {len(J)} jobs, {A.slots} slots, cpus {A.cpus}")
while True:
    for j in J:                                                  # finished jobs
        if j["state"] == "run" and j["p"].poll() is not None:
            rc = j["p"].returncode; j["state"] = "done" if rc == 0 else "failed"
            if j["slot"]: busy.pop(j["cpu"], None)
            log(f"end   {j['id']} exit {rc} ({(time.time() - j['t0']) / 60:.0f} min)")
            if j["slot"] and rc != 0 and time.time() - j["t0"] < 150 and j.get("retry", 0) < 3:
                j["retry"] = j.get("retry", 0) + 1; j["state"] = "wait"; j["nb"] = time.time() + 300
                log(f"retry {j['id']} ({j['retry']}/3) in 5 min: failed within 150 s (refused solver?)"); continue
            if j["slot"]: early.append(rc != 0 and time.time() - j["t0"] < 120)
            if len(early) >= 3 and all(early[:3]) and len(early) == 3:   # first 3 PSCAD jobs all failed within 2 min: systematic
                log("first 3 PSCAD jobs failed within 2 min: queue aborted (check the q_*.log of those jobs)")
                for x in J:
                    if x["state"] == "run": x["p"].kill()
                sys.exit(1)
    running = [j for j in J if j["state"] == "run" and j["slot"]]
    young = max(sum(1 for j in running if time.time() - j["t0"] < 180), young_all())   # S32 (claude-mac): a job's v2.exe appears
    free = A.slots - max(len(running), v2exe() + young)               # only after its build (~1 min): recent starts count as busy
    for j in J:
        if j["state"] != "wait" or not ready(j) or time.time() < j.get("nb", 0): continue
        if j["slot"]:
            if free <= 0: continue
            used = cpus_in_use(); cpu = next((c for c in cpus if c not in busy and c not in used), None)
            if cpu is None: continue
            if free <= 0 or v2exe() + young_all() >= A.slots: continue   # re-check just before the start (other queues)
            busy[cpu] = j["id"]; j["cpu"] = cpu; free -= 1; cmd = j["cmd"].replace("{cpu}", cpu)
            open(STARTS, "a").write(f"{time.time():.0f} {stem}:{j['id']} {cpu}\n")
        else:
            cmd = j["cmd"]
        j["p"] = subprocess.Popen([BASH, "-c", cmd], cwd=ROOT, stdout=open(os.path.join(HERE, f"q_{stem}_{j['id']}.log"), "w"), stderr=subprocess.STDOUT)
        j["state"] = "run"; j["t0"] = time.time(); log(f"start {j['id']}" + (f" cpu {j['cpu']}" if j["slot"] else ""))
    waiting = [j for j in J if j["state"] == "wait"]
    if not any(j["state"] == "run" for j in J):
        if any(ready(j) for j in waiting):                      # S32 (claude-mac): ready but no free slot (another queue's
            time.sleep(20); continue                             # solvers hold them): wait instead of finishing
        if waiting:
            for j in waiting: log(f"skip  {j['id']}: dependencies never met {[d for d in j['deps'] if not (d.startswith('job:') or os.path.exists(d))]}")
        log("queue finished"); break
    time.sleep(20)
