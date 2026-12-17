r"""Granada threshold for a B2 restart (RUNLOG S34 sec 137, claude-main): Vt1 (pu of 400 kV, relay on GRA_TS) such that the
untripped GRA_TS trajectory of the given B1 record, extrapolated linearly from its last --fit s, reaches it at r --at.
With --then, runs stage_variant.py with --set "RES_Plant|Sbase=394.44|Vt1=<value>" plus the remaining arguments.
usage: python iberia_eq\pscad\granada_vt1.py <b1 run> [--at 57.27] [--fit 8] [--then <stage_variant args>]
Check on v38k3fb1 (best chain B1 twin): must give ~1.030 (the best run's tuned Vt1).
sec 146: the linear extrapolation tripped v41t at r 55.45 (threshold inside the oscillation band). With --then this script
now hands over to granada_probe.py (parked B2 probe + granada_thr on the relay's own VMF); --then args must hold --base and --cpu.
"""
import argparse, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", type=float, default=57.27); ap.add_argument("--fit", type=float, default=8.0)
ap.add_argument("--bias", type=float, default=-0.6, help="kV; v38k3fb1 check: extrapolation 412.6 vs tuned 412.0 at r 57.27")
ap.add_argument("--then", nargs=argparse.REMAINDER, default=None); A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2")
ph = [np.asarray(c[f"V_GRA_TS[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=3)
r = q["t"] - 12; end = r[-1] - 0.1; m = (r > end - A.fit) & (r <= end); k, b = np.polyfit(r[m], q["V"][m], 1)
v = k * A.at + b + A.bias; vt1 = round(v / 400.0, 4)
print(f"{A.run}: GRA_TS {q['V'][m][-1]:.1f} kV at r {end:.1f}, slope {k:.3f} kV/s -> {v:.1f} kV at r {A.at} -> Vt1 {vt1:.4f}")
if A.then:
    th = A.then; base, cpu = th[th.index("--base") + 1], th[th.index("--cpu") + 1]
    cmd = [sys.executable, os.path.join(HERE, "granada_probe.py"), base, "--cpu", cpu, "--at", str(A.at)]
    print("sec 146: " + " ".join(cmd), flush=True); sys.exit(subprocess.call(cmd))
if False:
    cmd = [sys.executable, os.path.join(HERE, "stage_variant.py"), *A.then, "--set", f"RES_Plant|Sbase=394.44|Vt1={vt1:.4f}"]
    print(" ".join(cmd), flush=True); sys.exit(subprocess.call(cmd))
