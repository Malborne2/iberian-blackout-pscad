"""Screen changes to the network and plants for the France swing with the twin (France tie free). RUNLOG sec 37.
usage: python iberia_eq/pscad/france_screen.py --run v38|v71 --tag NAME [--set key=val,..] [--drop key,..] --code <iberia_eq/pscad with the twin> --out <dir>
Base variants = france/run_step1.sh (b89a8f20). Prints one line: AC import peak, time, zero crossing, export peak, lowest V in the first slip.
Compare a change with the twin's own base (SAME run), never with a PSCAD record.
"""
import argparse, os, subprocess, sys, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--set", default="")
ap.add_argument("--drop", default=""); ap.add_argument("--code", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--score", action="store_true", help="only score an existing dump"); a = ap.parse_args()
line = [l for l in open(os.path.join(a.code, "france", "run_step1.sh"), encoding="utf-8") if "--var" in l and f"free{a.run}:" in l][0]
var = line.split("--var '")[1].split("'")[0].split(":", 1)[1]; kv = dict(x.split("=", 1) for x in var.split(","))
for k in filter(None, a.drop.split(",")): kv.pop(k, None)
kv.update(x.split("=", 1) for x in a.set.split(",") if x)
rec, work = {"v38": ("v38gk3ec", "v38gk3e"), "v71": ("v71kgCc", "v71kgC")}[a.run]
W = "C:/PSCAD_work/claude-main"; env = dict(os.environ, SCO_P0TOL="0.06", SCO_LF="catsplit_lf_ls25.json", EXC_REF_SET="xew=15", PSCAD_RUNS=W + "/v2_runs",
    PSCAD_WORK=W, FULLNET_DUMP=os.path.join(a.out, a.run), PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
f = os.path.join(a.out, f"{a.run}_{a.tag}.npz")
r = None if a.score else subprocess.run([sys.executable, "-X", "utf8", "-u", "fullnet_swing.py", rec, "--work", f"{W}/{work}", "--from", "76.1", "--to", "82.5", "--quiet", "--var",
    a.tag + ":" + ",".join(f"{k}={v}" for k, v in kv.items())], cwd=a.code, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
if not os.path.exists(f): sys.exit(f"{a.run} {a.tag}: no result\n" + ((r.stdout + r.stderr)[-1200:] if r else ""))
d = np.load(f); t = d["t"]
def marks(p, V):
    w = (t > 78) & (t < 81.9); g, y = t[w], p[w]; i = int(np.argmin(y)); z = np.flatnonzero((y[i:-1] < 0) & (y[i + 1:] >= 0)); zc = g[i + z[0]] if len(z) else np.nan
    s = (t > (zc if zc == zc else 80.3) - .1) & (t < (zc if zc == zc else 80.3) + .9)
    return f"imp {-y[i]:5.0f}@{g[i]:5.2f} zero {zc:5.2f} exp {p[s].max():5.0f}@{t[s][np.argmax(p[s])]:5.2f} minV " + " ".join(f"{b} {V(b)[s].min():3.0f}" for b in B)
B = [b for b in ("WAN", "MAD", "ARA", "N", "CAT", "FR") if "mod_" + b in d.files]
if a.tag == "base": print(f"{a.run} {'RECORD':14s}", marks(d["mod_recPfr"], lambda b: d["rec_" + b]))
print(f"{a.run} {a.tag:14s}", marks(d["mod_tieAC"], lambda b: d["mod_" + b]), flush=True)
