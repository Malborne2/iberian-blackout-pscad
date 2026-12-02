r"""CMA-ES fit of the cascade block (r >= 76) of the real-time twin, on forked twin workers (S31 sec 82).

usage: python iberia_eq\rms\cma_cascade.py --name c1 [--workers 16] [--gens 20] [--base-env "GRA=13.0"] [--start g1_14]
Workers: `em3.sh <name>_wK` with --fork-at 75.9 --variants sweep/cmaq_<name> --worker wK: each computes the shared prefix
(0 -> r 75.9, k6_g / g1_14 design) once, then serves one candidate per generation (~1 min). Candidate = 11 parameters in
physical bounds, searched in [0, 1] (standard CMA-ES, Hansen's tutorial form, population = workers):
  aggregate OV stages on every zone aggregate (PSCAD RES_Plant form: stage 3 takes the remainder share 1 - s1 - s2)
    dV1 20-30 kV, s1 0.05-0.25, Tt1 0.5-3.0 s;  dV2 28-40 kV, s2 0.05-0.25, Tt2 0.1-1.5 s;  dV3 40-60 kV, Tt3 0.1-0.6 s
  nuclear UF: G2 47.5-48.0 Hz ([CA] 47.79 Hz), G1 / G3 46.0-47.6 Hz ([CA]: a unit at 46.15 Hz);  post-76 gain ramp 1.0-4.0 s;
  out-of-step trip delay after the first 120 deg crossing 0-2.5 s (two-beat DRS, [FR] p.182-183)
Objective: score_all.py SCORE (V + 2 T + L). Log sweep/cma_<name>.log; best candidate's twin tag printed each generation.
"""
import argparse, os, re, subprocess, sys, time
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--workers", type=int, default=16); ap.add_argument("--gens", type=int, default=20)
ap.add_argument("--base-env", default="GRA=13.0"); ap.add_argument("--sigma", type=float, default=0.25)
ap.add_argument("--extra", default="", help="sec 84: extra em3.sh options for the prefix, e.g. '--dg 456 --pv-dv 9 21'")
ap.add_argument("--fork", type=float, default=75.9, help="sec 91: fork time; 50 = the stage thresholds act through the voltage rise too (as in PSCAD, where they are set before B1)")
ap.add_argument("--krt", action="store_true", help="sec 84: 13th lever, post-76 Q-hold gain multiplier --kiq-rt 100-3000 (log)")
ap.add_argument("--x0", default="", help="comma list of the 11 start values (default: g1_14 + remainder at +52 kV)"); a = ap.parse_args()
B = np.array([(20, 30), (0.05, 0.25), (0.5, 4.0), (28, 40), (0.05, 0.25), (0.1, 1.5), (40, 60), (0.1, 0.6), (47.5, 48.0), (46.0, 47.6), (1.0, 4.0), (0.0, 2.5)], float)   # G1/G3 to 46.0 ([CA]: a unit at 46.15 Hz; c2)
X0 = np.array([24, 0.15, 2.3, 30, 0.15, 1.0, 52, 0.3, 47.79, 47.5, 2.5, 0.0])            # g1_14 stages + remainder at +52 kV (n3_52)
if a.krt: B = np.vstack([B, [np.log(100.0), np.log(3000.0)]]); X0 = np.r_[X0, np.log(800.0)]       # sec 84: log-scaled
if a.x0: X0 = np.array([float(v) for v in a.x0.split(',')])
Z = "A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A6_CYL,A7_VAL,A7b_SE_R12,A8_PTS,A9_ARA"
Q = os.path.join(H, "sweep", f"cmaq_{a.name}"); os.makedirs(Q, exist_ok=True); LOG = os.path.join(H, "sweep", f"cma_{a.name}.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n"); print(m, flush=True)
def args_of(x):
    s1, s2 = x[1], x[4]; s3 = max(0.0, 1.0 - s1 - s2)
    return (f"--agg {Z}:{x[0]:.2f}:{s1:.4f}:{x[2]:.3f} {Z}:{x[3]:.2f}:{s2:.4f}:{x[5]:.3f} {Z}:{x[6]:.2f}:{s3:.4f}:{x[7]:.3f} "
            f"--nuc-uf 47.5:0.2:G2={x[8]:.3f},G1={x[9]:.3f},G3={x[9]:.3f} --kiq-rt-ramp {x[10]:.2f}" + (f" --oos-delay {x[11]:.2f}" if len(x) > 11 else "")
            + (f" --kiq-rt {np.exp(x[12]):.0f}" if len(x) > 12 else ""))
# ---- workers
env = dict(os.environ); [env.__setitem__(*kv.split("=", 1)) for kv in a.base_env.split()]
procs = []
for k in range(a.workers):
    e = dict(env); procs.append(subprocess.Popen(["sh", "em3.sh", f"{a.name}_w{k}", "24:0.15:2.3 30:0.15:1.0", f"--fork-at {a.fork:g} --variants sweep/cmaq_{a.name} --worker w{k} {a.extra}"], cwd=H, env=e,
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
log(f"{a.workers} workers started (prefix to r 75.9 each); queue {Q}")
def score(tag):
    r = subprocess.run([sys.executable, "score_all.py", tag], cwd=H, capture_output=True, text=True).stdout
    m = re.search(r"SCORE\s+([0-9.]+)", r); return (float(m.group(1)) if m else 99.0), r.strip()
def evaluate(gen, X):
    tags = []
    for k, x in enumerate(X):
        tag = f"{a.name}_g{gen:02d}_{k:02d}"; tags.append(tag)
        open(os.path.join(Q, f"{tag}.w{k % a.workers}.job"), "w").write(f"{tag}|{args_of(x)}\n")
    while any(not os.path.exists(os.path.join(Q, f"{t}.w{k % a.workers}.done")) for k, t in enumerate(tags)):
        if all(p.poll() is not None for p in procs): log("all workers ended"); sys.exit(1)
        time.sleep(5)
    return [score(t) for t in tags], tags
# ---- CMA-ES in normalised space u = (x - lo) / (hi - lo)
n = len(X0); lam = a.workers; mu = lam // 2
w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1)); w /= w.sum(); mueff = 1 / np.sum(w ** 2)
cc = (4 + mueff / n) / (n + 4 + 2 * mueff / n); cs = (mueff + 2) / (n + mueff + 5); c1 = 2 / ((n + 1.3) ** 2 + mueff)
cmu = min(1 - c1, 2 * (mueff - 2 + 1 / mueff) / ((n + 2) ** 2 + mueff)); damps = 1 + 2 * max(0, np.sqrt((mueff - 1) / (n + 1)) - 1) + cs
chiN = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n ** 2))
m = (X0 - B[:, 0]) / (B[:, 1] - B[:, 0]); sigma = a.sigma; C = np.eye(n); pc = np.zeros(n); ps = np.zeros(n)
best = (99, None, None); rng = np.random.default_rng(82)
for g in range(a.gens):
    Dd, Bv = np.linalg.eigh(C); Dd = np.sqrt(np.maximum(Dd, 1e-20)); Zs = rng.standard_normal((lam, n)); Ys = Zs @ np.diag(Dd) @ Bv.T
    U = np.clip(m + sigma * Ys, 0, 1); X = B[:, 0] + U * (B[:, 1] - B[:, 0])
    if g == 0: U[0] = m; X[0] = X0                                               # the start point itself in generation 0
    res, tags = evaluate(g, X); f = np.array([r[0] for r in res]); idx = np.argsort(f)
    if f[idx[0]] < best[0]: best = (f[idx[0]], tags[idx[0]], X[idx[0]])
    log(f"gen {g:2d}: best {f[idx[0]]:.2f} ({tags[idx[0]]}), median {np.median(f):.2f}, sigma {sigma:.3f}; overall best {best[0]:.2f} {best[1]}")
    log("   " + res[idx[0]][1]); log("   args " + args_of(X[idx[0]]))
    Yw = (U[idx[:mu]] - m) / sigma; mo = m.copy(); m = m + sigma * (w @ Yw)
    Cinvh = Bv @ np.diag(1 / Dd) @ Bv.T; ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * mueff) * Cinvh @ (m - mo) / sigma
    hs = np.linalg.norm(ps) / np.sqrt(1 - (1 - cs) ** (2 * (g + 1))) / chiN < 1.4 + 2 / (n + 1)
    pc = (1 - cc) * pc + hs * np.sqrt(cc * (2 - cc) * mueff) * (m - mo) / sigma
    C = (1 - c1 - cmu) * C + c1 * (np.outer(pc, pc) + (1 - hs) * cc * (2 - cc) * C) + cmu * (Yw.T * w) @ Yw
    sigma *= np.exp((cs / damps) * (np.linalg.norm(ps) / chiN - 1)); m = np.clip(m, 0, 1)
    if sigma < 0.01: log("sigma below 0.01: converged"); break
open(os.path.join(Q, "STOP"), "w").write("stop"); log(f"done: best {best[0]:.2f} {best[1]}: {args_of(best[2])}")
