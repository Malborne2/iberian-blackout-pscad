r"""Filter comparison of bench_resplant.py runs (trip at 2.0 s).  usage: python iberia_eq\pscad\bench_filter_read.py <ref tag> <tag> ..."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
R = {}
for tag in sys.argv[1:]:
    t, c = load(rf"C:\PSCAD_work\claude-main\resbench\{tag}\rb.gf81_x86", "rb"); R[tag] = (t, {q.split(':')[-1]: c[q] for q in c})
ref = sys.argv[1]
for tag, (t, c) in R.items():
    print(f"== {tag}")
    a, b, e = (t >= 1.5) & (t < 2.0), (t >= 2.5), (t >= 2.02) & (t < 2.2)
    for k, S in enumerate((3988.89, 646.67, 120.0)):
        V, Q = c[f"VB{k+1}"] * 400, c[f"QM{k+1}"]; t0, c0 = R[ref]; a0 = (t0 >= 1.5) & (t0 < 2.0); V0, Q0 = c0[f"VB{k+1}"] * 400, c0[f"QM{k+1}"]
        print(f"  S {S:7.1f}: before V {V[a].mean():.3f} kV (diff {V[a].mean()-V0[a0].mean():+.3f})  Q {Q[a].mean():+8.1f} Mvar ({100*(Q[a].mean()/Q0[a0].mean()-1):+.2f} %) | after V {V[b].mean():.3f}  Q {Q[b].mean():+7.1f} Mvar = {Q[b].mean()/S:+.4f} pu, Q ripple {np.ptp(Q[b]):.2f}  V ripple {np.ptp(V[b]):.3f} kV (2.02-2.2 s V max {V[e].max():.2f})")
