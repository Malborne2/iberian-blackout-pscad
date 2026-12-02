r"""Swap a base's B2 + C for the c10 cascade block from the r 55 snapshot (S31 sec 91), unattended.

usage: python iberia_eq\pscad\pipeline_b2swap.py --base v16 --new v16f --cpu 4 [--parent build_rt.py]   (log pipeline_b2swap_<new>.log)
Why: in the twin fits c7 / c9 the aggregate OV stages took their fitted thresholds only at the fork (r 75.9); with those
thresholds active from r 0 (as build_rt sets them before B1) the +20 kV stage trips aggregates before r 76 and 4a comes at
r 73 (pc9_* predictions, RUNLOG sec 91). CMA c10 refits the block with the thresholds active from r 50. This script:
1 waits for rms/sweep/cma_c10.log 'done:' (the best candidate's block), the base's r 55 snapshot and the launch of its B2;
2 stops the base's B2: its parent process (python.exe whose command line has --parent and '--name <base>') by PID, then
  its solver by executable path;
3 make_stagec.py --base <base> --from b2 --through with one variant <new> = the c10 block (agg stages, nuclear UF, post-76
  gain and ramp) on --cpu; logs 'replaced' (the run sentinel reports it).
"""
import argparse, os, re, subprocess, sys, time
import psutil
HERE = os.path.dirname(os.path.abspath(__file__)); RMS = os.path.join(HERE, "..", "rms")
ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--new", required=True); ap.add_argument("--cpu", required=True)
ap.add_argument("--parent", default="build_rt.py"); ap.add_argument("--cma", default="c10"); ap.add_argument("--pre-from", required=True); a = ap.parse_args()
LOG = os.path.join(HERE, f"pipeline_b2swap_{a.new}.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
log(f"waiting: {a.cma}, {a.base}b1 snapshot, {a.base} B2 launch")
while True:
    t = open(os.path.join(RMS, "sweep", f"cma_{a.cma}.log"), encoding="utf-8").read() if os.path.exists(os.path.join(RMS, "sweep", f"cma_{a.cma}.log")) else ""
    m = re.search(rf"done: best [0-9.]+ ({a.cma}_g\d+_\d+): (.*)", t)
    bl = os.path.join(HERE, f"build_{a.base}.log"); b = open(bl, encoding="utf-8", errors="replace").read() if os.path.exists(bl) else ""
    if m and f"launched {a.base}b (" in b: break
    time.sleep(60)
ag = re.findall(r":([0-9.]+):([0-9.]+):([0-9.]+)(?= |$)", m.group(2).split("--nuc-uf")[0])
nu = dict(re.findall(r"(G\d)=([0-9.]+)", m.group(2))); rp = re.search(r"--kiq-rt-ramp ([0-9.]+)", m.group(2)).group(1)
kr = re.search(r"--kiq-rt (\d+)", m.group(2)); kr = kr.group(1) if kr else "132"
cb = (f"agg1={ag[0][0]}:{ag[0][1]}:{ag[0][2]} agg2={ag[1][0]}:{ag[1][1]}:{ag[1][2]} agg3={ag[2][0]}:{ag[2][2]} "
      f"nuc={nu['G2']}:{nu['G1']}:{nu['G3']} krt={kr}:{rp}")
me = psutil.Process(); anc = {p.pid for p in me.parents()} | {me.pid}
for p in psutil.process_iter(["name", "cmdline"]):
    try:
        cl = " ".join(p.info["cmdline"] or [])
        if p.pid not in anc and (p.info["name"] or "").lower() == "python.exe" and a.parent in cl and f"--name {a.base} " in cl + " ":
            p.kill(); log(f"stopped {a.parent} {p.pid}")
    except Exception: pass
time.sleep(5)
exe = "C:\\PSCAD_work\\" + a.base + "\\v2.gf81_x86\\v2.exe"           # sec 92: psutil missed the solver twice; run_v2.py's CIM query
for _ in range(3):
    r_ = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ? { $_.ExecutablePath -eq '"
                         + exe + "' } | % { Stop-Process -Id $_.ProcessId -Force; $_.ProcessId }"], capture_output=True, text=True)
    if r_.stdout.strip(): log(f"stopped solver {r_.stdout.strip()}")
    time.sleep(5)
time.sleep(60)
sp = os.path.join(HERE, f"stageb2_{a.new}.txt")
open(sp, "w", encoding="utf-8").write(f"# S31 sec 91: {a.new} = {a.base} from r 55 with the {m.group(1)} block\n{a.new} | {cb}\n")
subprocess.Popen([sys.executable, os.path.join(HERE, "make_stagec.py"), "--base", a.base, "--from", "b2", "--through", "--cpus", a.cpu, "--spec", sp, "--pre-from", a.pre_from],
                 cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
log(f"{a.base} B2 + C replaced by {a.new} ({m.group(1)} block: {cb}) on cpu {a.cpu}")
