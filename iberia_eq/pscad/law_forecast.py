r"""Would the six voltage-triggered stage-1 losses act in a run made without them? (RUNLOG sec 253)
Bus voltage V/400 with the relay's 0.15 s lag against Vt1, held for Tt1 (final A delays). First pick-up only: the loss itself is not fed back.
usage: python law_forecast.py <record> [...]     env PSCAD_RUNS"""
import sys, os, warnings, numpy as np
from scipy.signal import lfilter
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", "C:/PSCAD_work/claude-main/v2_runs")
LAW = dict(WAN=(1.0995, .05), CAC=(1.1120, .05), SCE=(1.1275, .40), BAD=(1.1260, .70), GRA=(1.0940, .95), SE=(1.0915, 1.15))
def job(rec):
    t, c = load(f"{RUNS}/{rec}", "v2"); r = np.asarray(t) - 12; L = len(r); dt = float(np.median(np.diff(r))); a = dt / (.15 + dt); o = []
    for b, (vt, tt) in LAW.items():
        v = np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float)[:L] ** 2 for i in (1, 2, 3))) / 400; v = lfilter([a], [1, a - 1], v, zi=[v[0] * (1 - a)])[0]
        m = r > r[0] + 1; on = (v >= vt) & m; e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); hit = [(s, q) for s, q in zip(e[::2], e[1::2]) if (q - s) * dt >= tt]
        o.append(f"{b} {'r %.2f' % (r[hit[0][0]] + tt) if hit else 'no'} ({(v[m].max() - vt) * 400:+.1f} kV)")
    return rec + ": " + "; ".join(o)
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as p:
        for x in p.map(job, sys.argv[1:]): print(x, flush=True)
