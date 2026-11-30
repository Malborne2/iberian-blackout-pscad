r"""Build and launch a t0 = 12 s cascade case (S31 sec 39 / 43): rp6k (Kiq 0.013), rp6l (Kiq 0.011), ...

usage: python iberia_eq\pscad\batch_s31f.py [--name rp6k] [--kiq 0.013] [--cpu 10]      (log batch_s31f.log next to this script)
Source C:\PSCAD_work\v6j12 = v6j (PO 7.4 Q behaviour: conventional units Kdrp 0, Kiq 0.013) retimed with
retime_replay.py --old 20 --new 12 (owner: t0 = 12 s from now on). Steps:
  make_replay.py <name> --settle v6i_b20s --src C:\PSCAD_work\v6j12 --t0 12 --tw 5 --pre 10,11.4 --relays --nuclear
                 --agg 30:0.02:46:0.12   (twin calibration ag6: aggregates of WAN, BAD, CAC, SCE, GRA, SE trip 2 % at
                 +30 kV and 12 % at +46 kV above their own pre-event bus voltage; the Table 3-1 losses not on named plants)
  --kiq (if not 0.013): set_unit_params.py SyncUnit P0 = 660 / 1045 / 1692 / 570 / 290 / 320 / 330 (G1-G7) Kiq = value.
                 Sec 43: PSCAD's Q-hold voltage rise is stronger than the twin's (rp6j at 0.013 ~ twin at 0.0155), so the
                 twin's 0.013 corresponds to about 0.011 in PSCAD.
  patch_drivers.py --t0 12 (RES ramp 500 MW by 12:32:48, 317 MW step at 12:32:00, rooftop PV band +7..+19 kV)
  set_unit_params.py RES_Plant Sbase=394.44 Tforce=23.444 (event 3 forced, 12 + 57.22 / 5)
  set_live.py --cmp 12.0=35.160 (HVDC block at 12:33:23.960 = 12 + 15.2 + 7.96)
  run COLD 0 -> 36.5 s (12:33:29.3), snapshot at 23.0 s (before event 3), --no-health, CPU --cpu.
Twin prediction (rms_replay.py C:\PSCAD_work\v6i --design v6i --t0 12 ... --uset Kdrp 0 Kiq 0.013 --agg ...;
sweep/rp_t12_ag6.log): Badajoz 4a r 76.9 s, named group 77.0-77.4 s, aggregate stage 3 around 79-79.6 s; RES lost since
76 s: 539 / 2,067 / 2,004 / 3,471 MW at 77 / 78 / 79 / 79.6 s (report 731 / 1,644 / 2,855 / 3,828); peak import
4,505 MW (report 4,609); 49.5 Hz crossed at r 81.72 s after the forced separation (report 80.18 s).
"""
import argparse, os, shutil, subprocess, sys, time
ap = argparse.ArgumentParser(); ap.add_argument("--name", default="rp6k"); ap.add_argument("--kiq", type=float, default=0.013)
ap.add_argument("--cpu", default="10"); ap.add_argument("--agg", default="30:0.02:46:0.12")   # sec 46: a20 = 20:0.02:30:0.12
ap.add_argument("--kdrp", type=float, default=0.0)            # sec 48: Q droop of G1-G7 (v6j: 0); rp6k_d1 / d2 from the snapshot
A = ap.parse_args(); NAME = A.name
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31f.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
def step(args, what):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True); log(f"{what}:\n" + r.stdout + r.stderr)
    if r.returncode: log(f"{what} failed: {NAME} NOT started"); sys.exit()
    return r.stdout
PX = os.path.join(r"C:\PSCAD_work", NAME, "v2.pscx")
step([os.path.join(HERE, "make_replay.py"), NAME, "--settle", "v6i_b20s", "--src", r"C:\PSCAD_work\v6j12", "--t0", "12", "--tw", "5",
      "--pre", "10,11.4", "--relays", "--nuclear", "--agg", A.agg], f"make_replay {NAME}")
if abs(A.kiq - 0.013) > 1e-12 or A.kdrp != 0.0:                 # the source v6j12 carries Kiq 0.013, Kdrp 0 on G1-G7
    for p0 in (660.0, 1045.0, 1692.0, 570.0, 290.0, 320.0, 330.0):
        step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", "SyncUnit", "--match", f"P0={p0}", "--set", f"Kiq={A.kiq:g}",
              f"Kdrp={A.kdrp:g}"], f"Kiq / Kdrp P0 {p0}")
step([os.path.join(HERE, "patch_drivers.py"), "--pscx", PX, "--t0", "12"], "patch_drivers")
step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", "RES_Plant", "--match", "Sbase=394.44", "--set", "Tforce=23.444"], "force event 3")
o = step([os.path.join(HERE, "set_live.py"), "--pscx", PX, "--cmp", "12.0=35.160"], "set_live")
if "on 1" not in o: log(f"HVDC compare not set: {NAME} NOT started"); sys.exit()
shutil.copy(os.path.join(HERE, "build_v6j.out"), os.path.join(HERE, f"build_{NAME}.out"))
out = open(os.path.join(HERE, f"run_v2_{NAME}.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), NAME, "--work", os.path.join(r"C:\PSCAD_work", NAME), "--dur", "36.5", "--snap", "23.0",
                  "--no-health", "--affinity", A.cpu, "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
log(f"launched {NAME} (Kiq {A.kiq:g}, Kdrp {A.kdrp:g}, agg {A.agg}; v6j12 + drivers + relays + aggregate stages + forced event 3; cold 0 -> 36.5 s, snapshot 23.0 s)")
