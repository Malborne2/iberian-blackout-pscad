"""Test (S34 sec 123): can the EMTDC solver v2.exe run without a PSCAD host (no ~1.7-core PSCAD.exe per run)?

Copies a finished, already-built test case (default <root>\\strm_off from stream_probe.py) to <root>\\strm_sa, writes a
run config without -host / -port (PSCAD's socket), starts v2.exe the way PSCAD's v2_<port>.bat does (gf81vars + v2.exe
-v5 -config), pinned to --cpu, with a --timeout. Reports exit code, wall time, solver CPU, the last lines of its output,
and compares every .out file with the reference run (C:\\PSCAD_work\\v2_runs\\strm_off) row by row.

usage: python iberia_eq\\pscad\\standalone_probe.py [--src C:\\PSCAD_work\\claude-main\\strm_off] [--cpu 12] [--timeout 900]
Output: iberia_eq/pscad/logs_s34/standalone_probe.txt
"""
import argparse, glob, os, shutil, subprocess, time
import numpy as np, psutil

ap = argparse.ArgumentParser(); ap.add_argument("--src", default=r"C:\PSCAD_work\claude-main\strm_off")
ap.add_argument("--ref", default=r"C:\PSCAD_work\v2_runs\strm_off"); ap.add_argument("--cpu", type=int, default=12)
ap.add_argument("--timeout", type=float, default=900); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "logs_s34", "standalone_probe.txt")
dst = os.path.join(os.path.dirname(A.src), "strm_sa")
if os.path.isdir(dst): shutil.rmtree(dst)
shutil.copytree(A.src, dst, ignore=shutil.ignore_patterns("*.out", "*.psout"))
B = os.path.join(dst, "v2.gf81_x86")
cfg = [l for l in open(os.path.join(B, "v2_1.config")) if not l.startswith(("-host", "-port"))]
open(os.path.join(B, "v2_sa.config"), "w").write("".join(cfg))
bat = os.path.join(B, "v2_sa.bat")
open(bat, "w").write('call "C:\\Program Files\\GFortran\\8.1\\x86\\bin\\gf81vars.bat"\r\n'
                     f'pushd "{B}"\r\n"{B}\\v2.exe" -v5 -config v2_sa.config > v2_sa_stdout.txt 2>&1\r\npopd\r\n')
t0 = time.time(); p = subprocess.Popen(["cmd", "/c", bat], cwd=B); solver = None; cpu = 0.0
while p.poll() is None and time.time() - t0 < A.timeout:
    if solver is None:
        for q in psutil.process_iter(["name", "exe"]):
            if (q.info["name"] or "").lower() == "v2.exe" and os.path.normcase(q.info["exe"] or "").startswith(os.path.normcase(B)):
                solver = q
                try: q.cpu_affinity([A.cpu])
                except psutil.Error: pass
    if solver is not None:
        try: cpu = sum(solver.cpu_times()[:2])
        except psutil.Error: pass
    time.sleep(1)
timed_out = p.poll() is None
if timed_out:
    if solver is not None:
        try: solver.kill()
        except psutil.Error: pass
    p.kill()
wall = time.time() - t0
L = [f"standalone v2.exe: exit {p.returncode}{' (timeout, killed)' if timed_out else ''}; wall {wall:.0f} s; "
     f"solver CPU {cpu:.0f} s ({cpu / max(wall, 1):.2f} cores); solver found: {solver is not None}"]
try: L += ["stdout tail:"] + ["  " + l.rstrip() for l in open(os.path.join(B, "v2_sa_stdout.txt"), errors="replace").readlines()[-8:]]
except OSError: L.append("no stdout file")
a, b = sorted(glob.glob(os.path.join(B, "v2_*.out"))), sorted(glob.glob(os.path.join(A.ref, "v2_*.out")))
L.append(f".out files: standalone {len(a)}, reference {len(b)}")
d, rows = 0.0, None
for x, y in zip(a, b):
    try:
        X, Y = np.loadtxt(x), np.loadtxt(y); n = min(len(X), len(Y)); rows = (len(X), len(Y))
        d = max(d, float(np.abs(X[:n] - Y[:n]).max()))
    except Exception as e: L.append(f"  {os.path.basename(x)}: {e}")
L.append(f"rows standalone/reference {rows}; max |diff| {d:.3g}")
os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, "w").write("\n".join(L) + "\n"); print("\n".join(L))
