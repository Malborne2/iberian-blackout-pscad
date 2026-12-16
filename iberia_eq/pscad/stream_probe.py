"""A/B test (S34 sec 122): does turning off the solver->PSCAD channel stream (send_output_ch + animation) cut the PSCAD
host CPU, change the solver speed, or change the .out results?

Copies a small case (default C:\\PSCAD_work\\tst_logic) to <root>\\strm_on and <root>\\strm_off, runs each with
run_v2.py --stream on|off (one after the other, same CPU), samples the CPU time of the run's PSCAD.exe host and its
v2.exe while the solver lives, then compares every .out file of the two runs.

usage: python iberia_eq\\pscad\\stream_probe.py [--case C:\\PSCAD_work\\tst_logic] [--dur 0.5] [--cpu 12]
                                               [--root C:\\PSCAD_work\\claude-main]
Output: iberia_eq/pscad/logs_s34/stream_probe.txt
"""
import argparse, glob, os, shutil, subprocess, sys, threading, time
import numpy as np, psutil

ap = argparse.ArgumentParser(); ap.add_argument("--case", default=r"C:\PSCAD_work\tst_logic")
ap.add_argument("--dur", type=float, default=0.5); ap.add_argument("--cpu", default="12")
ap.add_argument("--root", default=r"C:\PSCAD_work\claude-main"); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "logs_s34", "stream_probe.txt"); res = []


def watch(work, st):
    """Find this run's v2.exe, then its PSCAD.exe ancestor; integrate both CPU times while the solver lives."""
    exe = os.path.normcase(os.path.join(work, "v2.gf81_x86", "v2.exe"))
    while not st.get("stop"):
        for p in psutil.process_iter(["name", "exe"]):
            if (p.info["name"] or "").lower() == "v2.exe" and os.path.normcase(p.info["exe"] or "") == exe:
                host = next((q for q in p.parents() if q.name().lower() == "pscad.exe"), None)
                t0 = time.time(); h0 = sum(host.cpu_times()[:2]) if host else 0; s0 = sum(p.cpu_times()[:2])
                h1, s1 = h0, s0
                while p.is_running() and p.status() != psutil.STATUS_ZOMBIE:
                    try: h1 = sum(host.cpu_times()[:2]) if host else 0; s1 = sum(p.cpu_times()[:2])
                    except psutil.Error: break
                    time.sleep(1)
                st.update(wall=time.time() - t0, host=h1 - h0, solver=s1 - s0); return
        time.sleep(1)


for mode in ("on", "off"):
    work = os.path.join(A.root, f"strm_{mode}")
    if os.path.isdir(work): shutil.rmtree(work)
    shutil.copytree(A.case, work, ignore=shutil.ignore_patterns("*.out", "*.psout", "*.exe", "*.obj", "*.o"))
    st = {}; th = threading.Thread(target=watch, args=(work, st), daemon=True); th.start()
    cmd = [sys.executable, os.path.join(HERE, "run_v2.py"), f"strm_{mode}", "--dur", str(A.dur), "--work", work,
           "--stream", mode, "--affinity", A.cpu, "--gui-affinity", "8-23", "--no-health", "--no-balance"]
    rc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True); st["stop"] = 1; th.join(5)
    sp = [l for l in rc.stdout.splitlines() if "solver speed" in l]
    res.append((mode, rc.returncode, st, sp[-1] if sp else "no speed line", work))

lines = []
for mode, rcode, st, sp, work in res:
    w = st.get("wall") or float("nan")
    lines.append(f"stream {mode}: exit {rcode}; solver life {w:.0f} s; host {st.get('host', float('nan')) / w:.2f} cores; "
                 f"solver {st.get('solver', float('nan')) / w:.2f} cores; {sp.strip()}")
fo = {m: sorted(glob.glob(os.path.join(r"C:\PSCAD_work\v2_runs", f"strm_{m}", "*.out"))) for m, _, _, _, w in res}   # run_v2 moves the .out files
on, off = fo.get("on", []), fo.get("off", [])
lines.append(f".out files: on {len(on)}, off {len(off)}")
dmax = 0.0
for a, b in zip(on, off):
    try:
        x, y = np.loadtxt(a), np.loadtxt(b); n = min(len(x), len(y)); dmax = max(dmax, float(np.abs(x[:n] - y[:n]).max()))
        if len(x) != len(y): lines.append(f"  {os.path.basename(a)}: rows {len(x)} vs {len(y)}")
    except Exception as e: lines.append(f"  {os.path.basename(a)}: {e}")
lines.append(f"max |on - off| over all .out samples: {dmax:.3g}")
os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
