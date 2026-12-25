r"""Machine-wide PSCAD solver slots (S36 sec 51). The Educational licence runs at most 8 solvers; a 9th is refused after a clean compile.
Counting only live solvers races: two runs that are both building see the same free slot. So every launcher takes a slot file under a lock
before its PSCAD launch and keeps it until it exits:
    C:\PSCAD_work\solver_slots\<pid>.slot   (text: the build folder of the run)
Busy slots = live slot files (owner PID alive) + live solvers (executables under C:\PSCAD_work) whose folder no slot file claims.
Stale slot files (owner PID gone) are removed under the lock. Used by run_v2.py, bench_run.py and wait_solver.py.
usage (library): from solver_slots import acquire, busy;  acquire(build_dir, log=print)  -> True once a slot is held (released at exit)
"""
import atexit, os, subprocess, time
DIR = os.environ.get("PSCAD_SLOTS", r"C:\PSCAD_work\solver_slots"); LOCK = os.path.join(DIR, ".lock"); MAXN = 8
_mine = []

def _alive(pid):
    try:
        import psutil; return psutil.pid_exists(pid)
    except ImportError:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True); return str(pid) in r.stdout

def _solver_dirs():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | ?{ $_.ExecutablePath -like 'C:\\PSCAD_work\\*' } | %{ $_.ExecutablePath }"], capture_output=True, text=True)
    return [os.path.normcase(os.path.dirname(x.strip())) for x in r.stdout.splitlines() if x.strip()]

def _slots(clean=False):
    out = {}
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:
        if not f.endswith(".slot"): continue
        p = os.path.join(DIR, f)
        try: pid = int(f[:-5]); bd = os.path.normcase(open(p, encoding="utf-8").read().strip())
        except (ValueError, OSError): continue
        if _alive(pid): out[pid] = bd
        elif clean:
            try: os.remove(p)
            except OSError: pass
    return out

def busy(clean=False):
    s = _slots(clean); claimed = set(s.values())
    return len(s) + sum(1 for d in _solver_dirs() if d not in claimed)

def _lock(timeout=120):
    os.makedirs(DIR, exist_ok=True); t0 = time.time()
    while True:
        try: fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return True
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(LOCK) > 60: os.remove(LOCK); continue          # a crashed holder
            except OSError: pass
            if time.time() - t0 > timeout: return False
            time.sleep(1)

def _unlock():
    try: os.remove(LOCK)
    except OSError: pass

def release():
    for p in _mine:
        try: os.remove(p)
        except OSError: pass
    _mine.clear()

def acquire(build_dir, maxn=MAXN, timeout=3600, poll=20, log=print):
    """Wait (at most timeout s) for a free solver slot and hold it until this process exits. Returns False on timeout."""
    t0 = time.time(); said = -1
    while True:
        if _lock():
            try:
                n = busy(clean=True)
                if n < maxn:
                    p = os.path.join(DIR, f"{os.getpid()}.slot"); open(p, "w", encoding="utf-8").write(os.path.abspath(build_dir)); _mine.append(p)
                    atexit.register(release); log(f"solver slot taken ({n + 1}/{maxn} busy incl. this run)"); return True
            finally: _unlock()
        w = int((time.time() - t0) // 600)
        if w != said: said = w; log(f"{maxn} solver slots busy (running or building): waiting for a free slot ({(time.time() - t0) / 60:.0f} min)")
        if time.time() - t0 > timeout: return False
        time.sleep(poll)
