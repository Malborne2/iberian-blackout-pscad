"""S34 sec 14 (claude-main): per-SyncUnit tail values (TMECH, POUT, QOUT, VIT, DVR, DPGOV) of a run folder at its last
common sample, to identify the unit that fails run_v2's pre-release balance check.
usage: python iberia_eq/pscad/prerelease_dump.py <run folder> [--tail 0.2]"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load

ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--tail", type=float, default=0.2); ap.add_argument("--at", type=float, help="window end [s] (default: last sample)"); a = ap.parse_args()
t, c = load(a.folder, "v2")
n = min(len(v) for v in c.values()); t = t[:n]; te = a.at if a.at else t[n - 1]; m = (t > te - a.tail) & (t <= te)
units = sorted({k.split(":")[0] for k in c if "SyncUnit(" in k}, key=lambda s: int(s.split("(")[-1].rstrip(")")))
print(f"{a.folder}: window {te - a.tail:.3f}-{te:.3f} s")
print(f"{'unit':<22}" + "".join(f"{q:>9}" for q in ("TMECH", "POUT", "QOUT", "VIT", "DVR", "DPGOV")))
for u in units:
    row = [np.mean(np.asarray(c[f"{u}:{q}"][:n])[m]) if f"{u}:{q}" in c else float("nan") for q in ("TMECH", "POUT", "QOUT", "VIT", "DVR", "DPGOV")]
    print(f"{u:<22}" + "".join(f"{x:9.4f}" for x in row))
