r"""Scheduled first v6 cascade run (S31 sec 33): rp6i = design v6i + report drivers + RES OV relays + nuclear trips.

usage: python iberia_eq\pscad\batch_s31e.py      (background; log batch_s31e.log next to this script)
Gate: run v6i_b20s finished ("outputs copied", no "RUN FAILED") and its snapshot v6i_b20s.snp (11.5 s) exists, i.e. v6i
is confirmed stable in PSCAD over 20 s including the 1,000 MW HVDC test step.
Then:
  make_replay.py rp6i --settle v6i_b20s --src C:\PSCAD_work\v6i --t0 20 --tw 5 --pre 10,11.4 --relays --nuclear
    relay thresholds = v6i's own settled bus voltages at 10-11.4 s (before its 12 s HVDC test event) + the report's
    voltage rise at each trip (make_replay.py); nuclear trips of Table 3-1
  patch_drivers.py (sec 33): RES ramp 500 MW by 12:32:48 ([FR] p.13) + 317 MW net load step at 12:32:00 ([FR] Fig 1-8)
  set_live.py --cmp 12.0=43.160 : the HVDC block back at its replay time 12:33:23.960
  run rp6i COLD 0 -> 44.5 s (12:33:29.3), snapshot at 31.0 s (12:32:55, just before event 3 Granada at 31.44 s, the first
  emergent relay trip: reruns of the cascade with changed relay, trip-time or defence-plan values), --no-health
  (the cascade is meant to collapse; the instability stop must not end it; the pre-release balance check stays on),
  CPU 6. Replay drivers from t0 20 s; BRKFR forced at 40.735 s. Cold because the new driver blocks change the build and
  upramp data is kept from t = 0 (a snapshot of v6i cannot carry them).
"""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31e.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
def state(tag):
    f = os.path.join(HERE, f"run_v2_{tag}.out")
    if not os.path.exists(f): return None
    t = open(f, errors="replace").read()
    return "failed" if ("RUN FAILED" in t or "Traceback" in t) else ("done" if "outputs copied" in t else None)
def step(args, what):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True)
    log(f"{what}:\n" + r.stdout + r.stderr)
    if r.returncode: log(f"{what} failed: rp6i NOT started"); sys.exit()
    return r.stdout
log("waiting for v6i_b20s")
while state("v6i_b20s") is None: time.sleep(60)
snp = r"C:\PSCAD_work\v2_runs\v6i_b20s\v6i_b20s.snp"
if state("v6i_b20s") != "done" or not os.path.exists(snp):
    log(f"v6i_b20s {state('v6i_b20s')}, snapshot {'found' if os.path.exists(snp) else 'MISSING'}: rp6i NOT started"); sys.exit()
PX = r"C:\PSCAD_work\rp6i\v2.pscx"
step([os.path.join(HERE, "make_replay.py"), "rp6i", "--settle", "v6i_b20s", "--src", r"C:\PSCAD_work\v6i", "--t0", "20", "--tw", "5",
      "--pre", "10,11.4", "--relays", "--nuclear"], "make_replay rp6i")
step([os.path.join(HERE, "patch_drivers.py"), "--pscx", PX], "patch_drivers")
o = step([os.path.join(HERE, "set_live.py"), "--pscx", PX, "--cmp", "12.0=43.160"], "set_live")
if "on 1" not in o: log("HVDC compare not restored: rp6i NOT started"); sys.exit()
shutil.copy(os.path.join(HERE, "build_v6i.out"), os.path.join(HERE, "build_rp6i.out"))
out = open(os.path.join(HERE, "run_v2_rp6i.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), "rp6i", "--work", r"C:\PSCAD_work\rp6i", "--dur", "44.5", "--snap", "31.0",
                  "--no-health", "--affinity", "6", "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
log("launched rp6i (v6i + report drivers + relays + nuclear trips, cold 0 -> 44.5 s, snapshot 31.0 s)")
