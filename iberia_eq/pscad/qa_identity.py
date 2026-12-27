r"""S36 sec 145: the patched cold stage must equal the old one up to the switch time: every channel of --run against --ref, sample by sample
(t <= --tmax). Prints the largest differences of bus and plant channels; exit 1 if anything differs.
usage: python iberia_eq\pscad\qa_identity.py --run v78qa --ref v78a [--tmax 12.0]
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--ref", required=True); ap.add_argument("--tmax", type=float, default=12.0); a = ap.parse_args()
(t1, c1), (t2, c2) = load(os.path.join(RUNS, a.run), "v2"), load(os.path.join(RUNS, a.ref), "v2")
n1, n2 = t1 <= a.tmax + 1e-9, t2 <= a.tmax + 1e-9
if not np.array_equal(t1[n1], t2[n2]): sys.exit(f"IDENTITY FAIL: time axes differ ({n1.sum()} / {n2.sum()} samples)")
if set(c1) != set(c2): print("channel sets differ:", sorted(set(c1) ^ set(c2))[:20])
D = {k: float(np.nanmax(np.abs(np.asarray(c1[k])[n1] - np.asarray(c2[k])[n2]))) for k in set(c1) & set(c2)}
bad = sorted((v, k) for k, v in D.items() if v > 0)[::-1]
for v, k in bad[:12]: print(f"  {k}: largest difference {v:.3e}")
print(f"IDENTITY {'PASS' if not bad and set(c1) == set(c2) else 'FAIL'}: {a.run} against {a.ref}, {len(D)} channels, {n1.sum()} samples to t {a.tmax:g} s, {len(bad)} differ")
sys.exit(0 if not bad and set(c1) == set(c2) else 1)
