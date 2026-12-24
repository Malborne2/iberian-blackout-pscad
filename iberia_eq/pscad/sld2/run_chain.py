r"""Run the readable-case chain from r 0 (claude-sld, S36): cold stage A, then B1, B2, C, each from the previous stage's snapshot,
with the same stage times and run_v2.py options as build_rt.py / stage_variant.py.

usage: python run_chain.py --name sld67 --cpu 10 [--from-stage a] [--only a]
        stage  case folder         source case (for the gate)        run                 start            end      snapshot
          a    <root>\sld_a        src\v52A  (v52 at stage A)        <name>a   cold             12.05    12.0   (r 0)
          b1   <root>\sld_b1       src\v67k                          <name>b1  <name>a.snp      67.05    67.0   (r 55)
          b2   <root>\sld_b2       src\v67kg                         <name>b   <name>b1.snp     88.05    88.0   (r 76)
          c    <root>\sld_c        src\v67Y6k3e                      <name>c   <name>b.snp      96.5     -
Strict pre-run gate (AGENTS.md sec 7), before every stage: PSCAD_RUNROOT / PSCAD_RUNS / PSCAD_WORK point to this agent's folder;
verify.py of the stage case against its source passes (all parameters, nets, drivers); the four stage cases are
structurally identical (make_stages.py); run_v2.py itself refuses without run_guard / affinity_guard; at most 7 solvers on the
machine and at most 2 of this agent's; >= 15 GB free. Log: iberia_eq\pscad\sld2\chain_<name>.log"""
import argparse, os, sys, subprocess, time, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); PS = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--cpu", required=True)
ap.add_argument("--from-stage", default="a"); ap.add_argument("--only")
ap.add_argument("--cases", default="", help="folder holding sld_a .. sld_c (default PSCAD_RUNROOT)")
ap.add_argument("--chain", default="v52A,v67k,v67kg,v67Y6k3e", help="source cases of stages a,b1,b2,c under <root>\\src")
ap.add_argument("--dur", default="", help="override the stage end time (short probe; no snapshot)"); A = ap.parse_args()
ROOT = os.environ.get("PSCAD_RUNROOT", ""); RUNS = os.environ.get("PSCAD_RUNS", "")
if not ROOT.lower().startswith(r"c:\pscad_work\claude-sld") or not RUNS.lower().startswith(r"c:\pscad_work\claude-sld") or not os.environ.get("PSCAD_WORK", "").lower().startswith(r"c:\pscad_work\claude-sld"):
    sys.exit("run_chain: PSCAD_RUNROOT / PSCAD_RUNS / PSCAD_WORK must point to C:\\PSCAD_work\\claude-sld")
LOG = os.path.join(HERE, f"chain_{A.name}.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ") + m + "\n"); print(m, flush=True)
SRC = os.path.join(ROOT, "src")
_c = A.chain.split(",")
STAGES = [("a", "sld_a", _c[0], f"{A.name}a", None, "12.05", "12.0"),
          ("b1", "sld_b1", _c[1], f"{A.name}b1", f"{A.name}a", "67.05", "67.0"),
          ("b2", "sld_b2", _c[2], f"{A.name}b", f"{A.name}b1", "88.05", "88.0"),
          ("c", "sld_c", _c[3], f"{A.name}c", f"{A.name}b", "96.5", None)]
if A.dur: STAGES = [(st, c, s_, t, p, A.dur, None) for st, c, s_, t, p, d, sn in STAGES]
def solvers():
    out = subprocess.run(["powershell", "-NoProfile", "-c", "Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | % { $_.ExecutablePath }"],
                         capture_output=True, text=True).stdout.split("\n")
    p = [x.strip() for x in out if x.strip()]; return len(p), sum("claude-sld" in x.lower() for x in p)
order = [s[0] for s in STAGES]; todo = STAGES[order.index(A.from_stage):]
if A.only: todo = [s for s in STAGES if s[0] == A.only]
for st, case, src, tag, prev, dur, snap in todo:
    work = os.path.join(A.cases or ROOT, case)
    r = subprocess.run([sys.executable, os.path.join(HERE, "verify.py"), os.path.join(SRC, src, "v2.pscx"), os.path.join(work, "v2.pscx")], capture_output=True, text=True)
    log(f"[{st}] gate verify {case} vs {src}: " + " | ".join(l for l in r.stdout.splitlines() if l.startswith(("OK", "FAIL", "VERIFY"))))
    if r.returncode: log(f"[{st}] gate FAILED: stopped"); sys.exit(1)
    while True:
        n, mine = solvers(); free = shutil.disk_usage("C:\\").free / 1e9
        if n < 7 and mine < 2 and free >= 15: break
        log(f"[{st}] waiting: {n} solvers ({mine} mine), {free:.0f} GB free"); time.sleep(300)
    log(f"[{st}] gate: {n} solvers on the machine ({mine} mine), {free:.0f} GB free")
    args = ["--dur", dur] + (["--snap", snap] if snap else []) + (["--from", os.path.join(RUNS, prev, f"{prev}.snp")] if prev else [])
    out = os.path.join(HERE, f"run_v2_{tag}.out")
    cmd = [sys.executable, os.path.join(PS, "run_v2.py"), tag, "--work", work, *args, "--no-health", "--affinity", A.cpu, "--priority", "High", "--gui-affinity", "8-23"]
    log(f"[{st}] launched {tag}: {' '.join(cmd[2:])}")
    rc = subprocess.run(cmd, cwd=PS, stdout=open(out, "w"), stderr=subprocess.STDOUT).returncode
    txt = open(out, errors="replace").read()
    if rc or "outputs copied" not in txt or "RUN FAILED" in txt: log(f"[{st}] {tag} FAILED (rc {rc}, see {out}): chain stopped"); sys.exit(1)
    log(f"[{st}] {tag} done: " + next((l for l in txt.splitlines() if l.startswith("run done")), ""))
log("chain done")
