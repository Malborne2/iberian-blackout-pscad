r"""Build and launch cascade case rp6k (S31 sec 39): the first cascade at t0 = 12 s with the twin-calibrated pieces.

usage: python iberia_eq\pscad\batch_s31f.py      (log batch_s31f.log next to this script)
Source C:\PSCAD_work\v6j12 = v6j (PO 7.4 Q behaviour: conventional units Kdrp 0, Kiq 0.013) retimed with
retime_replay.py --old 20 --new 12 (owner: t0 = 12 s from now on). Steps:
  make_replay.py rp6k --settle v6i_b20s --src C:\PSCAD_work\v6j12 --t0 12 --tw 5 --pre 10,11.4 --relays --nuclear
                 --agg 30:0.02:46:0.12   (twin calibration ag6: aggregates of WAN, BAD, CAC, SCE, GRA, SE trip 2 % at
                 +30 kV and 12 % at +46 kV above their own pre-event bus voltage; the Table 3-1 losses not on named plants)
  patch_drivers.py --t0 12 (RES ramp 500 MW by 12:32:48, 317 MW step at 12:32:00, rooftop PV band +7..+19 kV)
  set_unit_params.py RES_Plant Sbase=394.44 Tforce=23.444 (event 3 forced, 12 + 57.22 / 5)
  set_live.py --cmp 12.0=35.160 (HVDC block at 12:33:23.960 = 12 + 15.2 + 7.96)
  run COLD 0 -> 36.5 s (12:33:29.3), snapshot at 23.0 s (before event 3), --no-health, CPU 10.
Twin prediction (rms_replay.py C:\PSCAD_work\v6i --design v6i --t0 12 ... --uset Kdrp 0 Kiq 0.013 --agg ...;
sweep/rp_t12_ag6.log): Badajoz 4a r 76.9 s, named group 77.0-77.4 s, aggregate stage 3 around 79-79.6 s; RES lost since
76 s: 539 / 2,067 / 2,004 / 3,471 MW at 77 / 78 / 79 / 79.6 s (report 731 / 1,644 / 2,855 / 3,828); peak import
4,505 MW (report 4,609); 49.5 Hz crossed at r 81.72 s after the forced separation (report 80.18 s).
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31f.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
def step(args, what):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True); log(f"{what}:\n" + r.stdout + r.stderr)
    if r.returncode: log(f"{what} failed: rp6k NOT started"); sys.exit()
    return r.stdout
PX = r"C:\PSCAD_work\rp6k\v2.pscx"
step([os.path.join(HERE, "make_replay.py"), "rp6k", "--settle", "v6i_b20s", "--src", r"C:\PSCAD_work\v6j12", "--t0", "12", "--tw", "5",
      "--pre", "10,11.4", "--relays", "--nuclear", "--agg", "30:0.02:46:0.12"], "make_replay rp6k")
step([os.path.join(HERE, "patch_drivers.py"), "--pscx", PX, "--t0", "12"], "patch_drivers")
step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", "RES_Plant", "--match", "Sbase=394.44", "--set", "Tforce=23.444"], "force event 3")
o = step([os.path.join(HERE, "set_live.py"), "--pscx", PX, "--cmp", "12.0=35.160"], "set_live")
if "on 1" not in o: log("HVDC compare not set: rp6k NOT started"); sys.exit()
import shutil; shutil.copy(os.path.join(HERE, "build_v6j.out"), os.path.join(HERE, "build_rp6k.out"))
out = open(os.path.join(HERE, "run_v2_rp6k.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), "rp6k", "--work", r"C:\PSCAD_work\rp6k", "--dur", "36.5", "--snap", "23.0",
                  "--no-health", "--affinity", "10", "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
log("launched rp6k (v6j12 + drivers + relays + aggregate stages + forced event 3; cold 0 -> 36.5 s, snapshot 23.0 s)")
