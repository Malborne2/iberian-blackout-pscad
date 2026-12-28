"""Calibration check of swing_free.py on PSCAD stage-C runs with the trips as recorded (RUNLOG sec 81, agent claude-paper): RMS difference model - PSCAD of the France exchange (r 76.5-81.3) and of the WAN voltage (r 78.5-81.2), and the WAN bias.
usage: sf_calib.py "<run>,<run>.." "name:key=val,.." ..."""
import sys, numpy as np, swing_free as sf, swing_free_pred as p; from concurrent.futures import ProcessPoolExecutor
def tm(run): t, c = p.load(p.os.path.join(p.os.environ["PSCAD_RUNS"], run), "v2"); return t - 12, c
def job(a):
    run, V = a; D = sf.prep(run); R = {b: p.rec(run, b) for b in ("PFR", "WAN")}; o_ = []
    for s in V:
        n, kv = s.split(":", 1); v = {"ff": 0, "nl": 400, "ap": 1.2, "marec": 1}; v.update({k: float(x) for k, x in (q.split("=") for q in kv.split(",") if q)}); o = sf.simulate(D, v, 81.4).get("o")
        d = lambda b, x, y: (lambda g: np.interp(g, o[:, 0], o[:, sf.COL.index(b)]) - np.interp(g, *R[b]))(np.arange(x, y, .01)); f, w = d("PFR", 76.5, 81.3), d("WAN", 78.5, 81.2); o_.append((n, float(np.sqrt(np.mean(f ** 2))), float(np.sqrt(np.mean(w ** 2))), float(w.mean())))
    return run, o_
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        for run, o_ in ex.map(job, [(r, sys.argv[2:]) for r in sys.argv[1].split(",")]): print(run, " | ".join(f"{n}: {a:.0f} MW, {b:.1f} kV (bias {c:+.1f})" for n, a, b, c in o_), flush=True)
