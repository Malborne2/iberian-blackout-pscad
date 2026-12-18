r"""Exact Granada threshold for a B2 restart (RUNLOG S34 sec 146, claude-main). Replaces granada_vt1.py's linear GRA_TS
extrapolation, which put the threshold inside the oscillation band on v41t (Vt1 1.0653 tripped at r 55.45, run_guard stop).
Steps: 1. B2 probe <base>gp from the B1 snapshot with Granada parked (Vt1 --park), stopped at r --stop;
       2. granada_thr.py on <base>b1 + the probe record: threshold on the relay's own VMF (VDF lag Trel, definite time Tt1)
          that trips at r --at on this (untripped) path;
       3. stage_variant.py --base <base> --from b2 --name <base>g with that Vt1 (verify_case inside stage_variant).
The probe path equals the real B2 path up to the trip, so the trip time is exact up to the solver (no extrapolation).
sec 148: the 10 named RES relays (stage-C rvt set) are parked at Vt1 1.2000 in probe and B2 (report: no trip r 57.27-76;
v41t B2 with v38-tuned levels tripped Badajoz.. at r 65.5 on a path 8-15 kV above v38); stage C re-times them from r 76.
usage: python iberia_eq\pscad\granada_probe.py <base> --cpu <n> [--at 57.27] [--stop 58.0] [--park 1.1000] [--park-res Sbase,..]
"""
import argparse, glob, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("--cpu", required=True)
ap.add_argument("--at", type=float, default=57.27); ap.add_argument("--stop", type=float, default=58.0)
ap.add_argument("--park", type=float, default=1.1000)
ap.add_argument("--park-res", default="170,611.11,171.11,120,131.11,161.11,646.67,588.89,87.22,130",
                help="sec 148: Sbase of the named RES relays parked (Vt1 1.2000) through B2; stage C (make_stagec rvt) sets them from r 76. '' = none")
ap.add_argument("--kpf", default="", help="sec 152: RES fixed power factor from r 55, Sbase:Kpf,.. (the stage-C kpf list; v38g0300 B2 carried it, being a variant of v38k3f)")
ap.add_argument("--tag", default="g", help="sec 152: name suffix: probe <base><tag>p, run <base><tag>")
ap.add_argument("--agg-log", help="sec 152: build whose log lists the zone aggregates (variant bases: the original build, e.g. v43)")
ap.add_argument("--no-park-agg", action="store_true", help="sec 149: keep the zone-aggregate OV stages (default: parked Vt1-3 1.5 through B2)")
A = ap.parse_args()
RUNS, ROOT = os.environ["PSCAD_RUNS"], os.environ["PSCAD_RUNROOT"]
if not A.tag.endswith("g"): sys.exit("granada_probe: --tag must end in g (probe <base><tag>p -> record *gpb, which run_guard exempts; sec 153)")
B, P = A.base, A.base + A.tag + "p"; SET = "RES_Plant|Sbase=394.44|Vt1="
# sec 149: zone aggregates (build log 'aggregate Sbase X at ZONE'), set by stage C (make_stagec agg1-3) from r 76; v41t B2 tripped T_A3_CAC r 70.09
AGG = [] if A.no_park_agg else re.findall(r"aggregate Sbase ([\d.]+) at", open(os.path.join(HERE, f"build_{A.agg_log or B}.log"), encoding="utf-8", errors="replace").read())
# build logs append on retried builds: accept repeated identical 10-value blocks, use the last
if AGG and len(AGG) % 10 == 0 and len({tuple(AGG[i:i + 10]) for i in range(0, len(AGG), 10)}) == 1: AGG = AGG[-10:]
if not A.no_park_agg and len(AGG) != 10: sys.exit(f"{len(AGG)} aggregate Sbase values in build_{A.agg_log or B}.log (expected 10)")
def sv(name, vt1):
    return [PY, os.path.join(HERE, "stage_variant.py"), "--base", B, "--from", "b2", "--name", name, "--cpu", A.cpu, "--set", f"{SET}{vt1:.4f}"] + \
           [a for sb in A.park_res.split(",") if sb for a in ("--set", f"RES_Plant|Sbase={sb}|Vt1=1.2000")] + \
           [a for sb in AGG for a in ("--set", f"RES_Plant|Sbase={sb}|Vt1=1.5000,Vt2=1.5000,Vt3=1.5000")] + \
           [a for kv in A.kpf.split(",") if kv for a in ("--set", "RES_Plant|Sbase={}|Kpf={:.4f}".format(*kv.split(":")[:1], float(kv.split(":")[1])))]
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
print(" ".join(sv(B + A.tag, vt1)), flush=True); sys.exit(subprocess.call(sv(B + A.tag, vt1)))
