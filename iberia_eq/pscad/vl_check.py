"""Stage-1 dormancy check for the seven area plants (paper 2026-12-31, "v112 voltage loss") on record v112kgb, before r 76.
PSCAD renumbers RES_Plant(n) per build and the converter-side voltage does not identify its bus well, so every limit is
checked against every plant signal: a signal that holds a limit for its delay is listed, and must be shown not to be that
plant's. usage: python iberia_eq/pscad/vl_check.py <Trel s> [settings json] [record]"""
import sys, os, json, numpy as np
from scipy.signal import lfilter
import v112_run as v
S1 = json.load(open(os.path.join(v.HERE, sys.argv[2] if len(sys.argv) > 2 else "v112_voltloss.json")))["stage1"]
tau = float(sys.argv[1]); REC = sys.argv[3] if len(sys.argv) > 3 else "v112kgb"
t, c = v.load(f"{v.W}/v2_runs/{REC}", "v2"); r = np.asarray(t) - 12; dt = float(np.median(np.diff(r))); al = dt / (tau + dt)
w = (r > r[0] + 1) & (r < 76)
vdf = {k: np.asarray(x, float)[:len(r)] for k, x in c.items() if k.startswith("RES_Plant(") and k.endswith(":VDF")}
vdf = {k: lfilter([al], [1, al - 1], x, zi=[x[0] * (1 - al)])[0] for k, x in vdf.items()}
print(f"record {REC} r {r[0]:.1f}..{r[-1]:.1f}, lag {tau} s, {len(vdf)} plant signals")
for sb, (vt, tt) in S1.items():
    over = []
    for k, y in vdf.items():
        run = best = 0
        for on in (y >= vt)[w]:
            run = run + 1 if on else 0; best = max(best, run)
        if best * dt >= tt: over.append(f"{k} max {y[w].max():.4f} for {best * dt:.1f} s")
    print(f"{sb:>8} Vt1 {vt} Tt1 {tt}: " + ("; ".join(over) if over else "no signal holds it"))
