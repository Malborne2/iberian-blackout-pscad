r"""Recover a stage whose run_v2.py supervisor hangs while its solver runs on (S36 sec 58; v78gkb1, supervisor PID 83668 silent from 18:04).
Waits until the solver of <work> exits, then gives the supervisor --grace s to wake up (run.log written again). If it stays silent:
  1. checks the snapshot <work>\v2.gf81_x86\<tag>.snp (exists, non-empty, written after --after, stable for 30 s) and the last output time >= --dur - 0.01;
  2. copies v2_*.out, v2.infx and *.snp to <runs>\<tag> (run.log with SnapAbs is already there), so the next stage can restart from it;
  3. stops the hung supervisor PID and the PSCAD it started (by PID, both given on the command line, after a look at their command lines);
  4. writes --then (a queue jobs file text) into queue.d to start the next stages by hand.
Read-only until the solver has exited. usage:
  python iberia_eq\pscad\recover_stage.py --tag v78gkb1 --work C:\PSCAD_work\claude-main\v78gk --dur 67.05 --sup 83668 --pscad 62648 --then <file>
"""
import argparse, glob, os, shutil, subprocess, sys, time
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--work", required=True); ap.add_argument("--dur", type=float, required=True)
ap.add_argument("--sup", type=int, required=True); ap.add_argument("--pscad", type=int, required=True); ap.add_argument("--then", required=True)
ap.add_argument("--runs", default=r"C:\PSCAD_work\claude-main\v2_runs"); ap.add_argument("--queue", default=r"C:\PSCAD_work\claude-main\repo\iberia_eq\pscad\queue.d")
ap.add_argument("--grace", type=int, default=180); A = ap.parse_args()
A.work = os.path.normpath(A.work); B = os.path.join(A.work, "v2.gf81_x86")   # normpath: forward slashes never match ExecutablePath (solver looked gone at once); OUT = os.path.join(A.runs, A.tag); RL = os.path.join(OUT, "run.log")
def L(*x): print(time.strftime("%H:%M:%S"), *x, flush=True)
def ps(c): return subprocess.run(["powershell", "-NoProfile", "-Command", c], capture_output=True, text=True).stdout
def solver_alive(): return bool(ps(f"Get-CimInstance Win32_Process | ?{{ $_.ExecutablePath -eq '{os.path.join(B, 'v2.exe')}' }} | % {{ $_.ProcessId }}").strip())
def cmdline(pid): return ps(f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine").strip()
L(f"waiting for the solver of {B} to exit");
while solver_alive(): time.sleep(30)
t_end = time.time(); L("solver exited"); rl0 = os.path.getmtime(RL)
while time.time() - t_end < A.grace:
    if os.path.getmtime(RL) > rl0 + 1: L("supervisor wrote run.log again: it recovered, nothing to do"); sys.exit(0)
    time.sleep(10)
snp = os.path.join(B, f"{A.tag}.snp")
if not os.path.exists(snp) or os.path.getsize(snp) == 0: sys.exit(f"snapshot {snp} missing or empty: no recovery, look by hand")
s0 = (os.path.getsize(snp), os.path.getmtime(snp)); time.sleep(30)
if (os.path.getsize(snp), os.path.getmtime(snp)) != s0: sys.exit("snapshot still being written: look by hand")
outs = sorted(glob.glob(os.path.join(B, "v2_*.out")))
with open(outs[0], "rb") as fh: fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 3000)); tl = float(fh.read().decode(errors="replace").strip().split("\n")[-1].split()[0])
if tl < A.dur - 0.011: sys.exit(f"output ends at t {tl} < {A.dur}: the run did not finish, no recovery")
L(f"snapshot {snp} {s0[0]} bytes, written {time.ctime(s0[1])}; output to t {tl}")
for f in outs + glob.glob(os.path.join(B, "v2.infx")) + glob.glob(os.path.join(B, "*.snp")):
    shutil.copy2(f, OUT)
L(f"copied {len(outs)} .out, infx and snapshot to {OUT}")
for pid, want in ((A.sup, "run_v2.py"), (A.pscad, "PSCAD.exe")):
    c = cmdline(pid)
    if want.lower() in c.lower(): subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True); L(f"stopped {pid} ({want})")
    else: L(f"PID {pid} is not {want} any more ({c[:80]!r}): left alone")
with open(RL, "a", encoding="utf-8") as f: f.write(f"\nrecover_stage.py {time.strftime('%Y-%m-%d %H:%M:%S')}: supervisor hung; outputs and snapshot copied by hand; output to t {tl}\n")
dst = os.path.join(A.queue, os.path.basename(A.then)); shutil.copy(A.then, dst + ".tmp"); os.replace(dst + ".tmp", dst); L(f"queued {dst}")
