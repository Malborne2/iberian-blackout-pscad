r"""Aggregate-stage tuning directly in PSCAD from rp6k's 23.0 s snapshot (S31 sec 45).

usage: python iberia_eq\pscad\batch_s31h.py --name rp6k_a20 --dv 20 30 [--sh 0.02 0.12] [--cpu 10]
Why: in rp6k (sec 44) the six southern zone aggregates (stages 2 / 3 at +30 / +46 kV above their pre-event bus voltage,
2 % / 12 %) never tripped. PSCAD's 400 kV voltage settles at 440-450 kV after the named-plant trips, below the stages, so
the about 1 GW of Table 3-1 losses they stand for is missing and the AC import peaks at 3.5 GW (report 4.6). The stage
thresholds are value-only RES_Plant parameters, so variants restart from rp6k's snapshot (23.0 s = 12:32:55, before
event 3) and simulate only 13.5 s.
Steps: copy C:\PSCAD_work\rp6k\v2.pscx -> C:\PSCAD_work\<name>; per aggregate (Sbase key, bus pre-event V as make_replay
logged it for rp6k in batch_s31f.log): Vt2 = (pre + dv2)/400, Vt3 = (pre + dv3)/400, Share2 / Share3 = --sh,
Share1 = 1 - Share2 - Share3; run from v2_runs\rp6k\rp6k.snp to 36.5 s, --no-health.
"""
import argparse, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--dv", type=float, nargs=2, required=True)
ap.add_argument("--sh", type=float, nargs=2, default=[0.02, 0.12]); ap.add_argument("--cpu", default="10")
ap.add_argument("--kdrp", type=float)                          # sec 47: Q droop of G1-G7 (rp6k: 0), active from the snapshot on
a = ap.parse_args()
log = open(os.path.join(HERE, "batch_s31f.log"), encoding="utf-8").read()
blk = log[log.index("make_replay rp6k"):]; blk = blk[:blk.index("launched rp6k")]
PRE = {m.group(1): float(m.group(2)) for m in re.finditer(r"aggregate Sbase (\S+)\s+bus \S+\s+pre\s+([\d.]+) kV", blk)}
if len(PRE) != 6: raise SystemExit(f"{len(PRE)} aggregate pre-event voltages found in batch_s31f.log (expected 6)")
dst = os.path.join(r"C:\PSCAD_work", a.name); os.makedirs(dst, exist_ok=True); px = os.path.join(dst, "v2.pscx")
shutil.copy(r"C:\PSCAD_work\rp6k\v2.pscx", px)
for sb, vm in PRE.items():
    r = subprocess.run([sys.executable, os.path.join(HERE, "set_unit_params.py"), "--pscx", px, "--defn", "RES_Plant", "--match", f"Sbase={sb}",
                        "--set", f"Vt2={(vm + a.dv[0]) / 400:.4f}", f"Vt3={(vm + a.dv[1]) / 400:.4f}", f"Share2={a.sh[0]:.4f}",
                        f"Share3={a.sh[1]:.4f}", f"Share1={1 - sum(a.sh):.4f}"], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode: raise SystemExit(1)
if a.kdrp is not None:
    for p0 in (660.0, 1045.0, 1692.0, 570.0, 290.0, 320.0, 330.0):
        r = subprocess.run([sys.executable, os.path.join(HERE, "set_unit_params.py"), "--pscx", px, "--defn", "SyncUnit", "--match", f"P0={p0}",
                            "--set", f"Kdrp={a.kdrp:g}"], capture_output=True, text=True); print(r.stdout.strip() or r.stderr.strip())
        if r.returncode: raise SystemExit(1)
shutil.copy(os.path.join(HERE, "build_rp6k.out"), os.path.join(HERE, f"build_{a.name}.out"))
out = open(os.path.join(HERE, f"run_v2_{a.name}.out"), "w")
subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), a.name, "--work", dst, "--from", r"C:\PSCAD_work\v2_runs\rp6k\rp6k.snp",
                  "--dur", "36.5", "--no-health", "--affinity", a.cpu, "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
print(f"launched {a.name}: aggregate stages +{a.dv[0]:g} / +{a.dv[1]:g} kV, shares {a.sh[0]:g} / {a.sh[1]:g}, from rp6k 23.0 s")
