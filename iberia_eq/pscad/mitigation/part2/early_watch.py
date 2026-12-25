r"""Rule 4 of the owner's checks (2026-12-25, via the paper session): judge a RUNNING Part II case with early_check.py once its record passes --by,
and stop it at once if the measure did nothing or the voltage oscillates (about 13 minutes instead of 2 hours).
usage: python early_watch.py --name <run name, e.g. v68limP6aT_1200> --control v68limD0K_0c [--by 79.5] [--allow ...] [--nostop]
Waits for the run_v2.py supervisor of <name>c and for the record (C:\PSCAD_work\claude-main\<name>\v2.gf81_x86) to pass r --by + 0.1, then
runs early_check.py on it. Exit 0 / OK: nothing done. Flagged (NO EFFECT, OSCILLATION, GROWING, SETTINGS): stops the supervisor tree (by PID),
appends a WAKE line to events.log and exits 1. A record that ends before --by (the run ended or was stopped) exits 2 without action.
"""
import argparse, os, re, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--control", required=True); ap.add_argument("--by", type=float, default=79.5)
ap.add_argument("--allow", nargs="*", default=[]); ap.add_argument("--nostop", action="store_true"); A = ap.parse_args()
B = os.path.join(ROOT, A.name, "v2.gf81_x86"); tag = A.name + "c"
def ps(c): return subprocess.run(["powershell", "-NoProfile", "-Command", c], capture_output=True, text=True).stdout
def sup():
    o = ps("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    m = [l.split("\t")[0] for l in o.splitlines() if re.search(rf"run_v2\.py\s+{re.escape(tag)}\s", l)]; return int(m[0]) if m else None
T_SUP = [0.0]
def last_t():
    try:
        if T_SUP[0] and os.path.getmtime(os.path.join(B, "v2_01.out")) < T_SUP[0] + 20: return None   # sec 72: stale output of an earlier attempt
        import glob; ts_ = []                                     # sec 72: the lowest last time over all output files
        for f_ in glob.glob(os.path.join(B, "v2_*.out")):
            with open(f_, "rb") as fh: fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 6000)); ts_.append(float(fh.read().decode(errors="replace").strip().split("\n")[-2].split()[0]))
        return min(ts_) if ts_ else None
    except Exception: return None
def event(msg):
    with open(os.path.join(H, "events.log"), "a", encoding="utf-8") as f: f.write(time.strftime("%m-%d %H:%M") + " WAKE " + msg + "\n")
pid = None
while (lt := last_t()) is None or lt < A.by + 12.0 + 0.1:
    pid = sup() or pid
    if pid and not T_SUP[0]:
        import psutil; T_SUP[0] = psutil.Process(pid).create_time()
    if pid is None and lt is not None and time.time() - os.path.getmtime(os.path.join(B, "v2_01.out")) > 300: print("run ended before --by"); sys.exit(2)
    time.sleep(30)
pid = sup() or pid
r = subprocess.run([sys.executable, os.path.join(H, "early_check.py"), os.path.join(ROOT, A.name), "--control", A.control, "--by", str(A.by)] + (["--allow"] + A.allow if A.allow else []), capture_output=True, text=True)
out = (r.stdout + r.stderr).strip(); print(out)
if r.returncode == 1:                                             # sec 72: confirm from a fresh read 60 s later before stopping
    time.sleep(60); r = subprocess.run(r.args, capture_output=True, text=True); out = (r.stdout + r.stderr).strip(); print("re-read:", out)
if r.returncode == 1:
    if pid and not A.nostop: subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    event(f"early_check flagged {A.name} at r {A.by} ({'stopped' if pid and not A.nostop else 'not stopped'}): " + " | ".join(l for l in out.splitlines() if l.strip())[-300:])
    sys.exit(1)
sys.exit(0 if r.returncode == 0 else 2)
