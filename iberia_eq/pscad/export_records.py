r"""Export PSCAD run records and build files into the repository so the offline tools run without PSCAD (S31 sec 124).

usage: python iberia_eq\pscad\export_records.py --runs <run> [<run> ...] --builds <work> [<work> ...] [--pscx <work> ...] [--snap <run>:<file>]
- --runs: C:\PSCAD_work\v2_runs\<run> (legacy .out) -> data/records/<run>.npz: t (float64), names (str), data (float32, one row
  per channel; every channel of the run). legacy_out.load() reads it when the run folder is missing.
- --builds: C:\PSCAD_work\<work>\v2.gf81_x86\{Main.f, v2.map, SyncUnit.f, PumpUnit.f, RES_Plant.f} -> data/pscad_work/<work>/v2.gf81_x86
  (unit identity, settings and relay parameters for the tools).
- --pscx: also C:\PSCAD_work\<work>\v2.pscx (the case itself, 2.7 MB; for local PSCAD runs and pi-section data).
- --snap: copy a snapshot, e.g. v18g2b:v18g2b.snp -> data/pscad_work/v2_runs/<run>/<file> (stage-C restart point).
Prints sizes; GitHub refuses files > 100 MB.
"""
import argparse, os, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, REPO
SRC = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"); DST = os.path.join(REPO, "data", "pscad_work"); REC = os.path.join(REPO, "data", "records")
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="*", default=[]); ap.add_argument("--builds", nargs="*", default=[])
ap.add_argument("--pscx", nargs="*", default=[]); ap.add_argument("--snap", nargs="*", default=[]); A = ap.parse_args()
os.makedirs(REC, exist_ok=True)
for run in A.runs:
    t, c = load(os.path.join(SRC, "v2_runs", run), "v2"); names = list(c)
    out = os.path.join(REC, run + ".npz")
    np.savez_compressed(out, t=t, names=np.array(names), data=np.array([c[n] for n in names], dtype=np.float32))
    print(f"{run}: {len(names)} channels, r {t[0] - 12:.2f}-{t[-1] - 12:.2f}, {os.path.getsize(out) / 1e6:.1f} MB")
for w in A.builds:
    d = os.path.join(DST, w, "v2.gf81_x86"); os.makedirs(d, exist_ok=True)
    for f in ("Main.f", "v2.map", "SyncUnit.f", "PumpUnit.f", "RES_Plant.f"):
        sp = os.path.join(SRC, w, "v2.gf81_x86", f)
        if os.path.exists(sp): shutil.copy2(sp, d)
    print(f"build {w}: {sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) / 1e6:.1f} MB")
for w in A.pscx:
    os.makedirs(os.path.join(DST, w), exist_ok=True); shutil.copy2(os.path.join(SRC, w, "v2.pscx"), os.path.join(DST, w)); print(f"pscx {w}")
for s in A.snap:
    run, f = s.split(":"); d = os.path.join(DST, "v2_runs", run); os.makedirs(d, exist_ok=True)
    shutil.copy2(os.path.join(SRC, "v2_runs", run, f), d); print(f"snapshot {run}/{f}")
