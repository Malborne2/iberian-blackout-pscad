"""Swing after release (r -7 to 0): swing_free.py against the stage A record, and what-if cases (RUNLOG sec 64, agent claude-paper).
usage: settle_test.py <stage A run> <start r> "name:key=val,..." ...   prints the export at FR and the WAN voltage every 0.5 s; time axis t = r + 12"""
import os, sys, numpy as np; from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import swing_free as sf
def one(a):
    run, r0, s = a; n, kv = s.split(":", 1); D = sf.prep(run, r0); v = {"noclock": 1, "es": 1.0}; v.update({k: float(x) for k, x in (z.split("=") for z in kv.split(",") if z)}); q = sf.simulate(D, v, 0.0 if r0 < -2 else r0 + 6); g = np.arange(r0, 0.01 if r0 < -2 else r0 + 6, .5)
    if "o" not in q: return f"{n}: {q}"
    o = q["o"]; w = D["g"]; return f"{n:12s} {q.get('err', '')}\n  t    " + " ".join(f"{x + 12:5.1f}" for x in g) + "\n  rec  " + " ".join(f"{np.interp(x, w, D['pf']):5.0f}" for x in g) + "\n  mod  " + " ".join(f"{np.interp(x, o[:, 0], o[:, 1]):5.0f}" for x in g) + "\n  recV " + " ".join(f"{np.interp(x, w, D['rec']['WAN']):5.0f}" for x in g) + "\n  modV " + " ".join(f"{np.interp(x, o[:, 0], o[:, sf.COL.index('WAN')]):5.0f}" for x in g)
if __name__ == "__main__":
    with ProcessPoolExecutor(min(3, len(sys.argv) - 3)) as ex:
        for l in ex.map(one, [(sys.argv[1], float(sys.argv[2]), s) for s in sys.argv[3:]]): print(l, flush=True)
