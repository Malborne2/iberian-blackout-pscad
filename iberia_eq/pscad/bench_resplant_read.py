r"""Read bench_resplant.py runs.  usage: python iberia_eq\pscad\bench_resplant_read.py <tag> [<tag> ...]  [--win 2.0,3.0]"""
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
S = (3988.89, 646.67, 120.0); win = (2.0, 3.0); tags = sys.argv[1:]
if "--win" in tags: i = tags.index("--win"); win = tuple(float(v) for v in tags[i + 1].split(",")); tags = tags[:i] + tags[i + 2:]
for tag in tags:
    t, c = load(rf"C:\PSCAD_work\claude-main\resbench\{tag}\rb.gf81_x86", "rb")
    ids = sorted({int(re.search(r"\((\d+)\)", k).group(1)) for k in c if k.endswith(":B_ID")})
    m = (t >= win[0]) & (t <= win[1])
    print(f"== {tag}: mean over {win[0]}-{win[1]} s, {m.sum()} samples ({(t[1] - t[0]) * 1e6:.0f} us)")
    w = (t >= 1.0) & (t < 2.0)
    ids.sort(key=lambda i: -np.std(c[[q for q in c if q.endswith(f"({i}):B_ILA")][0]][w]))   # largest reactor current = largest plant
    for k, i in enumerate(ids):
        g = lambda n: c[[q for q in c if q.endswith(f"({i}):B_{n}")][0]]
        top = lambda n: c[[q for q in c if q.split(':')[-1] == f"{n}{k + 1}"][0]]
        j = np.flatnonzero(m)[::50]                              # every 1 ms
        P, Q, V = top("PM"), top("QM"), top("VB")
        print(f"  S {S[k]:7.1f}: P {P[m].mean():8.1f} MW  Pref {g('Pref')[m].mean():.4f}  P/Pref {P[m].mean() / (g('Pref')[m].mean() * S[k]):.4f}  Q {Q[m].mean():8.1f}  V {V[m].mean():.3f} kV")
        for lab_, idx in (("20 us", np.flatnonzero(m)), ("1 ms ", j)):
            v = {n: g(n)[idx].mean() for n in ("IDREF", "IDREF_L", "IDF", "ID", "IQ", "UD", "UQ", "VD", "VDF", "PMEAS")}
            print(f"     {lab_} IDREF {v['IDREF']:.4f} (lim {v['IDREF_L']:.4f}) IDF {v['IDF']:.4f} ID {v['ID']:.4f}  ID/IDREF {v['ID'] / v['IDREF']:.4f}  IQ {v['IQ']:+.4f}  UD {v['UD']:+.4f} UQ {v['UQ']:+.4f}  VD {v['VD']:.4f} VDF {v['VDF']:.4f}  PMEAS {v['PMEAS']:.4f}")
        print(f"     UD range {g('UD')[m].min():+.3f} .. {g('UD')[m].max():+.3f} (limit +/-1.5)   P ripple {P[m].max() - P[m].min():.1f} MW")
