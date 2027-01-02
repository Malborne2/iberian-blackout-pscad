"""Dry check of the clean-up (claude-main 2027-01-02): with CLEANUP_LIST set, every folder on that delete list looks absent to Python
(listing, stat, open), and each access to a folder of claude-main is written to CLEANUP_TRACE. Nothing on disk changes."""
import builtins, os, sys
LIST = os.environ.get("CLEANUP_LIST")
if LIST:
    ROOT = "c:\\pscad_work\\claude-main\\"
    HID = {l.split("\t")[1].lower() for l in open(LIST, encoding="utf-8").read().splitlines()[1:]}
    TRACE = os.open(os.environ["CLEANUP_TRACE"], os.O_WRONLY | os.O_APPEND | os.O_CREAT); seen = set()
    def top(p):
        try: q = os.path.abspath(os.fsdecode(p)).lower()
        except (TypeError, ValueError): return None
        if not q.startswith(ROOT): return None
        a = q[len(ROOT):].split("\\")
        return ROOT + "\\".join(a[:2] if a[0] == "v2_runs" else a[:1])
    def hidden(p, what):
        if isinstance(p, int): return False
        t = top(p)
        if t is None: return False
        h = t in HID
        if (t, h) not in seen: seen.add((t, h)); os.write(TRACE, f"{'HIDDEN' if h else 'used'}\t{t}\t{what}\t{os.path.basename(sys.argv[0]) if sys.argv else ''}\n".encode())
        return h
    def guard(fn, what):
        def f(p, *a, **k):
            if hidden(p, what): raise FileNotFoundError(2, "hidden by clean-up dry check", str(p))
            return fn(p, *a, **k)
        return f
    def test(fn, what):
        def f(p, *a, **k): return False if hidden(p, what) else fn(p, *a, **k)
        return f
    import io, genericpath, ntpath
    builtins.open = io.open = guard(io.open, "open")
    os.stat = guard(os.stat, "stat"); os.lstat = guard(os.lstat, "stat")
    for m in (os.path, ntpath, genericpath):
        for n in ("exists", "isdir", "isfile"):
            if hasattr(m, n): setattr(m, n, test(getattr(m, n), n))
    _ls, _sd = os.listdir, os.scandir
    def listdir(p="."):
        if hidden(p, "listdir"): raise FileNotFoundError(2, "hidden by clean-up dry check", str(p))
        return [n for n in _ls(p) if not hidden(os.path.join(os.fsdecode(p), n), "listed")] if top(os.path.join(os.fsdecode(p), "x")) else _ls(p)
    class Scan(list):
        def __enter__(s): return s
        def __exit__(s, *a): return False
        def close(s): pass
        def __iter__(s): return list.__iter__(s)
    def scandir(p="."):
        if hidden(p, "scandir"): raise FileNotFoundError(2, "hidden by clean-up dry check", str(p))
        with _sd(p) as it: L = [e for e in it if e.path.count(os.sep) > 4 or not hidden(e.path, "listed")]
        return Scan(L)
    os.listdir, os.scandir = listdir, scandir
    # safety: nothing under claude-main is written, removed or renamed outside drycheck (except the refusal list), and no run is started
    import subprocess
    SAFE = ROOT + "drycheck"
    def outside(p):
        try: q = os.path.abspath(os.fsdecode(p)).lower()
        except (TypeError, ValueError): return False
        return q.startswith(ROOT) and not q.startswith(SAFE) and not q.endswith("_refused.json")
    def audit(ev, args):
        bad = None
        if ev == "open" and not isinstance(args[0], int) and (any(c in str(args[1] or "") for c in "wax+") or (args[2] or 0) & (os.O_WRONLY | os.O_RDWR)) and outside(args[0]) and args[0] != os.environ["CLEANUP_TRACE"]: bad = args[0]
        elif ev in ("os.remove", "os.rmdir", "os.mkdir", "shutil.rmtree", "os.truncate") and outside(args[0]): bad = args[0]
        elif ev == "os.rename" and (outside(args[0]) or outside(args[1])): bad = args[1]
        elif ev == "subprocess.Popen" and any(x in str(args[1]).lower() for x in ("run_v2.py", "pscad.exe")): bad = "a run: " + str(args[1])[:120]
        if bad: raise PermissionError(f"clean-up dry check: refused {ev} {bad}")
    sys.addaudithook(audit)
