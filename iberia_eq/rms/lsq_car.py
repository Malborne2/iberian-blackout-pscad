r"""Levenberg-Marquardt fit of the twin's Carmona bus CAR against Fig 1-8 as printed (RUNLOG S32 sec 20, claude-mac).

usage: python iberia_eq/rms/lsq_car.py --name c1 [--iters 6] [--jobs 9] [--levers G1,G6B,...] [--p0 name=value,...] [--k 0.3]
       [--pre] [--extra "..."]
Model: tw_car.sh (em3.sh, v18 settings) with --tap CAR:WAN:k:X (rms_replay.py; the PSCAD form is patch_carmona.py).
Levers (--levers picks a subset; the others stay at their --p0 / default value):
  G1 G1 Q-hold gain, G6B G6 / G7 gain, KQ2 other units' gain, KD6 G6 droop, KD1 G1 droop, GRA Granada relay dV [kV],
  X tap reactance [ohm] (CAR level; the moved load share k is fixed), RF driver-shape end time r_full [s] (--drv-shape fig3-5:RF),
  DRV pre-event RES ramp [MW] (rms_replay --ramp; with --dg the driver total), PSS stabiliser gain Kpss on G4-G7 (design v6j_x16
  has Kpss 0: the 1 Hz ringing after the Granada trip, r 60-65, is undamped; Fig 1-8 shows a clean step; no report value, 0-20).
Report bounds (owner, S32 sec 20: no lever may contradict the report):
  DRV 450-550 MW: [FR] p.13 "large RES generators in Spain decreased by approximately 500 MW" from 12:32:00 to 12:32:48;
  RF 48-57 s: the same sentence (decline over 48 s) and the Fig 3-5 export decline, which levels off by r 57;
  the rooftop-PV band stays at 9 / 21 kV and --dg at 456 MW (not levers): with them the pre-event loss is 456 + 69 MW
  tripped by r 57 = 525 MW = [FR] p.122 / p.289 (317 MW net load + 208 MW wind / solar), with the LV-PV share near the
  ~77 MW of Fig 4-80. Moving the band alone (p1 pushed it to 15 / 30) would drop the 69 MW and break that total.
  Gains / droops / GRA are model parameters with no report value (fitted); X sets the Carmona level ([inf] tap length).
Residuals [kV]: CAR - Fig 1-8 mean over windows of 6 s (r 0-6, ..., 66-72, 72-76: level and shape of the pre-event rise);
full mode: 3 s windows over r 48-60 (around Granada, owner: the part after r 48 needs more weight).
Default (full): plus, at half weight, GRA at r 57.2 - 420.9, BAD-TS r 70 - 434.0, BAD r 70 - 430.2, CAC r 76.42 - 431.72, and
times x 2 kV/s: Granada trip - 57.22, Badajoz 4a - 76.44; and 2 x max(0, max BAD-TS over r 60-76 - 434.6 kV): a smooth form of
"4a (pick-up 434.9 kV at BAD-TS) did not trip before r 76.44" ([FR] Table 3-1), since the trip time alone jumps between runs;
and 3 x (GRA at r 57.22 - Granada relay threshold): the smooth form of "Granada tripped at 12:32:57.22" (event 3).
Each run to r 77.5 (TEND 89.5).
--pre: only the windows before Granada (r 0-57, last window 54-57), runs to r 58 (TEND 70): the smooth part, free of relay
timing jumps; use it first, then a full fit of the relay levers.
Per iteration: base + one finite-difference run per lever (parallel), three damped steps (parallel); the best becomes the new
base. Log sweep/lsqc_<name>.log.
"""
import argparse, os, re, subprocess, sys, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from carmona_ref import fig18
#        name   default   lo       hi      log    FD step (in log or linear units)
LEV = {"G1": (0.003883, 0.0025, 0.006, True, 0.03), "G6B": (0.020288, 0.008, 0.06, True, 0.05),
       "KQ2": (0.010048, 0.001, 0.03, True, 0.05), "KD6": (1.269, 0.5, 3.0, True, 0.10), "GRA": (12.92, 10.0, 16.0, False, 0.3),
       "KD1": (0.05, 0.02, 1.5, True, 0.10), "X": (10.0, 1.0, 40.0, True, 0.08), "RF": (57.0, 48.0, 57.0, False, 1.5),
       "DRV": (500.0, 450.0, 550.0, True, 0.05), "PSS": (0.0, 0.0, 20.0, False, 2.0)}
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--iters", type=int, default=6); ap.add_argument("--jobs", type=int, default=9)
ap.add_argument("--k", type=float, default=0.3); ap.add_argument("--extra", default=""); ap.add_argument("--p0", default="")
ap.add_argument("--levers", default="G1,G6B,KQ2,KD6,GRA,KD1,X"); ap.add_argument("--pre", action="store_true")
ap.add_argument("--tend"); a = ap.parse_args()
TEND = a.tend or ("70" if a.pre else "89.5")
VAL = {n: v[0] for n, v in LEV.items()}
for kv in filter(None, a.p0.split(",")): n, v = kv.split("="); VAL[n] = float(v)
FIT = a.levers.split(","); LO = np.array([LEV[n][1] for n in FIT]); HI = np.array([LEV[n][2] for n in FIT])
LOGP = [LEV[n][3] for n in FIT]; STEP = np.array([LEV[n][4] for n in FIT])
to_u = lambda p: np.array([np.log(x) if lg else x for x, lg in zip(p, LOGP)])
to_p = lambda u: np.clip(np.array([np.exp(x) if lg else x for x, lg in zip(u, LOGP)]), LO, HI)
LOG = os.path.join(H, "sweep", f"lsqc_{a.name}.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n"); print(m, flush=True)
tc, vc = fig18()
WIN = ([(x, x + 6) for x in range(0, 54, 6)] + [(54, 57)] if a.pre else
       [(x, x + 6) for x in range(0, 48, 6)] + [(x, x + 3) for x in range(48, 60, 3)] + [(x, x + 6) for x in range(60, 72, 6)] + [(72, 76)])
NW = len(WIN)
def resid(tag):
    try: d = np.load(os.path.join(H, "sweep", f"cal_{tag}.npz"), allow_pickle=True)
    except Exception: return None
    r = d["t"] - 12; b = list(d["buses"]); V = d["V"] * (400 if d["V"].max() < 5 else 1); v = lambda n: V[:, b.index(n)]
    if r[-1] < WIN[-1][1] + 0.5: return None
    R = [float(np.mean(np.interp(tc[(tc >= a_) & (tc < b_)], r, v("CAR")) - vc[(tc >= a_) & (tc < b_)])) for a_, b_ in WIN]
    if a.pre: return np.array(R)
    R += [0.5 * (np.interp(57.2, r, v("GRA")) - 420.9), 0.5 * (np.interp(70, r, v("BAD-TS")) - 434.0), 0.5 * (np.interp(70, r, v("BAD")) - 430.2),
          0.5 * (np.interp(76.42, r, v("CAC")) - 431.72)]
    txt = open(os.path.join(H, "sweep", f"cal_{tag}.log"), encoding="utf-8", errors="replace").read()
    g = re.search(r"r +([0-9.]+) s\): relay R1_Granada", txt); f4 = re.search(r"r +([0-9.]+) s\): relay R2_Badajoz4a", txt)
    R += [2 * ((float(g.group(1)) if g else 60.0) - 57.22), 2 * ((float(f4.group(1)) if f4 else 78.0) - 76.44)]
    m_ = (r >= 60) & (r < 76); R += [2 * max(0.0, float(v("BAD-TS")[m_].max()) - 434.6)]   # 4a must not pick up before r 76.44
    gt = re.search(r"relay R1_Granada \(([0-9.]+) > ([0-9.]+) kV\)", txt)                   # smooth Granada: GRA reaches the threshold at r 57.22
    R += [3 * (float(np.interp(57.22, r, v("GRA"))) - float(gt.group(2))) if gt else 3 * -2.0]
    return np.array(R)
def full(p):
    q = dict(VAL); q.update(zip(FIT, p)); return q
def run(tag, p):
    q = full(p); e = dict(os.environ)
    e.update(G1=f"{q['G1']:.6f}", G6B=f"{q['G6B']:.5f}", KQ2=f"{q['KQ2']:.6f}", GRA=f"{q['GRA']:.2f}", TEND=TEND,
             USET2=f"G6_SW_CCGT=Kdrp={q['KD6']:.3f}+G1_Almaraz_II=Kdrp={q['KD1']:.3f}"
             + "".join(f"+{u}=Kpss={q['PSS']:.2f}" for u in ("G4_N_thermal", "G5_N_hydro", "G6_SW_CCGT", "G7_E_CCGT") if q["PSS"] > 0))
    ex = (f"--tap CAR:WAN:{a.k}:{q['X']:.3f} --drv-shape fig3-5:{q['RF']:.2f} --ramp {q['DRV']:.1f} "
          f"{a.extra}")
    subprocess.run(["sh", "tw_car.sh", tag, ex], cwd=H, env=e, capture_output=True)
    return resid(tag)
def batch(items):
    with ThreadPoolExecutor(a.jobs) as ex: return list(ex.map(lambda it: run(*it), items))
fmt = lambda p: ", ".join(f"{n} {x:.6g}" for n, x in full(p).items())
u = to_u(np.array([VAL[n] for n in FIT])); lam = 1.0
log(f"start {a.name}: k {a.k}, fit {FIT}, {'pre (r 0-57)' if a.pre else 'full'}, TEND {TEND}, p0 {fmt(to_p(u))}")
for it in range(a.iters):
    items = [(f"{a.name}_i{it}_base", to_p(u))] + [(f"{a.name}_i{it}_d{j}", to_p(u + STEP * np.eye(len(u))[j])) for j in range(len(u))]
    res = batch(items); r0 = res[0]
    if r0 is None: log("base run failed"); break
    J = np.array([(rj - r0) / STEP[j] if rj is not None else np.zeros_like(r0) for j, rj in enumerate(res[1:])]).T
    log(f"iter {it}: base {fmt(to_p(u))} |r| {np.linalg.norm(r0):.2f} CAR rms {np.sqrt(np.mean(r0[:NW] ** 2)):.2f}  r = {np.round(r0, 2).tolist()}")
    steps = []
    for lm in (lam * 0.3, lam, lam * 3):
        du = np.linalg.solve(J.T @ J + lm * np.diag(np.diag(J.T @ J) + 1e-6), -J.T @ r0); steps.append((lm, u + du))
    res2 = batch([(f"{a.name}_i{it}_s{k}", to_p(uu)) for k, (lm, uu) in enumerate(steps)])
    norms = [np.linalg.norm(rr) if rr is not None else 1e9 for rr in res2]; k = int(np.argmin(norms))
    log(f"   steps |r| = {np.round(norms, 2).tolist()} (lambda {[round(s[0], 3) for s in steps]})")
    if norms[k] < np.linalg.norm(r0): u = steps[k][1]; lam = steps[k][0]; log(f"   accepted {a.name}_i{it}_s{k}: {fmt(to_p(u))}  CAR rms {np.sqrt(np.mean(res2[k][:NW] ** 2)):.2f}  r = {np.round(res2[k], 2).tolist()}")
    else: lam *= 4; log("   no improvement; lambda x 4")
log(f"done: {fmt(to_p(u))}")
