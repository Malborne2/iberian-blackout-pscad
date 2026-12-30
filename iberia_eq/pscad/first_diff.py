r"""First sample at which two records of the same case differ, per channel, earliest first (RUNLOG sec 210, claude-paper). usage: first_diff.py <record A> <record B> [n]
Unit channels (SyncUnit(n):X) are paired by equal first samples, because the numbers differ between builds."""
import sys, re, numpy as np; from legacy_out import load; from concurrent.futures import ProcessPoolExecutor
def rd(d): t, c = load(d, "v2"); return np.asarray(t), {k: np.asarray(v, float) for k, v in c.items()}
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as e: (t, a), (u, b) = e.map(rd, sys.argv[1:3])
    n = min(len(t), len(u)); R = []; G = {}
    for k in b: G.setdefault(re.sub(r"\(\d+\)", "()", k), []).append(k)
    for k, y in a.items():
        best = None
        for q in G.get(re.sub(r"\(\d+\)", "()", k), []) if "(" in k else ([k] if k in b else []):
            d = np.flatnonzero(y[:n] != b[q][:n]); i = d[0] if len(d) else n
            if best is None or i > best[0]: best = (i, q)
        if best: R.append((best[0], k, best[1]))
    R.sort(); print("channels", len(R), "never different", sum(r[0] == n for r in R), "samples", n)
    for i, k, q in R[:int(sys.argv[3]) if len(sys.argv) > 3 else 25]: print("t %.4f %-28s %-22s %.7g / %.7g" % (t[min(i, n - 1)], k, q, a[k][min(i, n - 1)], b[q][min(i, n - 1)]))
