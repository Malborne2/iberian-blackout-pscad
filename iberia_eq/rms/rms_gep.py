r"""PSS polarity check (S30 sec 40): GEP(s) = dTe / dVREF per unit, all rotors locked, from the linearised RMS model.

usage: python iberia_eq\rms\rms_gep.py C:\PSCAD_work\v4d [--ce key=value ...] [--set k=v ...] [--f 0.2 1.0] [--tset 12]
For each unit: settle (rms_sim), linearise all states (rms_modes.linearise), remove the rotor angle and speed states
(locked rotors), B = d(dx/dt)/d(VREF_k), C = d(Te_k)/dx with the network solved algebraically; then
GEP_k(jw) = C (jwI - A)^-1 B. A textbook unit (generator, over-excited, strong grid) has GEP(0) > 0 and a phase lag of
0...-90 deg at 0.2-1 Hz: a positive speed-input PSS then adds damping. GEP(0) < 0 or a lag beyond -90 deg at 0.2 Hz
means a positive PSS gain removes damping (sec 39). Prints per unit: P, Q, |Vt|, GEP(0), and |GEP|, phase at each --f.
Written to iberia_eq/rms/rms_gep_<tag>.txt.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim
from rms_modes import linearise

ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--ce", nargs="*"); ap.add_argument("--set", nargs="*", default=[])
ap.add_argument("--f", nargs="+", type=float, default=[0.2, 0.3, 0.4, 0.55, 0.7, 1.0]); ap.add_argument("--tset", type=float, default=12.0); ap.add_argument("--tag", default="v4d"); ap.add_argument("--design", default="v4")
ap.add_argument("--units", nargs="*", help="only these units")
a = ap.parse_args()
C = load_case(a.work)
from design import apply_design_case, apply_design, locked_equilibrium
apply_design_case(C, a.design)
if a.ce is not None:
    from ce_equiv import add_ce
    add_ce(C, **{kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.ce})
for kv in a.set:
    for u in C["units"]:
        if u["kind"] != "ce": u[kv.split("=")[0]] = float(kv.split("=")[1])
sm = Sim(C, 0.001); apply_design(sm, a.design)
x0, V0, t0 = locked_equilibrium(sm, a.tset)                                    # rotors locked, then released state held (sec 44)
A, names, res = linearise(sm, x0, V0, t0)
keys = list(x0.keys()); sizes = [len(x0[k]) for k in keys]
def pack(x): return np.concatenate([x[k] for k in keys])
def unpack(v):
    out, i = {}, 0
    for k, n in zip(keys, sizes): out[k] = v[i:i + n].copy(); i += n
    return out
v0 = pack(x0); h = 1e-5
keep = [i for i, nm in enumerate(names) if not (nm.startswith("d[") or nm.startswith("w["))]
Ar = A[np.ix_(keep, keep)]
def te(v):
    x = unpack(v); V = sm.network(x, t0, V0); It, idd, iq, vd, vq = sm.mcur(x, V[sm.ib])
    return x["Edpp"] * idd + x["Eqpp"] * iq + (sm.Xq2 - sm.Xd2) * idd * iq, V
Te0, V = te(v0)
Cm = np.zeros((sm.nu, len(v0)))
for j in range(len(v0)):
    e = np.zeros(len(v0)); e[j] = h; Cm[:, j] = (te(v0 + e)[0] - te(v0 - e)[0]) / (2 * h)
It = sm.mcur(x0, V[sm.ib])[0]; S = V[sm.ib] * np.conj(It) * sm.S
lines = [f"{C['tag']} {a.tag}: GEP = dTe/dVREF (machine pu), rotors locked; settle residual {res:.1e}",
         "unit                       P [MW]  Q [Mvar]  |Vt|    GEP(0)   " + "   ".join(f"|GEP| / phase at {f:g} Hz" for f in a.f)]
for k, u in enumerate(C["units"]):
    if a.units and u["name"] not in a.units: continue
    vr0 = sm.VREF[k]
    sm.VREF[k] = vr0 + h; fp = pack(sm.deriv(unpack(v0), t0, sm.network(unpack(v0), t0, V0)))
    sm.VREF[k] = vr0 - h; fm = pack(sm.deriv(unpack(v0), t0, sm.network(unpack(v0), t0, V0))); sm.VREF[k] = vr0
    B = ((fp - fm) / (2 * h))[keep]; c = Cm[k, keep]
    g = lambda s_: c @ np.linalg.solve(s_ * np.eye(len(keep)) - Ar, B)
    g0 = g(1e-6).real; gs = [g(2j * np.pi * f) for f in a.f]
    lines.append(f"{u['name'][:24]:24s} {S[k].real:8.0f} {S[k].imag:+8.0f}  {abs(V[sm.ib][k]):.3f}  {g0:+8.3f}   " +
                 "   ".join(f"{abs(x):7.3f} / {np.degrees(np.angle(x)):+7.1f} deg" for x in gs))
txt = "\n".join(lines); print(txt); open(os.path.join(HERE, f"rms_gep_{a.tag}.txt"), "w", encoding="utf-8").write(txt + "\n")
