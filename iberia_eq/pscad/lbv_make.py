r"""Load bus voltages of a run for pv_law_*.py: 3-phase rms-equivalent kV, 40 ms mean, 20 ms grid r 55.2-87.9 (RUNLOG sec 209, claude-paper).
usage: lbv_make.py <out.npz> <weights json> <G record> <C record>"""
import sys, json, numpy as np; from legacy_out import load; from concurrent.futures import ProcessPoolExecutor
B = list(json.load(open(sys.argv[2]))); g = np.arange(55.2, 87.9, .02)
def one(d):
    t, c = load(d, "v2"); t = np.asarray(t); o = {}
    for b in B: y = np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float)[:len(t)]**2 for i in (1, 2, 3))); s = np.r_[0, np.cumsum(y)]; o[b] = (s[2 + 38:] - s[:-40])/40
    return t[20:20 + len(o[B[0]])] - 12, o
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as e: (t1, a), (t2, b) = e.map(one, sys.argv[3:5])
    m = t1 < t2[0]; T = np.r_[t1[m], t2]; np.savez(sys.argv[1], g=g, **{k: np.interp(g, T, np.r_[a[k][m], b[k]]) for k in B}); print("ok", T[0], T[-1])
