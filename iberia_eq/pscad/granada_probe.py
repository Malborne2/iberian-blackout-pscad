r"""Exact Granada threshold for a B2 restart (RUNLOG S34 sec 146, claude-main). Replaces granada_vt1.py's linear GRA_TS
extrapolation, which put the threshold inside the oscillation band on v41t (Vt1 1.0653 tripped at r 55.45, run_guard stop).
Steps: 1. B2 probe <base>gp from the B1 snapshot with Granada parked (Vt1 --park), stopped at r --stop;
       2. granada_thr.py on <base>b1 + the probe record: threshold on the relay's own VMF (VDF lag Trel, definite time Tt1)
          that trips at r --at on this (untripped) path;
       3. stage_variant.py --base <base> --from b2 --name <base>g with that Vt1 (verify_case inside stage_variant).
The probe path equals the real B2 path up to the trip, so the trip time is exact up to the solver (no extrapolation).
usage: python iberia_eq\pscad\granada_probe.py <base> --cpu <n> [--at 57.27] [--stop 58.0] [--park 1.1000]
"""
import argparse, glob, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("--cpu", required=True)
ap.add_argument("--at", type=float, default=57.27); ap.add_argument("--stop", type=float, default=58.0)
ap.add_argument("--park", type=float, default=1.1000); A = ap.parse_args()
RUNS, ROOT = os.environ["PSCAD_RUNS"], os.environ["PSCAD_RUNROOT"]
B, P = A.base, A.base + "gp"; SET = "RES_Plant|Sbase=394.44|Vt1="
def sv(name, vt1):
    return [PY, os.path.join(HERE, "stage_variant.py"), "--base", B, "--from", "b2", "--name", name, "--cpu", A.cpu, "--set", f"{SET}{vt1:.4f}"]
# 1. probe (sec 147: skipped when the probe record exists, e.g. after a refused step 2)
rl = os.path.join(RUNS, P + "b", "run.log"); dst = os.path.join(RUNS, P + "b")
reuse = os.path.exists(os.path.join(dst, "v2.infx"))
if reuse: print(f"{P}: probe record present, reused", flush=True)
else:
  print(" ".join(sv(P, A.park)), flush=True); pr = subprocess.Popen(sv(P, A.park)); r = -1.0
  while pr.poll() is None:
      time.sleep(20)
      if os.path.exists(rl):
          s = re.findall(r"simulated ([\d.]+) s", open(rl, encoding="utf-8", errors="replace").read())
          if s: r = float(s[-1]) - 12.0
      if r >= A.stop:
          print(f"{P}: r {r:.2f} >= {A.stop}: stopping probe PID {pr.pid} tree", flush=True)
          subprocess.run(["taskkill", "/F", "/T", "/PID", str(pr.pid)], capture_output=True); pr.wait(); break
  if r < A.at + 0.2: sys.exit(f"{P}: probe ended at r {r:.2f} (rc {pr.returncode}) before r {A.at}: no threshold")
  time.sleep(5); bf = os.path.join(ROOT, P, "v2.gf81_x86")
  for f in [os.path.join(bf, "v2.infx")] + glob.glob(os.path.join(bf, "v2_*.out")): shutil.copy2(f, dst)
# 2. threshold on the relay's own signal
o = subprocess.run([PY, os.path.join(HERE, "granada_thr.py"), B + "b1", P + "b", "--work", os.path.join(ROOT, P), "--target", str(A.at)],
                   capture_output=True, text=True); print(o.stdout + o.stderr, flush=True)
m = re.search(r"best 4-decimal threshold: ([\d.]+) pu .*trips at r ([\d.]+)", o.stdout)  # sec 147
if not m: sys.exit("granada_thr gave no threshold")
vt1, rt = float(m.group(1)), float(m.group(2))
if abs(rt - A.at) > 0.3: sys.exit(f"threshold {vt1} trips at r {rt} on the probe path, not {A.at}: refused")
# 3. real B2
print(" ".join(sv(B + "g", vt1)), flush=True); sys.exit(subprocess.call(sv(B + "g", vt1)))
