r"""Granada (event 3) relay threshold for a target trip time on a recorded chain (S33 sec 3, claude-main).

usage: python iberia_eq\pscad\granada_thr.py <b1 run> <b2 run> --work <build folder> [--target 57.22]
Reads the Granada plant (trip label T_R1_Granada) from the build's Main.f (Vt1, Tt1, Trel), its VDF from the two records
(run root: env PSCAD_RUNS), VMF = lag(VDF, Trel) as RES_Plant.f, and prints: the trip time with the built Vt1, the highest
level VMF held for Tt1 before the target, VMF at the target, and the threshold that trips at the target on this path.
Caveat: after the recorded trip the path is that of a tripped plant (its own Q no longer absorbed), so levels after the
recorded trip are approximate; the result is checked in PSCAD.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("b1"); ap.add_argument("b2"); ap.add_argument("--work", required=True)
ap.add_argument("--target", type=float, default=57.22)
ap.add_argument("--work1", help="sec 150: build folder of the b1 record (default PSCAD_RUNROOT/<b1 minus b1>)"); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
def gra(work):
    """Granada instance label and its Main.f call values in this build (PSCAD renumbers module instances per build, sec 150)."""
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    return next((i, v) for i, v in zip(order, cl) if "Granada" in v[2])
inst, v = gra(A.work)
vt1, tt1, trel = float(v[14]), float(v[15]), float(v[28])
w1 = A.work1 or os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), re.sub(r"b1$", "", A.b1))
inst1 = gra(w1)[0]; print(f"Granada instance: {inst1} in {w1} (b1), {inst} in {A.work} (b2)")
R, Vd, Tr = [], [], []
for run, ins in ((A.b1, inst1), (A.b2, inst)):
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12; m = r > (R[-1][-1] if R else -1e9)
    R.append(r[m]); Vd.append(c[ins + ":VDF"][m]); Tr.append(c[ins + ":TRIP"][m])
jump = abs(Vd[1][:20].mean() - Vd[0][-20:].mean())
if jump > 0.004: sys.exit(f"VDF jumps {jump:.4f} pu at the b1/b2 seam: wrong instance or different path, refused")
r, vdf, tr = np.concatenate(R), np.concatenate(Vd), np.concatenate(Tr); dt = np.diff(r, prepend=r[0] - 1e-3)
vmf = np.empty_like(vdf); vmf[0] = vdf[0]
for k in range(1, len(vdf)): vmf[k] = vmf[k - 1] + (vdf[k] - vmf[k - 1]) * min(1.0, dt[k] / trel)
def trip(th):
    tm = 0.0
    for k in range(len(vmf)):
        tm = tm + dt[k] if vmf[k] > th else 0.0
        if tm >= tt1: return r[k]
rec = r[np.argmax(tr > 0.5)] if (tr > 0.5).any() else None
kt = int(np.searchsorted(r, A.target - tt1)); n = max(1, int(round(tt1 / np.median(dt))))
held = max(vmf[k:k + n].min() for k in range(0, kt - n))
thr = max(vmf[kt] - 0.0002, held + 0.0002)
print(f"Granada {inst}: built Vt1 {vt1:.4f} pu ({vt1 * 400:.1f} kV), Tt1 {tt1}, Trel {trel}; recorded trip r {rec}")
print(f"  VMF at r 50 / 51.57 / 55 / {A.target}: " + " / ".join(f"{np.interp(x, r, vmf):.4f}" for x in (50, 51.57, 55, A.target)))
print(f"  highest level held {tt1} s before r {A.target}: {held:.4f}; VMF at target {vmf[kt]:.4f}")
print(f"  threshold for r {A.target}: {thr:.4f} pu ({thr * 400:.1f} kV, {(thr - vt1) * 400:+.1f} kV vs built) -> trips at r {trip(thr)} on this path")
for d in (-0.5, 0.0, 0.5, 1.0, 1.5):
    th = thr + d / 400; print(f"    {th:.4f} ({th * 400:.1f} kV): trip r {trip(th)}")
# sec 147: finest settable threshold (4 decimals, as written into the case) whose trip on this path is closest to the target
cand = [(abs(rt - A.target), th, rt) for th in np.round(np.arange(round(vmf[:kt].max() - 0.003, 4), round(vmf.max() + 0.0002, 4), 0.0001), 4)
        if (rt := trip(th)) is not None]
if cand:
    d, th, rt = min(cand); print(f"  best 4-decimal threshold: {th:.4f} pu ({th * 400:.2f} kV) -> trips at r {rt:.3f} on this path")
