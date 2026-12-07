r"""Levenberg-Marquardt fit of the twin's Carmona bus CAR against Fig 1-8 as printed, r 0-76 (RUNLOG S32 sec 20, claude-mac).

usage: python iberia_eq/rms/lsq_car.py --name c1 [--iters 6] [--jobs 9] [--p0 G1,G6B,KQ2,KD6,GRA,KD1,X] [--k 0.3]
Model: tw_car.sh (em3.sh, v18 settings) with --tap CAR:WAN:k:X (rms_replay.py; the PSCAD form is patch_carmona.py).
Levers: G1 Q-hold gain, G6 / G7 gain, other units' gain, G6 droop, Granada relay dV [kV], G1 droop, tap reactance X [ohm]
(sets the CAR level; the moved load share k is fixed).
Residuals [kV]: CAR - Fig 1-8 mean over 13 windows (r 0-6, 6-12, ..., 66-72, 72-76: level and shape of the pre-event rise);
half weight: GRA at r 57.2 - 420.9 (Granada 417.9 + 3 kV Caparacena offset), BAD-TS r 70 - 434.0, BAD r 70 - 430.2,
CAC r 76.42 - 431.72; times x 2 kV/s: Granada trip - 57.22, Badajoz 4a - 76.44.
Each evaluation runs to r 77.5 (TEND 89.5). Per iteration: base + one finite-difference run per lever (parallel), three
damped steps (parallel); the best becomes the new base. Log sweep/lsqc_<name>.log.
"""
import argparse, os, re, subprocess, sys, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from carmona_ref import fig18
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--iters", type=int, default=6); ap.add_argument("--jobs", type=int, default=9)
ap.add_argument("--k", type=float, default=0.3); ap.add_argument("--extra", default=""); ap.add_argument("--p0", default="")
ap.add_argument("--tend", default="89.5")
ap.add_argument("--rf", action="store_true", help="lever RF: driver-shape end time r_full (--drv-shape fig3-5:RF, default 57)")
ap.add_argument("--drv", action="store_true", help="lever DRV: pre-event RES ramp + net load increase [MW] (rms_replay --ramp, default 500)"); a = ap.parse_args()
NAMES = ["G1", "G6B", "KQ2", "KD6", "GRA", "KD1", "X"]; LOGP = [True, True, True, True, False, True, True]
P0 = np.array([0.003883, 0.020288, 0.010048, 1.269, 12.92, 0.05, 10.0])
LO = np.array([0.0025, 0.008, 0.001, 0.5, 10.0, 0.02, 1.0]); HI = np.array([0.006, 0.06, 0.03, 3.0, 16.0, 1.5, 40.0])
if a.rf:
    NAMES.append("RF"); LOGP.append(False); P0 = np.r_[P0, 57.0]; LO = np.r_[LO, 40.0]; HI = np.r_[HI, 70.0]
if a.drv:
    NAMES.append("DRV"); LOGP.append(True); P0 = np.r_[P0, 500.0]; LO = np.r_[LO, 150.0]; HI = np.r_[HI, 1500.0]
if a.p0: P0 = np.array([float(x) for x in a.p0.split(",")])
to_u = lambda p: np.array([np.log(x) if lg else x for x, lg in zip(p, LOGP)])
to_p = lambda u: np.clip(np.array([np.exp(x) if lg else x for x, lg in zip(u, LOGP)]), LO, HI)
STEP = np.array([0.03, 0.05, 0.05, 0.10, 0.3, 0.10, 0.08] + ([1.5] if a.rf else []) + ([0.10] if a.drv else []))
LOG = os.path.join(H, "sweep", f"lsqc_{a.name}.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n"); print(m, flush=True)
tc, vc = fig18()
WIN = [(x, x + 6) for x in range(0, 72, 6)] + [(72, 76)]
def resid(tag, full=False):
    try: d = np.load(os.path.join(H, "sweep", f"cal_{tag}.npz"), allow_pickle=True)
    except Exception: return None
    r = d["t"] - 12; b = list(d["buses"]); V = d["V"] * (400 if d["V"].max() < 5 else 1); v = lambda n: V[:, b.index(n)]
    if r[-1] < 76.5: return None
    R = [float(np.mean(np.interp(tc[(tc >= a_) & (tc < b_)], r, v("CAR")) - vc[(tc >= a_) & (tc < b_)])) for a_, b_ in WIN]
    R += [0.5 * (np.interp(57.2, r, v("GRA")) - 420.9), 0.5 * (np.interp(70, r, v("BAD-TS")) - 434.0), 0.5 * (np.interp(70, r, v("BAD")) - 430.2),
          0.5 * (np.interp(76.42, r, v("CAC")) - 431.72)]
    txt = open(os.path.join(H, "sweep", f"cal_{tag}.log"), encoding="utf-8", errors="replace").read()
    g = re.search(r"r +([0-9.]+) s\): relay R1_Granada", txt); f4 = re.search(r"r +([0-9.]+) s\): relay R2_Badajoz4a", txt)
    R += [2 * ((float(g.group(1)) if g else 60.0) - 57.22), 2 * ((float(f4.group(1)) if f4 else 78.0) - 76.44)]
    return np.array(R)
def run(tag, p):
    pv = dict(zip(NAMES, p)); e = dict(os.environ)
    e.update(G1=f"{p[0]:.6f}", G6B=f"{p[1]:.5f}", KQ2=f"{p[2]:.6f}", GRA=f"{p[4]:.2f}", TEND=a.tend,
                                   USET2=f"G6_SW_CCGT=Kdrp={p[3]:.3f}+G1_Almaraz_II=Kdrp={p[5]:.3f}")
    subprocess.run(["sh", "tw_car.sh", tag, f"--tap CAR:WAN:{a.k}:{p[6]:.3f} " + (f"--drv-shape fig3-5:{pv['RF']:.2f} " if a.rf else "") + (f"--ramp {pv['DRV']:.1f} " if a.drv else "") + a.extra], cwd=H, env=e, capture_output=True)
    return resid(tag)
def batch(items):
    with ThreadPoolExecutor(a.jobs) as ex: return list(ex.map(lambda it: run(*it), items))
fmt = lambda p: ", ".join(f"{n} {x:.6g}" for n, x in zip(NAMES, p))
u = to_u(P0); lam = 1.0
log(f"start {a.name}: k {a.k}, p0 {fmt(P0)}; windows {WIN}")
for it in range(a.iters):
    items = [(f"{a.name}_i{it}_base", to_p(u))] + [(f"{a.name}_i{it}_d{j}", to_p(u + STEP * np.eye(len(u))[j])) for j in range(len(u))]
    res = batch(items); r0 = res[0]
    if r0 is None: log("base run failed"); break
    J = np.array([(rj - r0) / STEP[j] if rj is not None else np.zeros_like(r0) for j, rj in enumerate(res[1:])]).T
    log(f"iter {it}: base {fmt(to_p(u))} |r| {np.linalg.norm(r0):.2f} CAR rms {np.sqrt(np.mean(r0[:13] ** 2)):.2f}  r = {np.round(r0, 2).tolist()}")
    steps = []
    for lm in (lam * 0.3, lam, lam * 3):
        du = np.linalg.solve(J.T @ J + lm * np.diag(np.diag(J.T @ J) + 1e-6), -J.T @ r0); steps.append((lm, u + du))
    res2 = batch([(f"{a.name}_i{it}_s{k}", to_p(uu)) for k, (lm, uu) in enumerate(steps)])
    norms = [np.linalg.norm(rr) if rr is not None else 1e9 for rr in res2]; k = int(np.argmin(norms))
    log(f"   steps |r| = {np.round(norms, 2).tolist()} (lambda {[round(s[0], 3) for s in steps]})")
    if norms[k] < np.linalg.norm(r0): u = steps[k][1]; lam = steps[k][0]; log(f"   accepted {a.name}_i{it}_s{k}: {fmt(to_p(u))}  CAR rms {np.sqrt(np.mean(res2[k][:13] ** 2)):.2f}  r = {np.round(res2[k], 2).tolist()}")
    else: lam *= 4; log("   no improvement; lambda x 4")
log(f"done: {fmt(to_p(u))}")
