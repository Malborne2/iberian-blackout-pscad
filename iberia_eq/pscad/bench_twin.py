r"""Pre-launch twin benchmark of a chain against the best run (RUNLOG S34 sec 153, owner: benchmark against the best run in
twin / offline before launching a new PSCAD run; ref_check.py refuses every stage of a chain without a passing bench file).

Runs fullnet_swing on the best run's record (best_chain.json best_twin) twice: as recorded (base) and with the chain's twin keys
(best_chain.json chains.<chain>.twin), the same relay cascade in both. Metrics, as dip_opt (J) plus the two the v4x runs
exposed (sec 153):
  mad    MAD 400 kV minimum r 79.5-81.6 (dip)        swing  AC France exchange: r 76.2 value minus the r 77-80 minimum (MW)
  f495 / f49 / f48  Iberian frequency crossings       post   MAD maximum r 80.6-82.0 (post-dip overshoot)
PASS needs all of: J <= base J; swing >= 0.8 x base swing; each f crossing no further from the report than base + 0.15 s;
post <= base post + 5 kV. Writes logs_s34/bench_<chain>.txt ('BENCH PASS' / 'BENCH FAIL' + the table).

usage: python iberia_eq\pscad\bench_twin.py <chain>       (env PSCAD_RUNS, PSCAD_WORK; SCO_P0TOL / SCO_LF as dip_opt o18)
"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
ch = sys.argv[1]; J = json.load(open("best_chain.json", encoding="utf-8")); run = J["best_twin"]["run"]
tw = J["chains"][ch]["twin"]
from twin_cfg import BASE0, CL, RT, ENV                         # the calibrated twin of dip_opt (base J = o18 R0 when keys match)
env = dict(os.environ, **ENV); BV = f"{BASE0},{CL},{RT}"
dump = f"dumps/bench_{ch}"; os.makedirs("dumps", exist_ok=True)
cmd = [sys.executable, "fullnet_swing.py", run, "--from", "76.1", "--to", "83.0", "--quiet", "--var", f"ref{ch}:{BV}"] + ([f"cand{ch}:{BV},{tw}"] if tw else [])   # one --var (nargs *): a second --var replaces the first   # unique names: exc_chain caches per variant name (parallel benches collided)
r = subprocess.run(cmd, env=dict(env, FULLNET_DUMP=dump), capture_output=True, text=True)
if r.returncode or not os.path.exists(f"{dump}_ref{ch}.npz"): sys.exit("bench_twin: twin failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
import csv
_X = list(csv.DictReader(open(os.path.join("..", "..", "data", "targets_fig4-91.csv"), encoding="utf-8")))
_k = [k for k in _X[0] if k not in ("t_sim_s", "source")][0]
XT = np.array([float(x["t_sim_s"]) for x in _X if x[_k]]); XV = np.array([float(x[_k]) for x in _X if x[_k]])
REP = {78.5: 404.8, 79.0: 398.7, 79.5: 385.8, 80.5: 361.7, 81.0: 356.3}     # dip_opt (CAT, report)
FR = {"f495": 80.24, "f49": 80.62, "f48": 82.04}
def cross(t, f, x): j = np.flatnonzero((f < x) & (t > 79.0)); return float(t[j[0]]) if len(j) else np.nan
def metrics(nm):
    d = np.load(f"{dump}_{nm}.npz"); t = d["t"]; cat, mad, tie = d["mod_CAT"], d["mod_MAD"], d["mod_tieAC"]
    m = (t > 79.5) & (t < 81.6); rms = float(np.sqrt(np.mean([(np.interp(x, t, cat) - v) ** 2 for x, v in REP.items()])))
    f = {k: cross(t, d["mod_fIb"], x) for k, x in (("f495", 49.5), ("f49", 49.0), ("f48", 48.0))}
    w = (t >= 79.0) & (t <= 81.4); ex = float(np.sqrt(np.mean((tie[w] - np.interp(t[w], XT, XV)) ** 2)))
    Jv = (max(0, 420 - mad[m].min()) / 20 + rms / 50 + sum(abs(f[k] - FR[k]) / s for k, s in (("f495", .2), ("f49", .2), ("f48", .3)) if not np.isnan(f[k]))
          + 3 * sum(np.isnan(v) for v in f.values()) + ex / 1500)
    sw = float(np.interp(76.2, t, tie) - tie[(t >= 77) & (t <= 80)].min()); post = float(mad[(t >= 80.6) & (t <= 82.0)].max())
    return dict(J=Jv, mad=float(mad[m].min()), swing=sw, post=post, **f)
B = metrics(f"ref{ch}"); C = metrics(f"cand{ch}") if tw else B
ok = {"J": C["J"] <= B["J"] + 1e-9, "swing": C["swing"] >= 0.8 * B["swing"], "post": C["post"] <= B["post"] + 5,
      **{k: abs(C[k] - FR[k]) <= abs(B[k] - FR[k]) + 0.15 for k in FR}}
import hashlib; CFG = hashlib.sha1((BV + tw + json.dumps(J["best_twin"])).encode()).hexdigest()[:12]   # sec 154: a bench made with another twin set-up is stale
lines = [f"bench_twin {ch} on {run} (twin keys: {tw or 'none'})", f"twin-config {CFG}",
         f"{'metric':7s} {'best':>9s} {'chain':>9s}  ok"] + [f"{k:7s} {B[k]:9.2f} {C[k]:9.2f}  {'' if k not in ok else ('yes' if ok[k] else 'NO')}" for k in B]
lines.append("BENCH PASS" if all(ok.values()) else "BENCH FAIL: " + ", ".join(k for k, v in ok.items() if not v))
open(os.path.join("logs_s34", f"bench_{ch}.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))
sys.exit(0 if all(ok.values()) else 1)
