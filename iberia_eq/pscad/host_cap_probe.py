"""Test (S34 sec 126): can the PSCAD.exe host of a run be CPU-capped (Windows job object, hard cap) without slowing
its solver or changing results? Each host spins ~1.7 cores in busy-wait threads (sec 121-125).

For each cap in --caps (cores; 0 = no cap) a fresh copy of the test case (default C:\\PSCAD_work\\tst_logic) is run
with run_v2.py (solver pinned to --cpu, window to 8-23). A watcher finds the run's v2.exe, puts its PSCAD.exe ancestor
in a job object with JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP (rate = cap / logical CPUs), and integrates host and solver
CPU while the solver lives. Results: host cores, solver cores, run_v2 solver speed, and every .out file vs the no-cap run.

usage: python iberia_eq\\pscad\\host_cap_probe.py [--caps 0,0.5,0.2] [--dur 0.5] [--cpu 12]
Output: iberia_eq/pscad/logs_s34/host_cap_probe.txt
"""
import argparse, ctypes, glob, os, shutil, subprocess, sys, threading, time
from ctypes import wintypes as W
import numpy as np, psutil

ap = argparse.ArgumentParser(); ap.add_argument("--case", default=r"C:\PSCAD_work\tst_logic")
ap.add_argument("--caps", default="0,0.5,0.2"); ap.add_argument("--dur", type=float, default=0.5)
ap.add_argument("--cpu", default="12"); ap.add_argument("--root", default=r"C:\PSCAD_work\claude-main"); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
OUT = os.path.join(HERE, "logs_s34", "host_cap_probe.txt"); LOG = []
def L(s):
    print(s, flush=True); LOG.append(s); os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, "w").write("\n".join(LOG) + "\n")

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
class CPURATE(ctypes.Structure): _fields_ = [("ControlFlags", W.DWORD), ("CpuRate", W.DWORD)]
k32.CreateJobObjectW.restype = W.HANDLE; k32.OpenProcess.restype = W.HANDLE


def cap_process(pid, cores):
    """Hard-cap pid to `cores` of the machine with a job object; returns the job handle (keep it open)."""
    job = k32.CreateJobObjectW(None, None)
    info = CPURATE(0x1 | 0x4, max(1, int(round(cores / psutil.cpu_count() * 10000))))   # ENABLE | HARD_CAP; rate in 1/100 %
    if not k32.SetInformationJobObject(job, 15, ctypes.byref(info), ctypes.sizeof(info)):  # 15 = JobObjectCpuRateControlInformation
        raise OSError(f"SetInformationJobObject {ctypes.get_last_error()}")
    h = k32.OpenProcess(0x0100 | 0x0001, False, pid)                                       # SET_QUOTA | TERMINATE
    if not h or not k32.AssignProcessToJobObject(job, h): raise OSError(f"AssignProcessToJobObject {ctypes.get_last_error()}")
    k32.CloseHandle(h); return job


def watch(work, cap, st):
    exe = os.path.normcase(os.path.join(work, "v2.gf81_x86", "v2.exe"))
    while not st.get("stop"):
        for p in psutil.process_iter(["name", "exe"]):
            if (p.info["name"] or "").lower() == "v2.exe" and os.path.normcase(p.info["exe"] or "") == exe:
                host = next((q for q in p.parents() if q.name().lower() == "pscad.exe"), None)
                if host and cap > 0:
                    try: st["job"] = cap_process(host.pid, cap)
                    except OSError as e: st["err"] = str(e)
                time.sleep(5)                                   # let the cap act before measuring
                t0 = time.time(); h0 = sum(host.cpu_times()[:2]) if host else 0; s0 = sum(p.cpu_times()[:2]); h1, s1 = h0, s0
                while p.is_running() and p.status() != psutil.STATUS_ZOMBIE:
                    try: h1 = sum(host.cpu_times()[:2]) if host else 0; s1 = sum(p.cpu_times()[:2])
                    except psutil.Error: break
                    time.sleep(1)
                st.update(wall=time.time() - t0, host=h1 - h0, solver=s1 - s0); return
        time.sleep(1)


res = []
for cap in [float(c) for c in A.caps.split(",")]:
    tag = f"hcap_{int(cap * 100):03d}"; work = os.path.join(A.root, tag)
    if os.path.isdir(work): shutil.rmtree(work)
    shutil.copytree(A.case, work, ignore=shutil.ignore_patterns("*.out", "*.psout", "*.exe", "*.obj", "*.o"))
    st = {}; th = threading.Thread(target=watch, args=(work, cap, st), daemon=True); th.start()
    rc = subprocess.run([sys.executable, os.path.join(HERE, "run_v2.py"), tag, "--dur", str(A.dur), "--work", work,
                         "--affinity", A.cpu, "--gui-affinity", "8-23", "--no-health", "--no-balance"],
                        cwd=ROOT, capture_output=True, text=True)
    st["stop"] = 1; th.join(5)
    sp = next((l.strip() for l in reversed(rc.stdout.splitlines()) if "solver speed" in l), "no speed line")
    w = st.get("wall") or float("nan")
    L(f"cap {cap:.2f} core: exit {rc.returncode}{' ' + st['err'] if 'err' in st else ''}; solver life {w:.0f} s; "
      f"host {st.get('host', float('nan')) / w:.2f} cores; solver {st.get('solver', float('nan')) / w:.2f} cores; {sp}")
    res.append(tag)
ref = sorted(glob.glob(os.path.join(RUNS, res[0], "v2_*.out")))
for tag in res[1:]:
    o = sorted(glob.glob(os.path.join(RUNS, tag, "v2_*.out"))); d = 0.0; rows = None
    for x, y in zip(ref, o):
        try:
            X, Y = np.loadtxt(x), np.loadtxt(y); n = min(len(X), len(Y)); rows = (len(X), len(Y)); d = max(d, float(np.abs(X[:n] - Y[:n]).max()))
        except Exception as e: L(f"  {os.path.basename(y)}: {e}")
    L(f"{tag} vs {res[0]}: files {len(o)}/{len(ref)}, rows {rows}, max |diff| {d:.3g}")
