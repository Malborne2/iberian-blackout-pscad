r"""Levenberg-Marquardt fit of the pre-cascade blocks (r 0-76) of the real-time twin (S31 sec 82).

usage: python iberia_eq\rms\lsq_block12.py --name b1 [--iters 4] [--jobs 8] [--dtq 0.002:1:55]
Levers (log-scaled where positive gains): G1 Q-hold gain (0.0032), G6 / G7 gain (0.0216), other units' gain (0.00216),
G6 droop (1.5), Granada relay dV (13.0 kV), G1 droop (0.5, sec 84). Residuals [kV; times x 2 kV/s]: Carmona (Fig 1-10 level) mean error vs WAN over
r 0-30 / 30-57 / 57-76; GRA at r 57.2 vs 420.9 (Granada 417.9 + 3 kV Caparacena offset); Badajoz bay 434.0 / busbars 430.2 at
r 70; Caceres 431.72 at r 76.42; Granada trip vs 57.22 s; 4a vs 76.44 s. Each evaluation runs em3.sh to r 77.5 (--tend 89.5)
with the cascade-block settings of g1_14. Per iteration: base + one finite-difference run per lever (parallel), then three
damped steps (parallel); the best becomes the new base. Log sweep/lsq_<name>.log.
"""
import argparse, csv, os, re, subprocess, sys, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--iters", type=int, default=4); ap.add_argument("--jobs", type=int, default=8)
ap.add_argument("--dtq", default="0.002:1:55")
ap.add_argument("--extra", default="", help="sec 84: extra em3.sh options, e.g. '--dg 456 --pv-dv 9 21'")
ap.add_argument("--p0", default="", help="sec 84: comma list of start values (G1,G6B,KQ2,KD6,GRA,KD1)"); a = ap.parse_args()
NAMES = ["G1", "G6B", "KQ2", "KD6", "GRA", "KD1"]; LOGP = [True, True, True, True, False, True]   # KD1: G1 droop (sec 84)
P0 = np.array([0.0032, 0.0216, 0.00216, 1.5, 13.2, 0.5]); LO = np.array([0.0025, 0.01, 0.001, 0.8, 11.5, 0.05]); HI = np.array([0.0045, 0.06, 0.015, 2.5, 15.0, 1.5])   # sec 84: KQ2 to 0.015, KD1 to 0.05 (e1a on both bounds)
if a.p0: P0 = np.array([float(x) for x in a.p0.split(",")])
def to_u(p): return np.array([np.log(x) if lg else x for x, lg in zip(p, LOGP)])
def to_p(u): return np.clip(np.array([np.exp(x) if lg else x for x, lg in zip(u, LOGP)]), LO, HI)
STEP = np.array([0.03, 0.05, 0.05, 0.10, 0.3, 0.10])                                    # finite-difference steps in u
LOG = os.path.join(H, "sweep", f"lsq_{a.name}.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n"); print(m, flush=True)
D = os.path.join(H, "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
A35, B110 = rd("3-5"), rd("1-10"); ov = (B110["t_sim_s"] >= 50) & (B110["t_sim_s"] <= A35["t_sim_s"].max()) & np.isfinite(B110["V_carmona_kV"])
CSH = float(np.mean(B110["V_carmona_kV"][ov] - np.interp(B110["t_sim_s"][ov], A35["t_sim_s"], A35["V_carmona_kV"]))); mb = np.isfinite(B110["V_carmona_kV"])
tc = np.r_[A35["t_sim_s"][A35["t_sim_s"] < 50], B110["t_sim_s"][mb & (B110["t_sim_s"] >= 50)]]
vc = np.r_[A35["V_carmona_kV"][A35["t_sim_s"] < 50] + CSH, B110["V_carmona_kV"][mb & (B110["t_sim_s"] >= 50)]]
from carmona_ref import ref as _cref; tc, vc = _cref()                       # sec 86: Fig 1-8 + zone offset (env CARMONA_REF=fig110: old)
def resid(tag):
    try: d = np.load(os.path.join(H, "sweep", f"cal_{tag}.npz"), allow_pickle=True)
    except Exception: return None
    r = d["t"] - 12; b = list(d["buses"]); V = d["V"] * (400 if d["V"].max() < 5 else 1); v = lambda n: V[:, b.index(n)]
    R = []
    for a_, b_ in ((0, 30), (30, 57), (57, 76)):
        m = (tc >= a_) & (tc < b_); R.append(float(np.mean(np.interp(tc[m], r, v("WAN")) - vc[m])))
    R += [np.interp(57.2, r, v("GRA")) - 420.9, np.interp(70, r, v("BAD-TS")) - 434.0, np.interp(70, r, v("BAD")) - 430.2, np.interp(76.42, r, v("CAC")) - 431.72]
    txt = open(os.path.join(H, "sweep", f"cal_{tag}.log"), encoding="utf-8", errors="replace").read()
    g = re.search(r"r +([0-9.]+) s\): relay R1_Granada", txt); f4 = re.search(r"r +([0-9.]+) s\): relay R2_Badajoz4a", txt)
    R += [2 * ((float(g.group(1)) if g else 60.0) - 57.22), 2 * ((float(f4.group(1)) if f4 else 78.0) - 76.44)]
    return np.array(R)
def run(tag, p):
    e = dict(os.environ); e.update(G1=f"{p[0]:.6f}", G6B=f"{p[1]:.5f}", KQ2=f"{p[2]:.6f}", USET2=f"G6_SW_CCGT=Kdrp={p[3]:.3f}+G1_Almaraz_II=Kdrp={p[5]:.3f}", GRA=f"{p[4]:.2f}")
    subprocess.run(["sh", "em3.sh", tag, "24:0.15:2.3 30:0.15:1.0", f"--tend 89.5 --dt-quiet {a.dtq} {a.extra}"], cwd=H, env=e, capture_output=True)
    return resid(tag)
def batch(items):
    with ThreadPoolExecutor(a.jobs) as ex: return list(ex.map(lambda it: run(*it), items))
u = to_u(P0); lam = 1.0
for it in range(a.iters):
    items = [(f"{a.name}_i{it}_base", to_p(u))] + [(f"{a.name}_i{it}_d{j}", to_p(u + STEP * np.eye(len(u))[j])) for j in range(len(u))]
    res = batch(items); r0 = res[0]
    if r0 is None: log("base run failed"); break
    J = np.array([(rj - r0) / STEP[j] if rj is not None else np.zeros_like(r0) for j, rj in enumerate(res[1:])]).T
    log(f"iter {it}: base {dict(zip(NAMES, np.round(to_p(u), 6)))} |r| {np.linalg.norm(r0):.2f}  r = {np.round(r0, 2).tolist()}")
    steps = []
    for lm in (lam * 0.3, lam, lam * 3):
        du = np.linalg.solve(J.T @ J + lm * np.diag(np.diag(J.T @ J) + 1e-6), -J.T @ r0); steps.append((lm, u + du))
    res2 = batch([(f"{a.name}_i{it}_s{k}", to_p(uu)) for k, (lm, uu) in enumerate(steps)])
    norms = [np.linalg.norm(rr) if rr is not None else 1e9 for rr in res2]; k = int(np.argmin(norms))
    log(f"   steps |r| = {np.round(norms, 2).tolist()} (lambda {[round(s[0], 2) for s in steps]})")
    if norms[k] < np.linalg.norm(r0): u = steps[k][1]; lam = steps[k][0]; log(f"   accepted s{k}: {dict(zip(NAMES, np.round(to_p(u), 6)))}  r = {np.round(res2[k], 2).tolist()}")
    else: lam *= 4; log("   no improvement; lambda x 4")
log(f"done: {dict(zip(NAMES, np.round(to_p(u), 6)))}")
