"""Extra stop rule from the paper session (2026-12-30) for the P10 800 Mvar chain: stop its K run if the machine frequency spread
stays above 40 mHz for more than 3 s after r 15 (t 27). On top of run_guard.py; stops only runs whose tag is given.
usage: python spread_watch.py <run tag> [--check run.log ...]        (agent claude-main)"""
import os, re, subprocess, sys, time
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def check(path, lim=40.0, hold=3.0, t0=27.0):
    start = None; top = 0.0
    for m in re.finditer(r"health: t = ([\d.]+) s, machine frequency spread ([\d.]+) mHz", open(path, errors="ignore").read()):
        t, s = float(m[1]), float(m[2])
        if t <= t0: continue
        top = max(top, s)
        if s <= lim: start = None; continue
        start = t if start is None else start
        if t - start > hold: return t, top
    return None, top
def procs():
    ps = ("Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | ForEach-Object { \"$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.CommandLine)\" }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    return [(int(p[0]), int(p[1]), p[2]) for p in (ln.split("\t", 2) for ln in out.splitlines()) if len(p) == 3 and p[0].isdigit()]
MEASURE_G = r"v112(?:gfm34|gfm|p1|p4e|p4|p7|p3f|p10s800|p2r|p5)F?(?:_\d+)?geb"
def stop(P, pid, ppid, tag, t, top):
    drv = next((cl for p, _, cl in P if p == ppid), "")
    tgt = ppid if re.search(r"stage_variant\.py|make_stagec\.py|build_rt\.py", drv) else pid
    print(f"{time.strftime('%H:%M:%S')} {tag}: spread above 40 mHz for more than 3 s at t {t} (max {top} mHz) -> stopping PID {tgt} tree", flush=True)
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(tgt)], capture_output=True)
def watch_measure_g():
    """Every live measure G run: the guard only logs their trips (Granada staying connected is a result), so the spread stop is applied here."""
    print("spread_watch: measure G runs", flush=True)
    while True:
        P = procs()
        for pid, ppid, cl in P:
            m = re.search(rf"run_v2\.py\"?\s+({MEASURE_G})(\s|$)", cl)
            if not m: continue
            log = os.path.join(RUNS, m[1], "run.log")
            t, top = check(log) if os.path.exists(log) else (None, 0.0)
            if t is not None: stop(P, pid, ppid, m[1], t, top)
        time.sleep(30)
if __name__ == "__main__":
    tag = sys.argv[1]
    if tag == "measure-g": watch_measure_g()
    if "--check" in sys.argv:
        for p in sys.argv[sys.argv.index("--check") + 1:]: print(p, check(p))
        sys.exit(0)
    log, seen = os.path.join(RUNS, tag, "run.log"), False
    print("spread_watch:", tag, flush=True)
    while True:
        P = procs(); run = next(((p, pp) for p, pp, cl in P if re.search(rf"run_v2\.py\"?\s+{re.escape(tag)}(\s|$)", cl)), None)
        if run:
            seen = True
            t, top = check(log) if os.path.exists(log) else (None, 0.0)
            if t is not None:
                pid, ppid = run; drv = next((cl for p, _, cl in P if p == ppid), "")
                tgt = ppid if re.search(r"stage_variant\.py|make_stagec\.py|build_rt\.py", drv) else pid
                print(f"{time.strftime('%H:%M:%S')} {tag}: spread above 40 mHz for more than 3 s at t {t} (max {top} mHz) -> stopping PID {tgt} tree", flush=True)
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(tgt)], capture_output=True); sys.exit(3)
        elif seen:
            t, top = check(log); print(f"{tag}: run ended, rule {'violated at t %s' % t if t else 'not violated'}, max spread after r 15 {top} mHz"); sys.exit(0)
        time.sleep(30)
