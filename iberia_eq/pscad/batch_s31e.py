r"""Scheduled first v6 cascade runs (S31 sec 33 / 37): rp6i and rp6j, launched together once v6i is confirmed in PSCAD.

usage: python iberia_eq\pscad\batch_s31e.py      (background; log batch_s31e.log next to this script)
Gate: run v6i_b20s finished ("outputs copied", no "RUN FAILED") and its snapshot v6i_b20s.snp (11.5 s) exists, i.e. v6i
is confirmed stable in PSCAD over 20 s including the 1,000 MW HVDC test step.
Cases (both from the same steps, different source case):
  rp6i  from C:\PSCAD_work\v6i : Spanish conventional units with the v6 Q loop (Kdrp 4, Kiq 0.005). Twin cascade
        (rms_replay.py --cascade --force3): no emergent over-voltage trip before the forced separation; numerical
        collapse after the nuclear trips (sweep/rp6i_twin_f3.log). Validation run of the twin's cascade prediction.
  rp6j  from C:\PSCAD_work\v6j : the same with the conventional units holding Q (PO 7.4 behaviour, [FR] Fig 4-2):
        Kdrp 0, Kiq 0.013. Twin: Badajoz 4a at r 79.3 s (report 76.5), 4b / 5b1 / Sevilla / TS3 / Caceres within
        0.5 s, PT pumps + LFDD 80.2 s, Cadiz 81.6 s, ES pumps 83.0 s (sweep/rp6i_twin_k013.log).
Steps per case:
  make_replay.py <case> --settle v6i_b20s --src <src> --t0 20 --tw 5 --pre 10,11.4 --relays --nuclear
    relay thresholds = v6i's own settled bus voltages at 10-11.4 s (before its 12 s HVDC test event) + the report's
    voltage rise at each trip (make_replay.py); nuclear trips of Table 3-1
  patch_drivers.py (sec 33-34): RES ramp 500 MW by 12:32:48 ([FR] p.13) + 317 MW net load step at 12:32:00 ([FR] Fig
    1-8) + rooftop PV band +7..+19 kV
  set_unit_params.py RES_Plant Sbase=394.44 Tforce=31.444: event 3 (Granada) forced at 12:32:57.22 (sec 37)
  set_live.py --cmp 12.0=43.160 : the HVDC block back at its replay time 12:33:23.960
  run COLD 0 -> 44.5 s (12:33:29.3), snapshot at 31.0 s (12:32:55, before event 3), --no-health (the cascade is meant
  to collapse; the pre-release balance check stays on). CPUs 6 and 8. BRKFR forced at 40.735 s.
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
    return r.returncode == 0, r.stdout
log("waiting for v6i_b20s")
while state("v6i_b20s") is None: time.sleep(60)
snp = r"C:\PSCAD_work\v2_runs\v6i_b20s\v6i_b20s.snp"
if state("v6i_b20s") != "done" or not os.path.exists(snp):
    log(f"v6i_b20s {state('v6i_b20s')}, snapshot {'found' if os.path.exists(snp) else 'MISSING'}: cascades NOT started"); sys.exit()
for k, (case, src, cpu) in enumerate((("rp6i", r"C:\PSCAD_work\v6i", "6"), ("rp6j", r"C:\PSCAD_work\v6j", "8"))):
    PX = rf"C:\PSCAD_work\{case}\v2.pscx"
    ok, _ = step([os.path.join(HERE, "make_replay.py"), case, "--settle", "v6i_b20s", "--src", src, "--t0", "20", "--tw", "5",
                  "--pre", "10,11.4", "--relays", "--nuclear"], f"make_replay {case}")
    ok = ok and step([os.path.join(HERE, "patch_drivers.py"), "--pscx", PX], f"patch_drivers {case}")[0]
    ok = ok and step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", "RES_Plant", "--match", "Sbase=394.44",
                      "--set", "Tforce=31.444"], f"force event 3 {case}")[0]
    if ok:
        ok, o = step([os.path.join(HERE, "set_live.py"), "--pscx", PX, "--cmp", "12.0=43.160"], f"set_live {case}"); ok = ok and "on 1" in o
    if not ok: log(f"{case}: a build step failed, NOT started"); continue
    shutil.copy(os.path.join(HERE, f"build_{os.path.basename(src)}.out"), os.path.join(HERE, f"build_{case}.out"))
    out = open(os.path.join(HERE, f"run_v2_{case}.out"), "w")
    subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), case, "--work", rf"C:\PSCAD_work\{case}", "--dur", "44.5", "--snap", "31.0",
                      "--no-health", "--affinity", cpu, "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
    log(f"launched {case} (from {src}: report drivers, relays, forced event 3, nuclear trips; cold 0 -> 44.5 s, snapshot 31.0 s, CPU {cpu})")
    if k == 0: time.sleep(90)
