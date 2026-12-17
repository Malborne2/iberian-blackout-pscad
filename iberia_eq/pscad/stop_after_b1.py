r"""Stop a build_rt stage-B driver once its B1 snapshot (r 55) exists (RUNLOG S34 sec 142): with Granada parked (dv 30) the
build would continue into a Granada-less B2 that run_guard stops anyway; B2 is redone by granada_vt1 + stage_variant.
Kills only the python process whose command line has 'build_rt.py --name <name> ' (and its tree), by PID.
usage: python iberia_eq\pscad\stop_after_b1.py <name>
"""
import os, re, subprocess, sys
n = sys.argv[1]; snp = os.path.join(os.environ["PSCAD_RUNS"], f"{n}b1", f"{n}b1.snp")
if not os.path.exists(snp): sys.exit(f"{snp} missing: nothing stopped")
o = subprocess.run(["powershell", "-NoProfile", "-c", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \"$($_.ProcessId) $($_.CommandLine)\" }"],
                   capture_output=True, text=True).stdout
pids = [l.split()[0] for l in o.splitlines() if re.search(rf"build_rt\.py\"?\s+--name {re.escape(n)}\s", l)]
for p in pids: print(subprocess.run(["taskkill", "/F", "/T", "/PID", p], capture_output=True, text=True).stdout.strip())
print(f"{n}: B1 snapshot present, stopped {pids or 'nothing (already ended)'}")
