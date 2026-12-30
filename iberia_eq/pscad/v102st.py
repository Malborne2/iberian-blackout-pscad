r"""Start-up check (paper 2026-12-30, RUNLOG sec 382): stage A only, t 0 -> 4 s, no snapshot, of v102 + one v112 part.
usage: python v102st.py <1|2> <cpu> [--generate]     (--generate: write and diff the case, no run)
The case is written by build_rt with the A102 job line (--generate-only) and fully diffed against v102st0 (the same line, no added part)."""
import os, shlex, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.environ["PSCAD_RUNROOT"]; k, cpu = sys.argv[1], sys.argv[2]
line = next(l for l in open(os.path.join(HERE, "queue_jobs_s36n1.txt"), encoding="utf-8") if l.startswith("A102 "))
args = shlex.split(line.split("|", 3)[3].split("build_rt.py", 1)[1])
def build(name):
    a = list(args); a[a.index("--name") + 1] = name; a[a.index("--a-only")] = "--generate-only"; a[a.index("--cpu") + 1] = cpu
    a[a.index("--final-patch") + 1] = "v102st_final.py"
    subprocess.run([sys.executable, os.path.join(HERE, "build_rt.py"), *a], cwd=os.path.dirname(os.path.dirname(HERE)), check=True)
    return os.path.join(W, name, "v2.pscx")
name = f"v102st{k}"; px = build(name)
ref = os.path.join(W, "v102st0", "v2.pscx")
if not os.path.exists(ref): build("v102st0")
r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", px, "--ref", ref, "--allow",
                    "new:const,new:tdelay,new:sumjct,new:mult,new:hardlimit,new:maxmin,new:pgb,new:datalabel,new:integral,new:compare,new:gain,datalabel.Name,removed:datalabel"], capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-1000:], flush=True)
if r.returncode: sys.exit(f"{name} differs from v102 in more than the added part: not run")
if "--generate" in sys.argv: raise SystemExit(0)
sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "run_v2.py"), f"{name}a", "--work", os.path.join(W, name), "--dur", "4.0", "--no-health",
                         "--affinity", cpu, "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE).returncode)
