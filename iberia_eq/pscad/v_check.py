"""Compare SyncUnit VREFO and QOUT of a corrected droop run (live build folder) with a reference record over a window (paper order 2026-12-29)."""
import sys, re, numpy as np
from legacy_out import load
W="C:/PSCAD_work/claude-main"; run, ref, rcase = sys.argv[1:4]; a,b = (float(x) for x in sys.argv[4:6])
t,c = load(f"{W}/{run}/v2.gf81_x86","v2"); tr,cr = load(f"{W}/v2_runs/{ref}","v2"); t,tr = np.asarray(t),np.asarray(tr)
def units(infx, case):
    """(Sbase, P0) -> channel group name; the group numbers differ between builds (as chain_check.read)."""
    m = re.sub(r"&\s*\n\s*&", "", open(f"{W}/{case}/v2.gf81_x86/Main.f", encoding="latin-1").read()); ci = {}
    for q in re.finditer(r'name="[^"]*?(SyncUnit\(\d+\))[^"]*"[^>]*?index="(\d+)"', open(infx, encoding="latin-1").read()): ci[q[1]] = min(int(q[2]), ci.get(q[1], 10**9))
    calls = []
    for x in re.findall(r"CALL SyncUnitDyn\((.*?)\)\s*\n", m, flags=re.S):
        v = [y.strip() for y in x.split(",")]; i = next(k for k, y in enumerate(v) if re.match(r"-?\d+\.\d", y)); calls.append((float(v[i]), float(v[i+5])))
    names = sorted(ci, key=ci.get); assert len(names) == len(calls), (len(names), len(calls))
    o = {}
    for k, n in zip(calls, names): o.setdefault(k, []).append(n)
    return o
U, V = units(f"{W}/{run}/v2.gf81_x86/v2.infx", run), units(f"{W}/v2_runs/{ref}/v2.infx", rcase)
assert {k: len(v) for k, v in U.items()} == {k: len(v) for k, v in V.items()}, "units differ"
import itertools
m=(t>=a)&(t<=b); assert m.any(), "window not simulated yet"
diff = lambda x, y, q: np.asarray(c[f"{x}:{q}"])[m] - np.interp(t[m], tr, cr[f"{y}:{q}"])
pairs = []
for k in U:   # units with the same rating and output: the pairing with the smallest total difference
    best = min(itertools.permutations(V[k]), key=lambda p: sum(np.abs(diff(x, y, q)).max() for x, y in zip(U[k], p) for q in ("QOUT", "VREFO")))
    pairs += [(k, x, y) for x, y in zip(U[k], best)]
for q in ("QOUT","VREFO"):
    D=[(diff(x,y,q),k) for k,x,y in pairs]
    d,k=max(D,key=lambda z:np.abs(z[0]).max()); i=np.abs(d).argmax()
    print(f"{run} vs {ref} t {a}-{b} {q}: largest {d[i]:+.4f} (unit Sbase {k[0]} P0 {k[1]}, t {t[m][i]:.3f}); first sample largest {max(abs(z[0][0]) for z in D):.4f}; {len(pairs)} units")
for k,x,y in pairs:
    d = diff(x, y, "QOUT")
    if np.abs(d).max() > 0.05:
        q = np.asarray(c[f"{x}:QOUT"])[m]; r = np.interp(t[m], tr, cr[f"{y}:QOUT"]); idx = np.searchsorted(t[m], [67.001, 67.02, 67.05, 67.08, 67.11, 67.14, 67.17, 67.2]); idx = np.minimum(idx, len(d) - 1)
        print(f"  Sbase {k[0]} P0 {k[1]}: largest sample-to-sample jump run {np.abs(np.diff(q)).max():.4f} ref {np.abs(np.diff(r)).max():.4f}; run " + " ".join(f"{q[i]:+.2f}" for i in idx) + " | ref " + " ".join(f"{r[i]:+.2f}" for i in idx))
