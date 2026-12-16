"""Keep every PSCAD solver (v2.exe) on its own core, long runs on the fast cores.

Each queue runner handed out CPUs from its own list, so solvers from parallel queues all landed on cpu 0 (S34 sec 118).
This guard checks every --every s, machine-wide (any runner, any agent):
  1. every solver gets its own logical CPU (one per physical core: SMT siblings are adjacent on this machine);
  2. priority (sec 120): long runs (stage A / B1 from build_rt, B2 from stage_variant) before short snapshot runs
     (stage C: make_stagec, relay_report_thr, approach_b_next, emergent; make_stagec --from b1 is a B1 restart: long), older start first within a class;
  3. the top-ranked solvers hold the fast cores (--fast, Zen 5), the rest the efficiency cores (--slow, Zen 5c).
     A fast core that frees up is taken at once by the best-ranked solver on a slow core; a new long run bumps the
     lowest-ranked short run on a fast core down to a slow core. Solvers of the same class are never swapped with each
     other (no churn). Moving a running solver changes only its speed, not its results.
The class comes from the command lines of the solver's ancestor processes (v2.exe <- cmd <- PSCAD <- python <- python).
  6. PSCAD.exe hosts started after the guard (or all, --cap-existing) are hard-capped at --host-cap cores (sec 127).
  5. every solver runs at priority High (owner, sec 126).
  4. PSCAD.exe host processes (~1.8 cores each while a run streams data) are kept on the efficiency cores (sec 121).
Log: iberia_eq/pscad/logs_s34/affinity_guard.log (one line per move).

usage: python iberia_eq\\pscad\\affinity_guard.py [--every 30] [--fast 0,2,4,6] [--slow 8,10,...,22] [--once] [--show]
"""
import argparse, json, os, subprocess, time

ap = argparse.ArgumentParser(); ap.add_argument("--every", type=float, default=30)
ap.add_argument("--fast", default="0,2,4,6"); ap.add_argument("--slow", default="8,10,12,14,16,18,20,22")
ap.add_argument("--once", action="store_true")
ap.add_argument("--host-cap", type=float, default=0.3)   # cores per PSCAD.exe host (job-object hard cap, sec 127); 0 = off
ap.add_argument("--cap-existing", action="store_true")   # also cap hosts that were running when the guard started
ap.add_argument("--show", action="store_true")
A = ap.parse_args(); FAST = [int(c) for c in A.fast.split(",")]; SLOW = [int(c) for c in A.slow.split(",")]
SHORT = ("make_stagec", "relay_report_thr", "approach_b_next", "emergent")
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs_s34", "affinity_guard.log")
PS = r"""$all = Get-CimInstance Win32_Process; $byId = @{}; foreach ($q in $all) { $byId[[int]$q.ProcessId] = $q }
$out = foreach ($p in ($all | Where-Object { $_.Name -eq 'v2.exe' })) {
  $c = $p; $anc = @(); for ($i = 0; $i -lt 6; $i++) { $c = $byId[[int]$c.ParentProcessId]; if (-not $c) { break }; $anc += [string]$c.CommandLine }
  $g = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
  if ($g) { [pscustomobject]@{ id = [int]$p.ProcessId; aff = [int64]$g.ProcessorAffinity; t = $g.StartTime.Ticks;
            exe = [string]$p.ExecutablePath; anc = ($anc -join ' || ') } } }
@($out) | ConvertTo-Json -Compress"""


def log(s):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + s + "\n")


def procs():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True).stdout.strip()
    if not out: return []
    d = json.loads(out); d = d if isinstance(d, list) else [d]
    for p in d:
        py = next((a for a in p["anc"].split(" || ") if ".py" in a), "")   # nearest python launcher decides
        p["short"] = any(k in py for k in SHORT) and "--from b1" not in py and "--from a" not in py
        a = p["aff"]; p["cpu"] = a.bit_length() - 1 if a and not (a & (a - 1)) else None
        p["name"] = os.path.basename(os.path.dirname(os.path.dirname(p["exe"])))
    return [p for p in d if not p["name"].startswith(("hcap_", "strm_"))]   # A/B probes pin themselves (sec 126)


def pin(p, cpu, why):
    subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {p['id']}).ProcessorAffinity=[IntPtr]{1 << cpu}"],
                   capture_output=True)
    log(f"{p['name']} pid {p['id']} ({'short' if p['short'] else 'long'}) cpu {p['cpu']} -> {cpu}: {why}"); p["cpu"] = cpu


HOSTMASK = sum(1 << c for c in range(min(SLOW), 24))      # PSCAD.exe hosts: efficiency logicals only (sec 121)
PSH = ("Get-Process Pscad -ErrorAction SilentlyContinue | Where-Object { [int64]$_.ProcessorAffinity -ne %d } | "
       "ForEach-Object { $_.ProcessorAffinity = [IntPtr]%d; $_.Id }" % (HOSTMASK, HOSTMASK))


PRI = ("Get-Process v2 -ErrorAction SilentlyContinue | Where-Object { $_.PriorityClass -ne 'High' } | "
       "ForEach-Object { $_.PriorityClass = 'High'; $_.Id }")   # owner (sec 126): solvers always top priority. High, not
                                                              # RealTime: RealTime can starve input, disk and network threads


import ctypes
from ctypes import wintypes as _W
_k32 = ctypes.WinDLL("kernel32", use_last_error=True); _k32.CreateJobObjectW.restype = _W.HANDLE; _k32.OpenProcess.restype = _W.HANDLE
class _RATE(ctypes.Structure): _fields_ = [("ControlFlags", _W.DWORD), ("CpuRate", _W.DWORD)]
JOBS, SEEN0 = {}, None
CAPPED = os.path.join(os.path.dirname(LOG), "capped_hosts.txt")   # "<pid> <create time>" of every host capped (sec 128)                                        # host pid -> job handle (kept open); hosts present at start


def cap_host(pid, cores):
    """sec 127: hard-cap a PSCAD.exe host (busy-wait threads, ~1.9 cores) with a job object. Measured on tst_logic:
    host 1.89 -> 0.2-0.5 cores, solver 24-26 % faster, .out files identical (host_cap_probe.py)."""
    job = _k32.CreateJobObjectW(None, None)
    info = _RATE(0x1 | 0x4, max(1, int(round(cores / 24 * 10000))))
    h = _k32.OpenProcess(0x0100 | 0x0001 | 0x1000, False, pid)   # + QUERY_LIMITED_INFORMATION
    import psutil                                             # sec 128: never cap twice (a nested cap multiplies); every
    try: key = f"{pid} {psutil.Process(pid).create_time():.0f}"   # process here is already in some job, so the record
    except psutil.Error: key = str(pid)                        # file, not IsProcessInJob, says which hosts are capped
    done = set(open(CAPPED).read().split("\n")) if os.path.exists(CAPPED) else set()
    if key in done:
        if h: _k32.CloseHandle(_W.HANDLE(h))
        JOBS[pid] = None; log(f"PSCAD host {pid} capped earlier: left as is"); return
    ok = job and _k32.SetInformationJobObject(job, 15, ctypes.byref(info), ctypes.sizeof(info)) and h and _k32.AssignProcessToJobObject(job, h)
    if h: _k32.CloseHandle(h)
    if ok: JOBS[pid] = job; log(f"PSCAD host {pid} capped at {cores} core"); open(CAPPED, "a").write(key + "\n")
    else: log(f"PSCAD host {pid}: cap failed ({ctypes.get_last_error()})"); JOBS[pid] = None


def hosts():                                                  # each PSCAD.exe host burns ~1.8 cores while its run streams data;
    import psutil                                             # sec 128: hosts on efficiency logicals minus every physical
    busy = set()                                              # core a solver uses (both SMT threads), so no host thread
    for q in psutil.process_iter(["name"]):                   # shares a core with a solver
        if (q.info["name"] or "").lower() == "v2.exe":
            try: busy |= {c & ~1 for c in q.cpu_affinity()} | {c | 1 for c in q.cpu_affinity()}
            except psutil.Error: pass
    want = [c for c in range(min(SLOW), 24) if c not in busy] or list(range(min(SLOW), 24))
    moved = []
    for q in psutil.process_iter(["name"]):
        if (q.info["name"] or "").lower() == "pscad.exe":
            try:
                if sorted(q.cpu_affinity()) != want: q.cpu_affinity(want); moved.append(str(q.pid))
            except psutil.Error: pass
    if moved: log(f"PSCAD hosts {' '.join(moved)} -> cpus {want[0]}-{want[-1]} minus solver cores ({len(want)} cpus)")
    global SEEN0
    now = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "pscad.exe"}
    if SEEN0 is None: SEEN0 = set() if A.cap_existing else now
    if A.host_cap > 0:
        for pid in now - SEEN0 - set(JOBS):
            try:                                              # only hosts that drive a solver (an idle PSCAD is left alone)
                if any(c.name().lower() == "v2.exe" for c in psutil.Process(pid).children(recursive=True)): cap_host(pid, A.host_cap)
            except psutil.Error: pass
    for pid in [k for k in JOBS if k not in now]: JOBS.pop(pid)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", PRI], capture_output=True, text=True).stdout.split()
    if r: log(f"solvers {' '.join(r)} -> priority High")  # unpinned, they land on the fast cores' SMT siblings


def step():
    hosts()
    P = sorted(procs(), key=lambda p: (p["short"], p["t"]))     # rank: long first, then older first
    seen = set()
    for p in P:                                                   # shared or multi-CPU masks are unplaced
        if p["cpu"] is None or p["cpu"] in seen or p["cpu"] not in FAST + SLOW: p["cpu"] = None
        else: seen.add(p["cpu"])
    want_fast = P[:len(FAST)]
    free = lambda pool: [c for c in pool if c not in {q["cpu"] for q in P}]
    # demote: a fast-core holder outside the top group, only if someone of a better class (long vs short) wants in
    for p in [q for q in P if q["cpu"] in FAST and q not in want_fast]:
        if any(w["cpu"] not in FAST and w["short"] < p["short"] for w in want_fast) and free(SLOW):
            pin(p, free(SLOW)[0], "bumped by a long run")
    # promote / place: top group onto free fast cores, everyone else unplaced onto slow cores
    for p in want_fast:
        if p["cpu"] not in FAST and free(FAST): pin(p, free(FAST)[0], "fast core free" if p["cpu"] is not None else "unplaced")
    for p in P:
        if p["cpu"] is None:
            c = (free(FAST) or free(SLOW) or [None])[0]
            if c is None: log(f"no free cpu for {p['name']} pid {p['id']}"); continue
            pin(p, c, "unplaced")
    if A.show:
        for p in P: print(f"{p['name']:12s} pid {p['id']:6d} {'short' if p['short'] else 'long ':5s} cpu {p['cpu']}")


while True:
    try: step()
    except Exception as e: log(f"error: {e}")
    if A.once: break
    time.sleep(A.every)
