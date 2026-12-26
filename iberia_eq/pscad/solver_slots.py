r"""Machine-wide PSCAD solver slots (S36 sec 51). The Educational licence runs at most 8 solvers; a 9th is refused after a clean compile.
Counting only live solvers races: two runs that are both building see the same free slot. So every launcher takes a slot file under a lock
before its PSCAD launch and keeps it until it exits:
    C:\PSCAD_work\solver_slots\<pid>.slot   (text: the build folder of the run)
Busy slots = live slot files (owner PID alive) + live solvers (executables under C:\PSCAD_work) whose folder no slot file claims.
Stale slot files (owner PID gone) are removed under the lock. Used by run_v2.py, bench_run.py and wait_solver.py.
usage (library): from solver_slots import acquire, busy;  acquire(build_dir, log=print)  -> True once a slot is held (released at exit)
Build ahead (S36 sec 96, owner): acquire_or_prebuild(build_dir) takes a slot if one is free, else, if no other run holds the build-ahead
token (C:\PSCAD_work\solver_slots\<pid>.pre), takes the token and returns "pre": the run builds now and calls acquire() before its solver
starts (the token is dropped when the slot is taken). At most one run is built ahead; a .pre file is not a busy slot.
"""
import atexit, os, subprocess, time
DIR = os.environ.get("PSCAD_SLOTS", r"C:\PSCAD_work\solver_slots"); LOCK = os.path.join(DIR, ".lock"); MAXN = int(os.environ.get("PSCAD_SLOTS_MAX") or (open(os.path.join(DIR, "MAX")).read().strip() if os.path.exists(os.path.join(DIR, "MAX")) else "8"))   # S36 sec 96: <DIR>\MAX caps the solvers without restarts
SCOPE = os.environ.get("PSCAD_SLOTS_SCOPE", "C:\\PSCAD_work\\*")   # S36 sec 96: tests count only their own solvers
_mine = []

def cap(maxn=None):
    """S36 sec 96: the solver cap, read at every check (env PSCAD_SLOTS_MAX, else <DIR>\\MAX, else 8), unless a caller fixes it."""
    if maxn: return maxn
    try: return int(os.environ.get("PSCAD_SLOTS_MAX") or open(os.path.join(DIR, "MAX")).read().strip())
    except (OSError, ValueError): return 8

PRI = False; _PRI_NAME = None                                            # S36 sec 97: a run whose work folder is named in <DIR>\PRIORITY (one name per line) goes first

def _is_pri(build_dir):
    try: names = {x.strip().lower() for x in open(os.path.join(DIR, "PRIORITY")) if x.strip()}
    except OSError: return False
    parts = [x.lower() for x in os.path.normpath(os.path.abspath(build_dir)).split(os.sep)]
    global _PRI_NAME; _PRI_NAME = next((n for n in names if any(x.startswith(n) for x in parts)), None)   # sec 105: prefix (v76p4n -> v76p4nk, v76p4nkg)
    return _PRI_NAME is not None

def _want(on):
    p = os.path.join(DIR, f"{os.getpid()}.wantp")
    if on and PRI: open(p, "w").write("1")
    elif not on:
        try: os.remove(p)
        except OSError: pass

def _others_want():
    n = 0
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:
        if f.endswith(".wantp"):
            try: pid = int(f[:-6])
            except ValueError: continue
            if pid != os.getpid() and _alive(pid): n += 1
            elif pid != os.getpid():
                try: os.remove(os.path.join(DIR, f))
                except OSError: pass
    return n

# S36 sec 105 (owner: P4 above every other run in all its stages): a priority chain keeps its seat between stages. When a run named in
# PRIORITY releases its slot, it leaves <DIR>\reserve_<name> (expiry time) for RES_MIN min; the reservation counts as a busy slot for every
# other run and is taken over by the next run of the same name. It ends when the name leaves PRIORITY or the time runs out.
RES_MIN = 30
def _pri_names():
    try: return {x.strip().lower() for x in open(os.path.join(DIR, "PRIORITY")) if x.strip()}
    except OSError: return set()

def _reservations(build_dir=None):
    """(reservations held for others, name of one this build_dir may take over or None); drops expired / no longer priority ones."""
    names = _pri_names(); others = 0; mine = None
    parts = [x.lower() for x in os.path.normpath(os.path.abspath(build_dir)).split(os.sep)] if build_dir else []
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:
        if not f.startswith("reserve_"): continue
        nm = f[8:].lower(); p = os.path.join(DIR, f)
        try: exp = float(open(p).read().strip() or 0)
        except (OSError, ValueError): exp = 0
        if nm not in names or exp < time.time():
            try: os.remove(p)
            except OSError: pass
        elif any(x.startswith(nm) for x in parts) and mine is None: mine = f
        else: others += 1
    return others, mine

def reserve(name, minutes=RES_MIN):
    open(os.path.join(DIR, f"reserve_{name.lower()}"), "w").write(str(time.time() + 60 * minutes))

def _alive(pid):
    try:
        import psutil; return psutil.pid_exists(pid)
    except ImportError:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True); return str(pid) in r.stdout

def _solver_dirs():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | ?{ $_.ExecutablePath -like '" + SCOPE + "' } | %{ $_.ExecutablePath }"], capture_output=True, text=True)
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
    if _mine and PRI and _PRI_NAME:                    # sec 105: hand the seat to the chain's next stage
        try: reserve(_PRI_NAME)
        except OSError: pass
    for p in _mine:
        try: os.remove(p)
        except OSError: pass
    _mine.clear()

def acquire(build_dir, maxn=None, timeout=3600, poll=20, log=print):
    """Wait (at most timeout s) for a free solver slot and hold it until this process exits. Returns False on timeout."""
    t0 = time.time(); said = -1
    global PRI; PRI = _is_pri(build_dir); _want(True); atexit.register(_want, False)
    while True:
        if _lock():
            try:
                ro_, rm_ = _reservations(build_dir); n = busy(clean=True) + ro_; mx = cap(maxn)
                if rm_ or (n < mx and (PRI or not _others_want())):
                    if rm_:
                        try: os.remove(os.path.join(DIR, rm_)); log(f"reserved seat of the priority chain taken over ({rm_})")
                        except OSError: pass
                    p = os.path.join(DIR, f"{os.getpid()}.slot"); open(p, "w", encoding="utf-8").write(os.path.abspath(build_dir)); _mine.append(p)
                    _want(False); atexit.register(release); log(f"solver slot taken ({n + 1}/{mx} busy incl. this run)"); return True
            finally: _unlock()
        w = int((time.time() - t0) // 600)
        if w != said: said = w; log(f"{cap(maxn)} solver slots busy (running or building): waiting for a free slot ({(time.time() - t0) / 60:.0f} min)")
        if time.time() - t0 > timeout: return False
        time.sleep(poll)

def _pres(clean=False):
    out = []
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:
        if not f.endswith(".pre"): continue
        try: pid = int(f[:-4])
        except ValueError: continue
        if _alive(pid): out.append(pid)
        elif clean:
            try: os.remove(os.path.join(DIR, f))
            except OSError: pass
    return out

def drop_pre():
    try: os.remove(os.path.join(DIR, f"{os.getpid()}.pre"))
    except OSError: pass

def acquire_or_prebuild(build_dir, maxn=None, timeout=4 * 3600, poll=20, log=print):
    """S36 sec 96: 'slot' when a solver slot is held (as acquire), 'pre' when this run holds the build-ahead token, None on timeout."""
    t0 = time.time(); said = -1
    global PRI; PRI = _is_pri(build_dir); _want(True); atexit.register(_want, False)
    while True:
        if _lock():
            try:
                ro_, rm_ = _reservations(build_dir); n = busy(clean=True) + ro_; mx = cap(maxn)
                if rm_ or (n < mx and (PRI or not _others_want())):
                    if rm_:
                        try: os.remove(os.path.join(DIR, rm_)); log(f"reserved seat of the priority chain taken over ({rm_})")
                        except OSError: pass
                    p = os.path.join(DIR, f"{os.getpid()}.slot"); open(p, "w", encoding="utf-8").write(os.path.abspath(build_dir)); _mine.append(p)
                    _want(False); atexit.register(release); log(f"solver slot taken ({n + 1}/{mx} busy incl. this run)"); return "slot"
                if not [x for x in _pres(clean=True) if x != os.getpid()]:
                    p = os.path.join(DIR, f"{os.getpid()}.pre"); open(p, "w", encoding="utf-8").write(os.path.abspath(build_dir))
                    _want(False); atexit.register(drop_pre); log(f"{cap(maxn)} solver slots busy: build-ahead token taken (this run builds now, starts its solver when a slot frees)"); return "pre"
            finally: _unlock()
        w = int((time.time() - t0) // 600)
        if w != said: said = w; log(f"{cap(maxn)} solver slots busy and a run is already built ahead: waiting ({(time.time() - t0) / 60:.0f} min)")
        if time.time() - t0 > timeout: return None
        time.sleep(poll)
