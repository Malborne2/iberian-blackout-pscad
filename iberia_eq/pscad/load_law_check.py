"""Load actually drawn at each bus of a PSCAD record (Kirchhoff on recorded phasors, units and plants) against the load law of swing_free.py.
usage: load_law_check.py <run> [r0 r1]    prints per bus: V, P and Q at r0 and r1, and P / Q at r1 by the law from r0"""
import sys, math, numpy as np
import swing_free as sf
run = sys.argv[1]; ra, rb_ = (float(x) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (76.3, 78.4)
def loads(D):
    base = list(D["net"].bus.name) + ["CEW", "CEE"]; ix = {b: i for i, b in enumerate(base)}; n = len(base); Y, _ = sf.ybus(D, {}, base); U, R = D["U"], D["R"]
    V = np.zeros(n, complex); known = [i for i, b in enumerate(base) if b in D["V0"]]; unk = [i for i in range(n) if i not in known]
    for i in known: V[i] = D["V0"][base[i]]
    for i in unk: V[i] = V[ix["FR"]]
    ub = [ix[u["bus"]] for u in U]; S = np.array([(u["P"] + 1j * u["Q"]) * u["Sbase"] / 100 for u in U]); f = lambda Vx: sf.sum_at(ub, np.conj(S / Vx[ub]), n)
    for _ in range(60): V[unk] = np.linalg.solve(Y[np.ix_(unk, unk)], (f(V) - Y[:, known] @ V[known])[unk])
    q = [ix[x["bus"]] for x in R]; Ir = sf.sum_at(q, np.conj(np.array([(x["p"] + 1j * x["q"]) * x["Sbase"] / 100 for x in R]) / V[q]), n)
    return base, V, V * np.conj(f(V) + Ir - Y @ V), {b: sum((x["p"] + 1j * x["q"]) * x["Sbase"] for x in R if x["bus"] == b) for b in base}
Da, Db = sf.prep(run, ra), sf.prep(run, rb_); b, Va, Sa, Ra = loads(Da); _, Vb, Sb, Rb = loads(Db); net = Da["net"]; ql = {}
for _, l in net.load.iterrows():
    if l["name"].startswith("Load "): k = net.bus.name[l.bus]; ql[k] = ql.get(k, 0) + l.q_mvar
v0 = {net.bus.name[i]: net.res_bus.vm_pu[i] for i in net.bus.index}; tot = np.zeros(4)
print("bus          V0    V1 |   P0    P1   law |    Q0    Q1   law | Q load of the design | plants Q0 -> Q1")
for i, k in enumerate(b):
    if abs(Sa[i]) < .1 and abs(Sb[i]) < .1: continue
    a, c = abs(Va[i]), abs(Vb[i]); r = c / a; qa = ql.get(k, 0) * (a / v0.get(k, 1)) ** 6; q = qa * r ** 6 + (Sa[i].imag * 100 - qa) * r ** 2; p = Sa[i].real * 100 * r ** .8; m = [p - Sb[i].real * 100, q - Sb[i].imag * 100]; tot += [Sb[i].real * 100 - Sa[i].real * 100, p - Sa[i].real * 100, Sb[i].imag * 100 - Sa[i].imag * 100, q - Sa[i].imag * 100]
    print(f"{k:12s} {a*400:4.0f} {c*400:5.0f} | {Sa[i].real*100:5.0f} {Sb[i].real*100:5.0f} {p:5.0f} | {Sa[i].imag*100:5.0f} {Sb[i].imag*100:5.0f} {q:5.0f} | {ql.get(k,0):5.0f} | {Ra[k].imag:5.0f} {Rb[k].imag:5.0f}")
print("change P record, law; Q record, law:", tot.round())
