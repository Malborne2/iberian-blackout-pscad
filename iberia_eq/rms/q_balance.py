r"""Reactive power balance of a twin replay between two report times (S31 sec 53): loads (exponential, beta), shunts and
line charging (network Y incl. diag shunts, V^2), units, RES, tie. Answers where the reactive surplus of the minute goes.
usage: python iberia_eq\rms\q_balance.py <twin tag> [--r 0 60] [--work C:\PSCAD_work\v6i]"""
import argparse, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--r", type=float, nargs=2, default=[0.0, 60.0]); ap.add_argument("--work", default=r"C:\PSCAD_work\v6i")
a = ap.parse_args(); C = load_case(a.work); SB = 100.0
d = np.load(os.path.join(HERE, "sweep", f"cal_{a.tag}.npz"), allow_pickle=True); t = d["t"]; r = np.where(t < 27.2, (t - 12) * 5, 76 + (t - 27.2))
bl = [str(b) for b in d["buses"]]; cb = list(C["buses"]); nb = len(cb)
def snap(rr):
    k = np.argmin(abs(r - rr)); V = np.array([d["V"][k, bl.index(b)] for b in cb]) / 400.0; A = np.deg2rad(np.array([d["A"][k, bl.index(b)] for b in cb]))
    Vc = V * np.exp(1j * A); Y0 = C["Y"] + np.diag(C["shunt"]); I = Y0 @ Vc; Snet = Vc * np.conj(I) * SB      # injection needed by the network
    ql = sum(e["Q"] * (V[e["bus"]] / C["Vlf"][cb[e["bus"]]]) ** e["be"] for e in C["expl"]) * SB
    qsh = sum((V[i] ** 2) * C["shunt"][i].imag for i in range(nb)) * SB                                       # >0 = capacitive (generates)
    Ych = C["Y"].sum(axis=1).imag; qch = float(sum((V[i] ** 2) * Ych[i] for i in range(nb))) * SB             # line charging (row sums)
    return dict(V=V * 400, loadQ=ql, shuntQgen=qsh, chargingQgen=qch, netQ=float(Snet.imag.sum()), units=-d["Q"][k].sum(), res=d["Qres"][k].sum(), tie=d["Qtie"][k])
s0, s1 = snap(a.r[0]), snap(a.r[1])
print(f"{a.tag}: r {a.r[0]:g} -> {a.r[1]:g} s; mean Spanish 400 kV {s0['V'][:13].mean():.1f} -> {s1['V'][:13].mean():.1f} kV")
for k, lab in (("loadQ", "load Q absorbed (exp, beta)"), ("shuntQgen", "diag shunts Q generated (+ cap / - reactor)"), ("chargingQgen", "line charging (Y row sums) Q generated"),
               ("units", "units Q absorbed"), ("res", "RES Q absorbed"), ("tie", "tie Q (twin convention)"), ("netQ", "network net Q injection")):
    print(f"  {lab:46s} {s0[k]:8.0f} -> {s1[k]:8.0f}  ({s1[k] - s0[k]:+6.0f}) Mvar")
# series reactive losses per branch (from the off-diagonal Y entries), S31 sec 56
def branch_losses(rr):
    k = np.argmin(abs(r - rr)); V = np.array([d["V"][k, bl.index(b)] for b in cb]) / 400.0; A = np.deg2rad(np.array([d["A"][k, bl.index(b)] for b in cb]))
    Vc = V * np.exp(1j * A); out = {}
    for i in range(nb):
        for j in range(i + 1, nb):
            y = -C["Y"][i, j]
            if abs(y) > 1e-9: out[(cb[i], cb[j])] = float(-y.imag * abs(Vc[i] - Vc[j]) ** 2 * SB)
    return out
L0, L1 = branch_losses(a.r[0]), branch_losses(a.r[1])
print(f"  series reactive losses total {sum(L0.values()):8.0f} -> {sum(L1.values()):8.0f}  ({sum(L1.values()) - sum(L0.values()):+6.0f}) Mvar; largest changes:")
for kk in sorted(L0, key=lambda x: L1[x] - L0[x])[:10]: print(f"     {kk[0]:>7s}-{kk[1]:<7s} {L0[kk]:7.0f} -> {L1[kk]:7.0f} ({L1[kk] - L0[kk]:+5.0f})")
