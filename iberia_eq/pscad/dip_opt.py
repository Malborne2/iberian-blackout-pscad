r"""Unattended offline optimizer for the slip dip (RUNLOG S34c sec 110, claude-main). Token-saving: writes everything to
logs_s34/opt_<tag>.txt and prints only the final top list.

Closed loop on a stage-C record as dip_screen.sh (xew=15, relays at Table 3-3 times, aggregates closed, rpre=1), N parallel runs.
Stage 1: each lever alone at its levels (sensitivity). Stage 2: random combinations of the levers that improved J in stage 1,
around their best levels. Objective (lower = better; 0 = report):
  J = max(0, 420 - MADmin)/20 + rmsCAT/50 + |f<49.5 - 80.24|/0.2 + |f<49 - 80.62|/0.2 + |f<48 - 82.04|/0.3 + exchRMS/1500
usage: python iberia_eq/pscad/dip_opt.py <tag> [--n2 60] [--par 7] [--run v38gk3ec]
"""
import argparse, os, random, re, subprocess, sys, itertools, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rms"))
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--n2", type=int, default=60); ap.add_argument("--par", type=int, default=7)
ap.add_argument("--run", default="v38gk3ec"); A = ap.parse_args()
from twin_cfg import BASE0, CL, RT, chain_keys                  # S34 sec 153: shared with bench_twin.py
BASE = ",".join(x for x in (chain_keys(A.run), BASE0) if x) + ("," + os.environ["OPT_FIX"] if os.environ.get("OPT_FIX") else "")
if os.environ.get("OPT_CL"): CL = os.environ["OPT_CL"]          # S36 sec 22: closed-loop set override (e.g. aggcl=0, RES from the record)
if os.environ.get("OPT_RT") == "0": RT = "rshift=0"                 # S36 sec 22: no report-time shift (record trips already at report times)
# lever: levels (A = controls, B = network); keys as fullnet_swing / exc_chain
LEV = {"ka.C": [1.5, 2, 3], "ka.T": [1.5, 2], "ka.E": [1.5, 2], "vrmax.A": [9, 12], "pssk.P": [0, 0.5], "pssl.P": [0.05],
       "kiq.T": [0], "kiq.C": [0], "kuel.A": [0], "emof": [50.2],
       "cew": [1.5, 2], "catfr": [1.5, 2], "ccs": [0.7, 1.3], "lx.ARA-CAT": [0.5, 0.7], "lx.FR-N": [1.3],
       "lx.BAD-BADTS": [0.5], "lx.WAN-WANTS": [0.5], "lx.GRA-GRA-TS": [0.5]}
import json
if os.environ.get("OPT_LEV"): LEV = json.loads(os.environ["OPT_LEV"])   # lever set override (JSON)
REP = {78.5: 404.8, 79.0: 398.7, 79.5: 385.8, 80.5: 361.7, 81.0: 356.3}
LOG = os.path.join("logs_s34", f"opt_{A.tag}.txt"); 
if os.path.exists(LOG) and not os.environ.get("OPT_APPEND"): sys.exit(f"dip_opt: {LOG} exists (tag used before; sec 156: rounds mixed in opt_o19.txt): pick a new tag")
from twin_cfg import ENV as _ENV                                    # S34 sec 156: same twin environment as bench_twin / os_screen
env = dict(os.environ, **_ENV)
def keystr(d): return ",".join(f"{k}={v:g}" for k, v in d.items())
def launch(name, d):
    var = f"{name}:{BASE},{CL},{RT}" + ("," + keystr(d) if d else "")
    return subprocess.Popen([sys.executable, "fullnet_swing.py", A.run, "--from", "76.1", "--to", "84.0", "--quiet", "--var", var],
                            stdout=open(os.path.join("logs_s34", f"opt_{A.tag}_{name}.log"), "w"), stderr=subprocess.STDOUT,
                            env=dict(env, FULLNET_DUMP=f"dumps/opt_{A.tag}"))
import csv
_X = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig4-91.csv"), encoding="utf-8")))
_k = [k for k in _X[0] if k not in ("t_sim_s", "source")][0]
XT = np.array([float(r["t_sim_s"]) for r in _X if r[_k]]); XV = np.array([float(r[_k]) for r in _X if r[_k]])
def cross(t, f, x):                                              # as topo_rank.py
    j = np.flatnonzero((f < x) & (t > 79.0)); return float(t[j[0]]) if len(j) else np.nan
def metrics(name):
    f_ = f"dumps/opt_{A.tag}_{name}.npz"
    if not os.path.exists(f_): return None
    d = np.load(f_); t = d["t"]
    cat, mad = d["mod_CAT"], d["mod_MAD"]; m = (t > 79.5) & (t < 81.6)
    rms = float(np.sqrt(np.mean([(np.interp(x, t, cat) - v) ** 2 for x, v in REP.items()])))
    f495, f49, f48 = (cross(t, d["mod_fIb"], x) for x in (49.5, 49.0, 48.0))
    w = (t >= 79.0) & (t <= 81.4); ex = float(np.sqrt(np.mean((d["mod_tieAC"][w] - np.interp(t[w], XT, XV)) ** 2)))
    J = (max(0, 420 - mad[m].min()) / 20 + rms / 50 + sum(abs(a - b) / s for a, b, s in ((f495, 80.24, .2), (f49, 80.62, .2), (f48, 82.04, .3))
         if not np.isnan(a)) + 3 * sum(np.isnan(a) for a in (f495, f49, f48)) + ex / 1500)
    w2 = (t >= 81.5) & (t <= 83.5)                               # S34 sec 154: post-81 overshoot (MAD max), logged for the overshoot work
    if os.environ.get("OPT_OBJ") == "joint": J += max(0.0, float(mad[w2].max()) - 460.0) / 20.0
    w3 = (t >= 81.5) & (t <= 83.0); wanm = float(np.mean(d["mod_WAN"][w3]))   # S34 sec 166: inverse calibration, report plateau ~458 kV (WAN ~ Carmona)
    if os.environ.get("OPT_OBJ") == "inv": J += abs(wanm - 458.0) / 10.0 + max(0.0, float(mad[w2].max()) - 470.0) / 20.0   # S34 sec 156 (owner): dip and overshoot together; report Carmona 456-461 kV
    if os.environ.get("OPT_OBJ") == "osc":                       # S36 sec 22 (owner): the r 79-82 swings; Carmona area (SE) vs [FR] Fig 3-7b
        import carmona_ref as _C; _t, _v = _C.fig37b(); _k = np.isfinite(_v); w4 = (t >= 79.5) & (t <= 82.0)
        J += float(np.sqrt(np.mean((d["mod_SE"][w4] - np.interp(t[w4], _t[_k], _v[_k])) ** 2))) / 5.0
    return dict(J=J, mad=float(mad[m].min()), cat=rms, f495=f495, f49=f49, f48=f48, ex=ex, post=float(mad[w2].max()), wan=wanm)
def batch(cands):
    res = {}; q = list(cands.items()); live = []
    while q or live:
        while q and len(live) < A.par: n, d = q.pop(0); live.append((n, d, launch(n, d)))
        time.sleep(5)
        for it in [x for x in live if x[2].poll() is not None]:
            live.remove(it); r = metrics(it[0]); res[it[0]] = (it[1], r)
            with open(LOG, "a") as fh:
                fh.write(f"{it[0]:8s} {keystr(it[1]) or 'base':55s} " + (f"J {r['J']:6.2f} MAD {r['mad']:5.1f} CATrms {r['cat']:5.1f} "
                         f"f {r['f495']:6.2f} {r['f49']:6.2f} {r['f48']:6.2f} ex {r['ex']:5.0f} post {r['post']:5.1f} wan {r['wan']:5.1f}" if r else "FAILED") + "\n")
    return res
open(LOG, "a").write(f"# dip_opt {A.tag} on {A.run} {time.ctime()}\n")
c1 = {"R0": {}}; i = 0
for k, lv in LEV.items():
    for v in lv: i += 1; c1[f"S{i}"] = {k: v}
R1 = batch(c1); J0 = R1["R0"][1]["J"] if R1.get("R0", (0, None))[1] else 99
good = {}                                                        # lever -> best level that beat the base
for n, (d, r) in R1.items():
    if r and d and r["J"] < J0:
        (k, v), = d.items()
        if k not in good or r["J"] < good[k][1]: good[k] = (v, r["J"])
open(LOG, "a").write(f"# stage 1 done; base J {J0:.2f}; improving levers: { {k: v for k, (v, _) in good.items()} }\n")
rng = random.Random(1); c2 = {}
for j in range(A.n2):
    ks = rng.sample(sorted(good), min(len(good), rng.randint(2, 5))) if good else []
    d = {}
    for k in ks:
        v = good[k][0]; lv = sorted(set(LEV[k] + [v]))
        d[k] = rng.choice(lv) if rng.random() < 0.3 else v
    if d and keystr(dict(sorted(d.items()))) not in {keystr(dict(sorted(x.items()))) for x in c2.values()}: c2[f"M{j}"] = d   # no duplicates
R2 = batch(c2)
allr = sorted([(r["J"], n, d, r) for n, (d, r) in {**R1, **R2}.items() if r], key=lambda x: x[0])
with open(LOG, "a") as fh:
    fh.write("# TOP\n")
    for J, n, d, r in allr[:12]:
        fh.write(f"{n:6s} J {J:5.2f} MAD {r['mad']:5.1f} CATrms {r['cat']:5.1f} f49 {r['f49']:6.2f} ex {r['ex']:5.0f}  {keystr(d) or 'base'}\n")
print(open(LOG).read().split("# TOP\n")[-1])
