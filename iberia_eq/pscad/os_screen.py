r"""Post-r 81 overshoot lever screen in the calibrated twin (RUNLOG S34 sec 154, owner: the overshoot after r 81 is the main
problem; screen levers offline before any PSCAD run).

Each lever runs as its own fullnet_swing process (calibrated set-up twin_cfg, incl. dsoshed and fnet), on the best run's record, in parallel.
Scores per variant, and the change against the reference variant (the twin is biased; changes are what carry to PSCAD):
  post   MAD max r 81.5-83.5 [kV]     wpost  WAN max r 81.5-83.5      (report Carmona ~456-461 kV)
  mad    MAD min r 79.5-81.6 (dip)    f495 / f49 / f48 crossings       J as dip_opt / bench_twin
usage: python iberia_eq\pscad\os_screen.py <tag> --lev "name:key=v,key=v" [--lev ...] [--par 12] [--run v38gk3ec]
output: logs_s34/os_<tag>.txt (table), dumps/os_<tag>_<name>.npz
"""
import argparse, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
from twin_cfg import BASE0, CL, RT, ENV
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--lev", action="append", default=[])
ap.add_argument("--par", type=int, default=12); ap.add_argument("--run", default="v38gk3ec"); ap.add_argument("--base-extra", default="")
A = ap.parse_args()
BV = f"{BASE0},{CL},{RT}" + (f",{A.base_extra}" if A.base_extra else "")
V = [("ref", "")] + [tuple(x.split(":", 1)) for x in A.lev]
env = dict(os.environ, **ENV); os.makedirs("dumps", exist_ok=True)
def launch(nm, kv):
    return subprocess.Popen([sys.executable, "fullnet_swing.py", A.run, "--from", "76.1", "--to", "84.0", "--quiet", "--var", f"{A.tag}{nm}:{BV}" + (f",{kv}" if kv else "")],
                            stdout=open(os.path.join("logs_s34", f"os_{A.tag}_{nm}.log"), "w"), stderr=subprocess.STDOUT, env=dict(env, FULLNET_DUMP=f"dumps/os_{A.tag}"))
q = list(V); live = []
while q or live:
    while q and len(live) < A.par: nm, kv = q.pop(0); live.append((nm, launch(nm, kv)))
    time.sleep(5); live = [x for x in live if x[1].poll() is None]
REP = {78.5: 404.8, 79.0: 398.7, 79.5: 385.8, 80.5: 361.7, 81.0: 356.3}; FR = {"f495": 80.24, "f49": 80.62, "f48": 82.04}
def cross(t, f, x): j = np.flatnonzero((f < x) & (t > 79.0)); return float(t[j[0]]) if len(j) else np.nan
def met(nm):
    f_ = f"dumps/os_{A.tag}_{A.tag}{nm}.npz"
    if not os.path.exists(f_): return None
    d = np.load(f_); t = d["t"]; mad, wan, cat = d["mod_MAD"], d["mod_WAN"], d["mod_CAT"]
    w = (t >= 81.5) & (t <= 83.5); m = (t > 79.5) & (t < 81.6)
    f = {k: cross(t, d["mod_fIb"], x) for k, x in (("f495", 49.5), ("f49", 49.0), ("f48", 48.0))}
    rms = float(np.sqrt(np.mean([(np.interp(x, t, cat) - v) ** 2 for x, v in REP.items()])))
    J = max(0, 420 - mad[m].min()) / 20 + rms / 50 + sum(abs(f[k] - FR[k]) / s for k, s in (("f495", .2), ("f49", .2), ("f48", .3)) if not np.isnan(f[k])) + 3 * sum(np.isnan(v) for v in f.values())
    return dict(post=float(mad[w].max()), wpost=float(wan[w].max()), rpost=float(d["rec_MAD"][w].max()), mad=float(mad[m].min()), J=J, **f)
R = {nm: met(nm) for nm, _ in V}; r0 = R["ref"]
lines = [f"# os_screen {A.tag} on {A.run}, base {BV}", f"{'name':10s} {'post':>6s} {'dpost':>6s} {'wpost':>6s} {'dwpost':>6s} {'mad':>6s} {'J':>5s} {'f495':>6s} {'f49':>6s} {'f48':>6s}  keys"]
for nm, kv in V:
    x = R[nm]
    if not x: lines.append(f"{nm:10s} FAILED  {kv}"); continue
    lines.append(f"{nm:10s} {x['post']:6.1f} {x['post'] - r0['post']:+6.1f} {x['wpost']:6.1f} {x['wpost'] - r0['wpost']:+6.1f} {x['mad']:6.1f} {x['J']:5.2f} {x['f495']:6.2f} {x['f49']:6.2f} {x['f48']:6.2f}  {kv}")
lines.append(f"# PSCAD record (rec_MAD) max r 81.5-83.5: {r0['rpost']:.1f} kV")
open(os.path.join("logs_s34", f"os_{A.tag}.txt"), "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
