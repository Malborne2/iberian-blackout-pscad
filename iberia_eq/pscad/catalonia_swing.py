r"""Driven swing simulation of the Catalan units only (S31 sec 115): does Catalonia stay in step with Iberia during the first
Iberia - CE slip, and which modelled term decides it? Seconds per variant, no PSCAD run.

usage: python iberia_eq\pscad\catalonia_swing.py <run> --work <build folder> --ref <c1 run> [--from 80.05] [--to 80.6]
              [--var "name:key=val,.." ...]
  keys: catfr / ccs / aracs / csval / arac / nfr / cew (line X scale, as slip_centre_op.py), h (H scale of G2 / G3 / E3-CAT),
        e (EMF magnitude scale of G2 / G3 / E3-CAT at the start: excitation),
        pm (mechanical power scale), qcat (extra capacitive Mvar at CAT), lock (1: E3-CAT replayed, only G2 / G3 swing)
Model: slip_centre_op.state() at every recorded sample (1 ms): every source except G2, G3 and E3-CAT (their EMFs from the
recorded P / Q and bus phasors, CE as built), the RES current injections and the loads replayed from the PSCAD record; loads at
CAT / CAT-S follow the model voltage of the previous step (PSCAD load law). G2 / G3 / E3-CAT: classical machines, EMF magnitude
fixed at the start value behind xd'' (on the unit's 'term' bus, the unit transformer in Ybus), swing equation
dw/dt = (Pm - Pe) / 2H (H 5.25, pu on Sbase), Pm = the recorded TMECH x speed (governor action replayed), d(delta)/dt =
2 pi 50 (w - 1) in the PMU 50 Hz frame.
Validation (base case, no --var): speed of G2 / G3 and CAT / CAT-S V against the PSCAD record over the window.
In step criterion: f(G2) - f(MAD bus) at the end, and the G2 EMF angle against MAD.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", required=True); ap.add_argument("--ref", required=True)
ap.add_argument("--from", dest="x0", type=float, default=80.05); ap.add_argument("--to", type=float, default=80.6)
ap.add_argument("--var", nargs="*", default=[]); ap.add_argument("--xd", type=float, default=0.6, help="sec 115: 0.6 matches PSCAD (CAT V, G2 / G3 speed); 0.3 too stiff"); A = ap.parse_args()
sys.argv = [sys.argv[0], A.run, "--work", A.work, "--ref", A.ref, "--at", str(A.x0), "--xd", str(A.xd)]
import slip_centre_op as S                                      # identifies units, loads the record (prints its checks)
CAT = {"G2 Cat nuclear A term": "G2", "G3 Cat nuclear B term": "G3", "CAT": "E3"}
U = {b: (i, sb) for i, d, p0, sb, b in S.units if b in CAT}
W0 = 2 * np.pi * 50

def sim(var):
    lock = ("CAT",) if var.get("lock") else ()
    swing = [b for b in CAT if b not in lock]
    B = S.build(var); net, BI, Ya0, idx = B[0], B[1], B[2], B[3]
    k0 = int(np.searchsorted(S.r, A.x0)); k1 = int(np.searchsorted(S.r, A.to))
    # start state of the swinging units from the record
    _, _, Ya, _, ice, iib, ires, Vm, src, _, _ = S.state(var, B, k0, skip=())
    E, w, y, H, sb_ = {}, {}, {}, {}, {}
    for b, E_, y_ in src:
        if b in swing:
            i, sb = U[b]; y[b] = y_; E[b] = E_ * var.get("e", 1.0)
            w[b] = S.c[i + ":Wspd"][k0] / W0; H[b] = 5.25 * var.get("h", 1.0); sb_[b] = sb
    vload = {}; out = []
    for kk in range(k0, k1):
        _, _, Ya, _, ice, iib, ires, Vm, _, _, _ = S.state(var, B, kk, skip=swing, vload=vload)
        Yf = Ya.copy(); inj = ice + iib + ires
        for b in swing: Yf[idx(b), idx(b)] += y[b]; inj[idx(b)] += y[b] * E[b]
        V = np.linalg.solve(Yf, inj)
        vload = {"CAT": V[idx("CAT")], "CAT-S": V[idx("CAT-S")]}
        dt = S.r[kk + 1] - S.r[kk]
        for b in swing:
            i, sb = U[b]
            Pe = (E[b] * np.conj(y[b] * (E[b] - V[idx(b)]))).real * S.SB / sb
            Pm = S.ch(i + ":TMECH", kk) * w[b] * var.get("pm", 1.0)
            w[b] += dt * (Pm - Pe) / (2 * H[b]); E[b] *= np.exp(1j * W0 * (w[b] - 1) * dt)
        out.append((S.r[kk], {b: w[b] * 50 for b in swing}, abs(V[idx("CAT")]) * S.VB, abs(V[idx("CAT-S")]) * S.VB,
                    np.degrees(np.angle(E[swing[0]] / V[idx("MAD")]))))
    return out, swing

def rec(b, x):                                                   # recorded speed [Hz] of unit b at r x
    i = U[b][0]; return np.interp(x, S.r, S.c[i + ":Wspd"]) / W0 * 50
def recV(bus, x): q = S.Q[bus]; return np.interp(x, q["t"] - S.A.t0, q["V"])
def fmad(x): q = S.Q["MAD"]; return np.interp(x, q["t"] - S.A.t0, q["f"])

marks = np.round(np.arange(A.x0 + 0.05, A.to + 1e-9, 0.05), 3)
for nm, var in [("base", {})] + [(v.split(":")[0], {kk: float(s) for kk, s in (x.split("=") for x in v.split(":")[1].split(","))}) for v in A.var]:
    out, swing = sim(var); T = np.array([o[0] for o in out])
    print(f"\n{nm}: r | f G2 model/PSCAD | f G3 model/PSCAD | V CAT model/PSCAD | V CAT_S model/PSCAD | G2 EMF angle vs V_MAD | f MAD")
    for x in marks:
        j = min(int(np.searchsorted(T, x)), len(out) - 1); o = out[j]
        g = "  ".join(f"{o[1][b]:5.2f}/{rec(b, x):5.2f}" for b in ("G2 Cat nuclear A term", "G3 Cat nuclear B term") if b in o[1])
        print(f"  {x:6.2f} | {g} | {o[2]:4.0f}/{recV('CAT', x):4.0f} | {o[3]:4.0f}/{recV('CAT_S', x):4.0f} | {o[4]:5.0f} | {fmad(x):5.2f}")
    o = out[-1]; d = o[1]["G2 Cat nuclear A term"] - fmad(o[0])
    print(f"  end r {o[0]:.2f}: f(G2) - f(MAD) {d:+.2f} Hz, G2 angle vs MAD {o[4]:.0f} deg -> {'IN STEP' if abs(d) < 0.5 and abs(o[4]) < 120 else 'SLIPPING'}")
