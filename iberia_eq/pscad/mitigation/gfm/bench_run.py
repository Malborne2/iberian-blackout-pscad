r"""Build and run one gate-A bench case (made by build_bench.py) in its own PSCAD instance; prints build errors, waits for the end.

usage: python iberia_eq/pscad/mitigation/gfm/bench_run.py C:\PSCAD_work\claude-main\gfm\<case>\gfmb.pscx [--build-only]
Output: <case>\gfmb.gf81_x86\gfmb_*.out (legacy format, read with legacy_out.load(folder, "gfmb")) and <case>\build.txt (messages).
"""
import argparse, glob, os, re, sys, time
ap = argparse.ArgumentParser(); ap.add_argument("pscx"); ap.add_argument("--build-only", action="store_true"); ap.add_argument("--project", default="gfmb"); a = ap.parse_args()
W = os.path.dirname(os.path.abspath(a.pscx)); OUT = os.path.join(W, a.project + ".gf81_x86")
if not W.upper().startswith(r"C:\PSCAD_WORK\CLAUDE-MAIN"): sys.exit("bench must live under C:\\PSCAD_work\\claude-main")
dur = float(re.search(r'name="time_duration" value="([^"]+)"', open(a.pscx, encoding="utf-8").read()).group(1))
import mhi.pscad
os.environ["PATH"] = OUT + os.pathsep + os.environ.get("PATH", "")
os.environ.pop("NoDefaultCurrentDirectoryInExePath", None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))   # S36 sec 51: machine-wide solver slot (8-solver licence)
from solver_slots import acquire as _acq
if not getattr(a, "build_only", False) and not _acq(OUT): sys.exit("no free solver slot within 60 min")
LOCK = r"C:\PSCAD_work\claude-main\gfm\launch.lock"                       # one PSCAD launch + licence at a time (simultaneous launches lost runs, 2026-12-25)
for _ in range(120):
    try: fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd); break
    except FileExistsError:
        if time.time() - os.path.getmtime(LOCK) > 180: os.remove(LOCK)          # stale lock
        time.sleep(2)
def unlock():
    try: os.remove(LOCK)
    except OSError: pass
try: pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=90)
except Exception: unlock(); raise
rc = 1
try:
    try:
        if not pscad.licensed():                                             # launch and licence inside the lock
            c = pscad.get_available_certificates(); c = next(iter(c.values())) if isinstance(c, dict) else c[0]; pscad.get_certificate(c)
    finally: unlock()
    pscad.load(a.pscx); prj = pscad.project(a.project); prj.build()
    msgs = [(str(getattr(m, "status", "")), str(getattr(m, "text", m))) for m in prj.messages()]
    open(os.path.join(W, "build.txt"), "w", encoding="utf-8").write("\n".join(f"{s}: {t}" for s, t in msgs))
    bad = [t for s, t in msgs if s.lower() == "error" or re.search(r"short circuit|open circuit|floating|unresolved|contention", t, re.I)]
    if bad: print("BUILD PROBLEMS:", *bad[:20], sep="\n  "); raise SystemExit(2)
    print(f"built, {len(msgs)} messages")
    if a.build_only: rc = 0; raise SystemExit(0)
    for f in glob.glob(os.path.join(OUT, "gfmb_*.out")): os.remove(f)
    t0 = time.time(); prj.run()
    while True:
        time.sleep(3); outs = sorted(glob.glob(os.path.join(OUT, "gfmb_*.out")))
        try: tend = float(open(outs[0]).read().rstrip().split("\n")[-1].split()[0]) if outs else 0.0
        except Exception: tend = 0.0
        if tend >= dur - 1e-3 and not pscad.is_busy(): rc = 0; break
        if outs and not pscad.is_busy() and time.time() - t0 > 20: print(f"run stopped at t = {tend:.3f} s"); break
        if not outs and not pscad.is_busy() and time.time() - t0 > 60: print("no output 60 s after the start: run never began"); break
        if time.time() - t0 > 3600: print("timeout"); break
    print(f"run end t = {tend:.3f} s in {time.time() - t0:.0f} s")
    if tend < dur - 1e-3:                                                    # run stopped early: show the solver's messages
        try: print("RUN MESSAGES:", *[str(getattr(m, "text", m))[:200] for m in prj.messages()][-15:], sep="\n  ")
        except Exception as e: print("no run messages:", e)
        for f in glob.glob(os.path.join(OUT, "*.err")) + glob.glob(os.path.join(OUT, "*.log")): print(f, open(f, errors="replace").read()[-1500:])
finally:
    pscad.quit()
sys.exit(rc)
