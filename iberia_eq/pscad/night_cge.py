"""Emergent stage C of v<ver>ge (paper 2026-12-30): starts after the G stage if Badajoz 4a tripped on its own relay at
r 76.2-76.7 and no other plant relay (T_R*, Granada apart) tripped before r 76.2. usage: python night_cge.py <cpu> <101|102>"""
import glob, os, subprocess, sys
import numpy as np
import night_common as n
from legacy_out import load
cpu, ver = sys.argv[1], sys.argv[2]; base = f"v{ver}ge2"
p = f"{n.W}/v2_runs/{base}b"   # a finished run's records are moved here
t, c = load(p if glob.glob(p + "/v2_*.out") else f"{n.W}/{base}/v2.gf81_x86", "v2"); r = np.asarray(t) - 12.0
trip = {k: float(r[np.argmax(np.asarray(v) > 0.5)]) for k, v in c.items() if k.startswith("T_R") and np.max(v) > 0.5}
print("plant relay trips, r [s]:", {k: round(v, 3) for k, v in sorted(trip.items(), key=lambda x: x[1])}, "record to r", round(float(r[-1]), 2), flush=True)
bad = []
b = trip.get("T_R2_Badajoz4a")
if b is None or not 76.2 <= b <= 76.7: bad.append(f"Badajoz 4a at r {b if b is None else round(b, 3)} (window 76.2-76.7)")
bad += [f"{k} at r {v:.3f}" for k, v in trip.items() if v < 76.2 and k not in ("T_R1_Granada", "T_R2_Badajoz4a")]
if r[-1] < 76.7: bad.append(f"record ends at r {r[-1]:.2f}")
if bad: sys.exit("MISS, stage C not started: " + "; ".join(bad))
if "check" in sys.argv: raise SystemExit("check only: gate passed")
os.chdir(n.W + "/w36"); spec = "stagec_night_ge2C.txt" if ver == "102" else "stagec_night_ge2C101.txt"
raise SystemExit(subprocess.run([sys.executable, n.HERE + "/make_stagec.py", "--base", base, "--pre-from", "v49", "--cpus", cpu, "--spec", f"{n.HERE}/{spec}", "--only", f"{base}C", "--dur-c", "100"]).returncode)
