r"""Dependency queue for unattended PSCAD batches (S31 sec 116): starts each job when its dependencies are met and a PSCAD
slot and a CPU are free; at most --slots PSCAD runs at once (the machine refuses an 8th solver: sec 111).

usage: python iberia_eq\pscad\queue_runner.py <jobs file> [--slots 7] [--cpus 0,2,4,6,8,10,12] [--dry]
       python iberia_eq\pscad\queue_runner.py --watch iberia_eq\pscad\queue.d [--slots 7] [--cpus ...] [--dry]
Jobs file, one job per line ('#' comments):   id | slot | deps | command
  slot: 1 = uses one PSCAD run (gets a CPU, substituted for {cpu}), 0 = analysis only (no slot, no CPU)
  deps: comma list of 'ok:<id>' (sec 142: that job ended with exit 0; if it failed, this job is skipped), 'job:<id>' (that job of the same file ended, any exit code), 'job:<stem>:<id>' (a job of another
        file in the watch folder) and file paths (must exist); '-' = none
  command: run with bash from the repository root; stdout + stderr to iberia_eq/pscad/q_<jobs file stem>_<id>.log
Log: iberia_eq/pscad/<jobs file stem>.log (start / end / exit code per job; 'queue finished' when all its jobs ended).
Free slots are also limited by the v2.exe count (another session's runs count).

--watch (S34 sec 119): ONE persistent runner for all batches. It re-reads every *.txt in the folder each cycle, so a new
batch is queued by dropping a jobs file there (no second runner, no restart). Never exits. CPUs: one per physical core,
fast first, skipping CPUs any v2.exe on the machine is pinned to (sec 118: six parallel runners all gave out cpu 0).
Restart-safe (watch mode only): a job whose file log already has 'end <id>' is done; one with 'start <id>' and no end is
treated as still running elsewhere ('ext') while its process is alive (pid file / command line; sec 142), then as ended. Editing a job line
that is already known changes nothing; new lines are picked up.
"""
import argparse, glob, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("jobs", nargs="?"); ap.add_argument("--watch")
ap.add_argument("--slots", type=int, default=7)
ap.add_argument("--cpus", default="0,2,4,6,8,10,12")   # one logical CPU per physical core (SMT siblings adjacent), fast first
ap.add_argument("--stagger", type=float, default=15.0, help="S35 sec 16: min s between PSCAD starts machine-wide (launches 1 s apart race for a port: ConnectionRefused 10061)")
ap.add_argument("--dry", action="store_true"); A = ap.parse_args()
if not (A.jobs or A.watch): sys.exit("give a jobs file or --watch <folder>")
cpus = A.cpus.split(",")


def log(stem, m):
    line = time.strftime("%H:%M:%S ") + m; print(f"[{stem}] {line}", flush=True)
    if not A.dry: open(os.path.join(HERE, f"{stem}.log"), "a", encoding="utf-8").write(line + "\n")


def parse(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        if not ln.strip() or ln.lstrip().startswith("#"): continue
        jid, slot, deps, cmd = (x.strip() for x in ln.split("|", 3))
        out.append({"id": jid, "slot": int(slot), "deps": [] if deps == "-" else [d.strip() for d in deps.split(",")], "cmd": cmd})
    return out


J = {}          # key "<stem>:<id>" -> job
BAD = set()     # (file, mtime) already reported unreadable
FIN = set()     # stems whose 'queue finished' is written


def prior(stem):
    """States from an existing file log (restart safety, watch mode)."""
    st = {}
    try:
        for ln in open(os.path.join(HERE, f"{stem}.log"), encoding="utf-8"):
            m = re.match(r"\S+ (start|end) +(\S+)(?: exit (-?\d+))?", ln)
            if m: st[m.group(2)] = ("done", int(m.group(3)) if m.group(3) else None) if m.group(1) == "end" else ("ext", None)
    except FileNotFoundError: pass
    return st


def load():
    files = [A.jobs] if A.jobs else sorted(glob.glob(os.path.join(A.watch, "*.txt")))
    here = {os.path.splitext(os.path.basename(f))[0] for f in files}
    for j in J.values():                                         # sec 142: file removed from the queue -> its waiting jobs never start
        if j["state"] == "wait" and j["stem"] not in here:
            j["state"] = "failed"; j["rc"] = -2; log(j["stem"], f"drop  {j['id']}: jobs file removed from the queue")
    for f in files:
        stem = os.path.splitext(os.path.basename(f))[0]
        try: jobs = parse(f)
        except Exception as e:
            k = (f, os.path.getmtime(f))
            if k not in BAD: BAD.add(k); log(stem, f"cannot read {f}: {e}")
            continue
        new = [j for j in jobs if f"{stem}:{j['id']}" not in J]
        if not new: continue
        pr = prior(stem) if A.watch else {}
        for j in new:
            j["stem"] = stem; j["key"] = f"{stem}:{j['id']}"
            j["deps"] = [("job:" + (d[4:] if ":" in d[4:] else f"{stem}:{d[4:]}")) if d.startswith("job:") else d for d in j["deps"]]
            j["deps"] = [("ok:" + (d[3:] if ":" in d[3:] else f"{stem}:{d[3:]}")) if d.startswith("ok:") else d for d in j["deps"]]
            s, rc = pr.get(j["id"], ("wait", None)); j["state"] = s
            if s == "done": j["rc"] = rc
            J[j["key"]] = j
        FIN.discard(stem)
        log(stem, f"queue {f}: {len(new)} new jobs ({sum(1 for j in new if j['state'] != 'wait')} already started), "
                  f"{A.slots} slots, cpus {A.cpus}")
    for j in J.values():
        for d in j["deps"]:
            if d.startswith("job:") and d[4:] not in J and not j.get("warned"):
                log(j["stem"], f"{j['id']}: unknown dependency {d} (waits)"); j["warned"] = 1


BASH = "C:/Program Files/Git/bin/bash.exe"                       # sec 116: plain "bash" from Windows is WSL (no numpy): failed batch 1
if not A.dry:
    chk = subprocess.run([BASH, "-c", "python -c 'import numpy, pandapower; print(1)'"], cwd=ROOT, capture_output=True, text=True)
    if chk.stdout.strip() != "1": sys.exit(f"job shell check failed (numpy / pandapower not importable in {BASH}): {chk.stderr[-300:]}")


def v2exe():
    try: return subprocess.run(["tasklist", "/FI", "IMAGENAME eq v2.exe"], capture_output=True, text=True).stdout.count("v2.exe")
    except Exception: return 0


# S32 sec 15 (claude-mac) / S33: starts of every queue go to one machine-wide file, so parallel queues and agents see each
# other's young jobs (a solver's v2.exe appears only after its build, ~1 min). Env PSCAD_QUEUE_STARTS overrides.
STARTS = os.environ.get("PSCAD_QUEUE_STARTS") or (os.path.join(r"C:\PSCAD_work", "queue_starts.txt") if os.path.isdir(r"C:\PSCAD_work")
                                                  else os.path.join(os.environ.get("PSCAD_WORK", ROOT), "queue_starts.txt"))


def last_start():                                       # S35 sec 16: newest slot start of any queue (STARTS file)
    best = 0.0
    try:
        for x in open(STARTS):
            try: best = max(best, float(x.split()[0]))
            except (ValueError, IndexError): pass          # old malformed lines (e.g. 'n:Q400') are ignored
    except OSError: pass
    return best
def young_all():
    n = 0                                                    # S35 sec 17: per-line parse; two malformed lines ('n:Q400') made the
    try:                                                     # whole sum raise, so this returned 0 and the cross-queue check was off
        for x in open(STARTS):
            try: n += time.time() - float(x.split()[0]) < 180
            except (ValueError, IndexError): pass
    except OSError: pass
    return n


def cpus_in_use():                                               # S34 sec 118: CPUs of every solver on the machine
    out = set()
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-Process v2 -EA SilentlyContinue | % { [int64]$_.ProcessorAffinity }"], capture_output=True, text=True).stdout.split()
        for a in map(int, r):
            if a and not (a & (a - 1)): out.add(str(a.bit_length() - 1))
    except Exception: pass
    try:
        for x in open(STARTS):
            f = x.split()
            if len(f) > 2 and time.time() - float(f[0]) < 180: out.add(f[2])
    except Exception: pass
    return out


def ext_alive(j):
    """sec 142: a job started by an earlier runner is running while its bash (pid file) or any python process carrying its
    command's --name / --base argument is alive; log silence alone never ends it (B41t was judged ended after 30 quiet min)."""
    try:
        pid = int(open(qlog(j) + ".pid").read())
        if str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout: return True
    except (OSError, ValueError): pass
    keys = re.findall(r"--(?:name|base) (\S+)", j["cmd"]) + re.findall(r"gen_v42fam\.sh (\S+)", j["cmd"])
    if not keys: return False
    cl = subprocess.run(["powershell", "-NoProfile", "-c", "Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='bash.exe'\" | % { $_.CommandLine }"],
                        capture_output=True, text=True).stdout
    return any(re.search(rf"(--name|--base|gen_v42fam\.sh) {re.escape(k)}(\s|$)", cl, re.M) for k in keys)


def ended(k):
    j = J.get(k); return j is not None and j["state"] in ("done", "failed")


def ok(k):
    j = J.get(k); return j is not None and j["state"] == "done" and j.get("rc") in (0, None)


def dep_failed(j):                                               # sec 142: an ok: dependency ended with exit != 0
    return any(d.startswith("ok:") and ended(d[3:]) and not ok(d[3:]) for d in j["deps"])


def ready(j):
    return all(ended(d[4:]) if d.startswith("job:") else ok(d[3:]) if d.startswith("ok:") else os.path.exists(d) for d in j["deps"])


def qlog(j): return os.path.join(HERE, f"q_{j['stem']}_{j['id']}.log")


if A.dry:
    load()
    for j in J.values(): print(f"{j['key']:24s} {j['state']:5s} slot {j['slot']} deps {j['deps']}\n    {j['cmd'][:200]}")
    sys.exit(0)

early, busy = [], {}
while True:
    load()
    for j in J.values():                                         # finished jobs
        if j["state"] == "run" and j["p"].poll() is not None:
            rc = j["p"].returncode; j["state"] = "done" if rc == 0 else "failed"; j["rc"] = rc
            if j["slot"]: busy.pop(j.get("cpu"), None)
            log(j["stem"], f"end   {j['id']} exit {rc} ({(time.time() - j['t0']) / 60:.0f} min)")
            hung_ = False
            if j["slot"] and rc != 0:                            # S36 sec 98 (paper): a hung PSCAD launch (run_v2 stage watchdog) is retried once at once
                try: hung_ = "stage 'launch' took more than" in open(qlog(j), encoding="utf-8", errors="replace").read()[-20000:]
                except OSError: pass
            if hung_ and not j.get("hung"):
                j["hung"] = 1; j["state"] = "wait"; log(j["stem"], f"retry {j['id']}: PSCAD launch hung, started again once"); continue
            if hung_:
                try: open(os.environ.get("PART2_EVENTS", r"C:\PSCAD_work\claude-main\w36\iberia_eq\pscad\mitigation\part2\events.log"), "a").write(time.strftime("%m-%d %H:%M") + f" WAKE queue job {j['key']}: PSCAD launch hung twice\n")
                except OSError: pass
            if j["slot"] and rc != 0 and time.time() - j["t0"] < 150 and j.get("retry", 0) < 3:
                j["retry"] = j.get("retry", 0) + 1; j["state"] = "wait"; j["nb"] = time.time() + 300
                log(j["stem"], f"retry {j['id']} ({j['retry']}/3) in 5 min: failed within 150 s (refused solver?)"); continue
            if j["slot"] and len(early) < 3: early.append(rc != 0 and time.time() - j["t0"] < 120)
            if len(early) == 3 and all(early) and not A.watch:   # first 3 PSCAD jobs failed within 2 min: systematic
                log(j["stem"], "first 3 PSCAD jobs failed within 2 min: queue aborted (check the q_*.log of those jobs)")
                for x in J.values():
                    if x["state"] == "run": x["p"].kill()
                sys.exit(1)
        elif j["state"] == "ext":                                # started by an earlier runner: ended when its log is quiet
            if not ext_alive(j):                                 # S36 sec 96: the job writes its exit code to <qlog>.rc; a later runner reads it
                try: rc_ = int(open(qlog(j) + ".rc").read().split()[-1])
                except (OSError, ValueError, IndexError): rc_ = None
                j["state"] = "done" if rc_ in (0, None) else "failed"; j["rc"] = rc_
                log(j["stem"], f"end   {j['id']} exit {'?' if rc_ is None else rc_} (earlier runner; its process ended)")
    running = [j for j in J.values() if j["state"] == "run" and j["slot"]]
    young = max(sum(1 for j in running if time.time() - j["t0"] < 180), young_all())
    free = A.slots - max(len(running), v2exe() + young)
    try: PRI = {x.strip() for x in open(os.path.join(A.watch or '.', 'PRIORITY.lst')) if x.strip() and not x.startswith('#')}
    except OSError: PRI = set()                                 # S36 sec 94 (owner via paper): stems in queue.d/PRIORITY.lst start first; while such a chain
    pj = [j for j in J.values() if j['stem'] in PRI and j['slot']]   # has a slot job waiting and none running, one slot stays reserved for it
    reserve = 1 if any(j['state'] == 'wait' and not dep_failed(j) for j in pj) and not any(j['state'] in ('run', 'ext') for j in pj) else 0
    for j in sorted(J.values(), key=lambda x: x['stem'] not in PRI):
        if j["state"] == "wait" and dep_failed(j):
            j["state"] = "failed"; j["rc"] = -1; log(j["stem"], f"skip  {j['id']}: an ok: dependency failed")
            continue
        if j["state"] != "wait" or not ready(j) or time.time() < j.get("nb", 0): continue
        if j["slot"]:
            if free - (0 if j['stem'] in PRI else reserve) <= 0: continue
            used = cpus_in_use()                                 # S34 sec 155: a booking counts only during the build (10 min); then the solver's real
            hold = {c for c, k in busy.items() if k in J and time.time() - J[k].get("t0", 0) < 600}   # affinity decides (affinity_guard moves solvers)
            cpu = next((c for c in cpus if c not in hold and c not in used), None)
            if cpu is None: continue
            if v2exe() + young_all() >= A.slots: continue       # re-check just before the start (other queues)
            if time.time() - last_start() < A.stagger: continue   # S35 sec 16: one PSCAD launch at a time (any queue)
            busy[cpu] = j["key"]; j["cpu"] = cpu; free -= 1; cmd = j["cmd"].replace("{cpu}", cpu)
            open(STARTS, "a").write(f"{time.time():.0f} {j['key']} {cpu}\n")
        else:
            cmd = j["cmd"]
        rcf_ = qlog(j).replace("\\", "/") + ".rc"; cmd = f"( {cmd} ); __rc=$?; echo $__rc > '{rcf_}'; exit $__rc"   # S36 sec 96
        j["p"] = subprocess.Popen([BASH, "-c", cmd], cwd=ROOT, stdout=open(qlog(j), "w"), stderr=subprocess.STDOUT)
        open(qlog(j) + ".pid", "w").write(str(j["p"].pid))                      # sec 142: liveness for a later runner
        j["state"] = "run"; j["t0"] = time.time(); log(j["stem"], f"start {j['id']}" + (f" cpu {j['cpu']}" if j["slot"] else ""))
    for stem in {j["stem"] for j in J.values()} - FIN:           # per-file end marker (wait_queue.sh, dashboard)
        mine = [j for j in J.values() if j["stem"] == stem]
        if any(j["state"] in ("run", "ext") for j in mine): continue
        waiting = [j for j in mine if j["state"] == "wait"]
        if any(ready(j) for j in waiting): continue
        blocked = [j for j in waiting if any(not d.startswith(("job:", "ok:")) and not os.path.exists(d) for d in j["deps"])
                   and all(ended(d[4:]) for d in j["deps"] if d.startswith("job:"))]
        if len(blocked) != len(waiting): continue                # still waits on jobs of other files
        for j in blocked:
            log(stem, f"skip  {j['id']}: dependencies never met {[d for d in j['deps'] if not d.startswith('job:') and not os.path.exists(d)]}")
            j["state"] = "failed"
        log(stem, "queue finished"); FIN.add(stem)
    if not A.watch and len(FIN) == len({j['stem'] for j in J.values()}): break
    time.sleep(20)
