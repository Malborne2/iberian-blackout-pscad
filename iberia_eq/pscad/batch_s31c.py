r"""Scheduled first v5 cascade run (S31 sec 16), in parallel with the relay-free pre-event minute pm_v5c (batch_s31b.py).

usage: python iberia_eq\pscad\batch_s31c.py      (background; log batch_s31c.log next to this script)
Why not from pm_v5c.snp (35.0 s): event 3 (Granada, 12:32:57.22) is model 31.44 s on the replay map (t0 20 s, report
0-76 s compressed 5x), so a cascade with emergent RES OV trips must start before it. This case starts from the v5c
18 s snapshot, like pm_v5c, with the relays armed from the start.
Gate: v5c_20s finished, reached 20 s, machine spread < 100 mHz over its last 2 s, snapshot (18 s) exists.
Then:
  make_replay.py rp5c --settle v5c_20s --src C:\PSCAD_work\v5c --t0 20 --tw 5 --pre 18.5,20 --relays --nuclear
    (RES OV thresholds = v5c pre-event bus V at 12:32:00 + report dV; Table 3-1 nuclear trips; value-only edits,
     so the v5c snapshot stays valid, skill P10.4; BRKFR forced at 40.735 s = 12:33:21.535 and HVDC block at
     43.160 s are already in v5c)
  run rp5c from the v5c 18 s snapshot to 44.5 s (report 12:33:29.3), snapshot at 31.0 s (12:32:55, before event 3)
  for reruns of the cascade with changed relay settings.
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31c.log")
sys.path.insert(0, os.path.join(HERE, "..", "rms"))


def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")


def done(tag):
    f = os.path.join(HERE, f"run_v2_{tag}.out")
    return os.path.exists(f) and any(k in open(f, errors="replace").read() for k in ("outputs copied", "RUN FAILED", "Traceback"))


log("waiting for v5c_20s (launched by batch_s31.py or by hand)")
while not done("v5c_20s"): time.sleep(60)
from pscad_ref import ref
snp = r"C:\PSCAD_work\v2_runs\v5c_20s\v5c_20s.snp"
try:
    R = ref("v5c_20s"); s = R["t"] >= R["t"][-1] - 2.0; sp = (R["w"][s].max(1) - R["w"][s].min(1)) * 50e3
    log(f"v5c_20s end {R['t'][-1]:.2f} s, spread last 2 s {sp.max():.1f} mHz, snapshot {'found' if os.path.exists(snp) else 'MISSING'}")
except Exception as e:
    log(f"v5c_20s unreadable: {e}; not started"); sys.exit()
if R["t"][-1] < 19.5 or sp.max() > 100 or not os.path.exists(snp):
    log("v5c not stable / incomplete / no snapshot: rp5c NOT started"); sys.exit()
r = subprocess.run([sys.executable, os.path.join(HERE, "make_replay.py"), "rp5c", "--settle", "v5c_20s", "--src", r"C:\PSCAD_work\v5c",
                    "--t0", "20", "--tw", "5", "--pre", "18.5,20", "--relays", "--nuclear"], cwd=HERE, capture_output=True, text=True)
log("make_replay rp5c:\n" + r.stdout + r.stderr)
if r.returncode: log("make_replay failed: rp5c NOT started"); sys.exit()
time.sleep(120)                                     # do not build at the same moment as pm_v5c (batch_s31b.py)
out = open(os.path.join(HERE, "run_v2_rp5c.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), "rp5c", "--work", r"C:\PSCAD_work\rp5c", "--from", snp, "--dur", "44.5",
                  "--snap", "31.0", "--affinity", "2", "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
log("launched rp5c (v5c + relays + nuclear trips, 18 -> 44.5 s, snapshot at 31.0 s)")
