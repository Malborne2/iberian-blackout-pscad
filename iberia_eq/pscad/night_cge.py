"""Emergent stage C of v<ver>ge2 (paper 2026-12-30): starts after the G stage if that record reaches r 76.0, Granada tripped at
r 56.9-57.6 and no other plant relay (T_R*) tripped. Badajoz 4a (window r 76.2-76.7) is checked in the stage C record. usage: python night_cge.py <cpu> <101|102>"""
import glob, os, subprocess, sys
import numpy as np
import night_common as n
from legacy_out import load
cpu, ver = sys.argv[1], sys.argv[2]; base = f"v{ver}ge2"
p = f"{n.W}/v2_runs/{base}b"   # a finished run's records are moved here
t, c = load(p if glob.glob(p + "/v2_*.out") else f"{n.W}/{base}/v2.gf81_x86", "v2"); r = np.asarray(t) - 12.0
trip = {k: float(r[np.argmax(np.asarray(v) > 0.5)]) for k, v in c.items() if k.startswith("T_R") and np.max(v) > 0.5}
print("plant relay trips, r [s]:", {k: round(v, 3) for k, v in sorted(trip.items(), key=lambda x: x[1])}, "record to r", round(float(r[-1]), 2), flush=True)
bad = []   # paper 2026-12-30: the G record ends at r 76.05, Badajoz 4a trips later, in stage C
g = trip.get("T_R1_Granada")
if g is None or not 56.9 <= g <= (57.7 if ver == "105" else 57.6): bad.append(f"Granada at r {g} (window 56.9-57.6)")
bad += [f"{k} at r {v:.3f}" for k, v in trip.items() if k != "T_R1_Granada"]
if r[-1] < 76.0: bad.append(f"record ends at r {r[-1]:.2f}")
if bad: sys.exit("MISS, stage C not started: " + "; ".join(bad))
if "check" in sys.argv: raise SystemExit("check only: gate passed")
os.chdir(n.W + "/w36"); spec = {"102": "stagec_night_ge2C.txt", "105": "stagec_night_v105ge2C.txt"}.get(ver, "stagec_night_ge2C101.txt")
raise SystemExit(subprocess.run([sys.executable, n.HERE + "/make_stagec.py", "--base", base, "--pre-from", "v49", "--cpus", cpu, "--spec", f"{n.HERE}/{spec}", "--only", f"{base}C", "--dur-c", "100"]).returncode)
