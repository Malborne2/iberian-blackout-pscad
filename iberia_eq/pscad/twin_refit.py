r"""Refit the swing model (fullnet_swing) to a PSCAD record: twin minus PSCAD, not twin minus report (RUNLOG S36 sec 16).

usage: python iberia_eq\pscad\twin_refit.py <run> <tag> "<base keys>" "name:keys" ["name:keys" ...] [--par 4]
Runs every variant (base keys + its keys) on <run> over r 76.1-83.0 in parallel processes, scores each dump with twin_fid's channels:
  J = mean over MAD / SE / GRA of rms_V / 10 kV + rms_f / 0.1 Hz + rms_tie / 500 MW, over r 76.1-79.5 and r 79.5-83.0 (each window counted)
and prints a table (J, the window rms values, 'valid to r'). Output logs_s36/refit_<tag>.txt; dumps dumps/refit_<tag>_<name>.npz.
env: as bench_twin (twin_cfg.ENV is applied).
"""
import os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
from twin_cfg import ENV, chain_keys
args = [a for a in sys.argv[1:]]; par = 4
if "--par" in args: i = args.index("--par"); par = int(args[i + 1]); del args[i:i + 2]
run, tag, base, vars_ = args[0], args[1], args[2], args[3:]
CK = chain_keys(run); base = ",".join(x for x in (CK, base) if x)   # S36 sec 26: build network keys first; later keys override
print("chain twin keys:", CK or "(none)")
env = dict(os.environ, **ENV); os.makedirs("dumps", exist_ok=True); os.makedirs("logs_s36", exist_ok=True)
def launch(v):
    nm, ks = v.split(":", 1); keys = ",".join(x for x in (base, ks) if x)
    log = open(os.path.join("logs_s36", f"refit_{tag}_{nm}.log"), "w")
    p = subprocess.Popen([sys.executable, "fullnet_swing.py", run, "--from", os.environ.get("REFIT_FROM", "76.1"), "--to", os.environ.get("REFIT_TO", "83.0"), "--quiet", "--var", f"{nm}:{keys}"] + (["--work", os.environ["REFIT_WORK"]] if os.environ.get("REFIT_WORK") else []),
                         env=dict(env, FULLNET_DUMP=f"dumps/refit_{tag}"), stdout=log, stderr=subprocess.STDOUT)
    return nm, keys, p
todo = list(vars_); running = []; done = []
while todo or running:
    while todo and len(running) < par: running.append(launch(todo.pop(0)))
    for r in list(running):
        if r[2].poll() is not None: running.remove(r); done.append(r)
    if running: time.sleep(5)
def score(p):
    d = np.load(p); t = d["t"]; out = {}; J = 0.0; vt = np.inf
    ch = [(b, d["mod_" + b], d["rec_" + b], 10.0) for b in ("MAD", "SE", "GRA")] + [("f", d["mod_fIb"], d["mod_recFIb"], 0.1), ("tie", d["mod_tieAC"], d["mod_recPfr"], 500.0)]
    WIN = tuple(tuple(map(float, w.split("-"))) for w in os.environ.get("FID_WIN", "76.1-79.5,79.5-83.0").split(","))[:2]   # S36 sec 18: env REFIT_FROM / REFIT_TO / REFIT_WORK / FID_WIN (B2 window)
    for w, (a, b) in enumerate(WIN):
        k = (t >= a) & (t <= b); vs = []
        for nm, m, r, s in ch:
            e = np.sqrt(np.mean((m[k] - r[k]) ** 2)); out[f"{nm}{w}"] = e
            if nm in ("MAD", "SE", "GRA"): vs.append(e / s)
            else: J += e / s
        J += np.mean(vs)
    for nm, m, r, s in ch:
        bad = np.abs(m - r) > s; n = max(1, int(round(0.2 / np.median(np.diff(t))))); run_ = np.convolve(bad.astype(float), np.ones(n), "valid") >= n
        j = np.flatnonzero(run_ & (t[:len(run_)] > t[0] + 0.2)); vt = min(vt, t[j[0]] if len(j) else np.inf)
    return J, out, vt
rows = []
for nm, keys, p in done:
    f = f"dumps/refit_{tag}_{nm}.npz"
    if p.returncode or not os.path.exists(f): rows.append((99, nm, keys, None, None)); continue
    J, o, vt = score(f); rows.append((J, nm, keys, o, vt))
rows.sort(key=lambda x: x[0])
L = [f"twin_refit {run} tag {tag}; base: {base}", f"{'name':10s} {'J':>6s} | MAD SE GRA f tie rms r 76.1-79.5 | same r 79.5-83 | valid to r | keys"]
for J, nm, keys, o, vt in rows:
    if o is None: L.append(f"{nm:10s} FAILED (logs_s36/refit_{tag}_{nm}.log)"); continue
    L.append(f"{nm:10s} {J:6.2f} | {o['MAD0']:4.1f} {o['SE0']:4.1f} {o['GRA0']:4.1f} {o['f0']:.3f} {o['tie0']:4.0f} | {o['MAD1']:4.1f} {o['SE1']:4.1f} {o['GRA1']:4.1f} {o['f1']:.3f} {o['tie1']:5.0f} | {vt:5.2f} | {keys[len(base):].lstrip(',') or '(base)'}")
open(os.path.join("logs_s36", f"refit_{tag}.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
