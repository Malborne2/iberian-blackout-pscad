r"""Build and run design v8 in PSCAD in three stages (S31 sec 63; twin prediction rms/v8p.sh v8p_0.03_1.5).

usage: python iberia_eq\pscad\build_v8.py [--name v8] [--cpu 12]      (background; log build_v8.log next to this script)
Case C:\PSCAD_work\<name>:
  make_replay <name> --settle v6i_b20s --src C:\PSCAD_work\v6j12 --t0 12 --tw 5 --pre 10,11.4 --relays --nuclear (no --agg:
      the zone aggregates stay parked; their Table 3-1 losses come from patch_v8 step 4)
  SyncUnit Kdrp 1; Kiq G1 0.03, G6 0.2, G7 0.2, others 0.02 (RUNLOG S31 sec 59-63)
  patch_drivers --t0 12; patch_v8 (DGR ramp 525 MW to 12:32:55, E2 steps off, load beta 6, Table 3-1 losses on RF_S x1.5)
  Granada Tforce 23.444 (event 3 forced); named relays Trel 0.15 s (sec 61: VDF ripple); HVDC block set_live 12.0=35.160;
  BRKFR forced at 32.735 (PSCAD has no angle relay yet).
Stage 1: cold 0 -> 23.05 s, snapshot 23.0 s (r 55).  Relay thresholds from stage 1's own bus voltages (PMU mean over
  10.5-12.0 s) + offsets: report V at trip - report pre-event V (make_replay), Cádiz 26.6 kV (220 kV ratio 1.4), Segovia
  17.4 kV on CYL and Cuenca 28.4 kV on VAL (equivalents of the twin's MAD / SCE measuring points, twin v8p_0.03_1.5).
  Granada relay parked (forced).
Stage 2: snapshot 23.0 -> 27.25 s, snapshot 27.2 s (r 76).  Then Kiq x20 on G4, G5, G6, G7 (fast Q-hold in the
  real-time part, twin --kiq-rt 20).
Stage 3: snapshot 27.2 -> 36.5 s.  Tags <name>s1, <name>s2, <name>s3 in C:\PSCAD_work\v2_runs.
"""
import argparse, os, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--name", default="v8"); ap.add_argument("--cpu", default="12")
ap.add_argument("--split", action="store_true")     # S31 sec 66 (v9): Badajoz TS2 / TS3 on their own 14 ohm links (patch_split.py)
ap.add_argument("--qhold", action="store_true")     # S31 sec 67 (v10): QH / VH hold and Q-hold release at 11.5 s (patch_qhold.py)
ap.add_argument("--oos", action="store_true")
ap.add_argument("--meas0", action="store_true")     # S31 sec 69: named relays on the plant's filtered voltage VDF (MeasSide 0); the POI one-cycle RMS
                                                    # (MeasSide 1) reads 2-3 kV above the bus positive sequence (harmonics), VDF matches it within 0.2 kV
ap.add_argument("--resume", action="store_true")    # S31 sec 69: wait for a stage 1 started by an earlier orchestrator instead of starting it       # S31 sec 66 (v9): out-of-step trip of BRKFR from angle MAD - CEW (patch_oos.py), time trip parked
A = ap.parse_args(); N = A.name
LOG = os.path.join(HERE, f"build_{os.environ.get('BV8LOG', 'v8')}.log"); WORK = os.path.join(r"C:\PSCAD_work", N); PX = os.path.join(WORK, "v2.pscx"); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
def step(args, what):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True); log(f"{what}:\n" + r.stdout + r.stderr)
    if r.returncode: log(f"{what} failed: {N} stopped"); sys.exit(1)
    return r.stdout
def sup(defn, match, sets, what): return step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", defn, "--match", match, "--set", *sets], what)
def run(tag, args):
    shutil.copy(os.path.join(HERE, "build_v6j.out"), os.path.join(HERE, f"build_{tag}.out"))
    out = os.path.join(HERE, f"run_v2_{tag}.out")
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), tag, "--work", WORK, *args, "--no-health", "--affinity", A.cpu, "--priority", "High",
                          "--gui-affinity", "8-23"], cwd=HERE, stdout=open(out, "w"), stderr=subprocess.STDOUT)
    log(f"launched {tag}: {' '.join(args)}"); p.wait(); txt = open(out, errors="replace").read()
    if "RUN FAILED" in txt or "outputs copied" not in txt: log(f"{tag} failed (see {out}): {N} stopped"); sys.exit(1)
    log(f"{tag} done")
UNITS = {"660": "0.03", "1045": "0.02", "1692": "0.02", "570": "0.02", "290": "0.02", "320": "0.2", "330": "0.2"}
NAMED = {"394.44": ("GRA", None), "646.67": ("BAD_TS", 435.0 - 412.5), "161.11": ("BAD_TS", 438.7 - 412.5), "131.11": ("BAD_TS", 443.0 - 412.5),
         "120.00": ("BAD_TS", 447.7 - 412.5), "611.11": ("WAN_TS", 437.7 - 413.5), "170.00": ("WAN_TS", 26.6), "87.22": ("CAC", 444.3 - 406.0),
         "130.00": ("CYL", 17.4), "171.11": ("GRA", 448.6 - 415.0), "588.89": ("VAL", 28.4)}
if A.resume:
    s1o = os.path.join(HERE, f"run_v2_{N}s1.out")
    while not (os.path.exists(os.path.join(RUNS, f"{N}s1", f"{N}s1.snp")) and "outputs copied" in open(s1o, errors="replace").read()):
        if "RUN FAILED" in open(s1o, errors="replace").read(): log(f"{N}s1 failed: stopped"); sys.exit(1)
        time.sleep(30)
    log(f"resume: {N}s1 found")
if not os.path.exists(os.path.join(RUNS, f"{N}s1", f"{N}s1.snp")):
    step([os.path.join(HERE, "make_replay.py"), N, "--settle", "v6i_b20s", "--src", r"C:\PSCAD_work\v6j12", "--t0", "12", "--tw", "5", "--pre", "10,11.4",
          "--relays", "--nuclear"], f"make_replay {N}")
    for p0, kiq in UNITS.items(): sup("SyncUnit", f"P0={float(p0)}", [f"Kiq={kiq}", "Kdrp=1"], f"Kiq {kiq} Kdrp 1 on P0 {p0}")
    step([os.path.join(HERE, "patch_drivers.py"), "--pscx", PX, "--t0", "12"], "patch_drivers")
    step([os.path.join(HERE, "patch_v8.py"), "--pscx", PX], "patch_v8")
    if A.split: step([os.path.join(HERE, "patch_split.py"), "--pscx", PX], "patch_split")
    if A.oos: step([os.path.join(HERE, "patch_oos.py"), "--pscx", PX], "patch_oos")
    if A.qhold: step([os.path.join(HERE, "patch_qhold.py"), "--pscx", PX], "patch_qhold")
    sup("RES_Plant", "Sbase=394.44", ["Tforce=23.444", "Vt1=1.5"], "Granada forced, relay parked")
    for sb in NAMED:
        if sb != "394.44": sup("RES_Plant", f"Sbase={sb}", ["Trel=0.15"], f"Trel 0.15 on Sbase {sb}")
    o = step([os.path.join(HERE, "set_live.py"), "--pscx", PX, "--cmp", "12.0=35.160"], "HVDC block")
    if "on 1" not in o: log("HVDC compare not set: stopped"); sys.exit(1)
    run(f"{N}s1", ["--dur", "23.05", "--snap", "23.0"])
# relay thresholds from stage 1's own pre-event voltages
from legacy_out import load
from pmu import pmu
t, c = load(os.path.join(RUNS, f"{N}s1"), "v2"); w = (t >= 10.5) & (t < 12.0)
for sb, (bus, dv) in NAMED.items():
    if dv is None: continue
    q = pmu(t, c[f"V_{bus}[1]"], c[f"V_{bus}[2]"], c[f"V_{bus}[3]"], cycles=3); pre = float(np.mean(np.interp(t[w], q["t"], q["V"])))
    sup("RES_Plant", f"Sbase={sb}", [f"Vt1={(pre + dv) / 400:.4f}"] + (["MeasSide=0"] if A.meas0 else []), f"relay Sbase {sb} at {bus}: pre {pre:.1f} kV + {dv:.1f} = {pre + dv:.1f} kV")
if not os.path.exists(os.path.join(RUNS, f"{N}s2", f"{N}s2.snp")):
    for p0, kiq in UNITS.items(): sup("SyncUnit", f"P0={float(p0)}", [f"Kiq={kiq}"], f"stage-2 Kiq {kiq} on P0 {p0} (S31 sec 69: undo a failed stage 3)")
    run(f"{N}s2", ["--from", os.path.join(RUNS, f"{N}s1", f"{N}s1.snp"), "--dur", "27.25", "--snap", "27.2"])
for p0, kiq in (("570", "0.4"), ("290", "0.4"), ("320", "4.0"), ("330", "4.0")): sup("SyncUnit", f"P0={float(p0)}", [f"Kiq={kiq}"], f"Kiq x20 on P0 {p0}")
run(f"{N}s3", ["--from", os.path.join(RUNS, f"{N}s2", f"{N}s2.snp"), "--dur", "36.5"])
log(f"{N}: all three stages done")
