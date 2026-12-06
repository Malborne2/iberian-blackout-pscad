r"""Offline bound: how much lower would the 400 kV voltages be if the Iberian units held their terminal voltage (pure AVR)
instead of their Q (post-76 Q-hold loop)? (RUNLOG S32 sec 13, agent claude-mac)

usage: python iberia_eq/pscad/avr_bound.py <run> [--at 77 78 79 79.5 80] [--units G4,G5,G6,G7] [--ref 76.2] [--xd 0.45]
At each recorded state (slip_centre_op --lf2: network, loads, RES and every source EMF from the record), the EMF magnitude of
the chosen units is iterated so that each unit's terminal (its ' term' bus or its zone bus) is back at its voltage at r --ref
(angles, RES currents, loads at the recorded voltage are kept: a static one-step bound, no re-dispatch). Prints the 400 kV
voltages as recorded vs with the AVR-held units, and the extra Q (Mvar) those units would have to absorb.
--units: G1..G8 (P0 660, 1045, 1692, 570, 290, 320, 330, 600), 'emb' (E1-E3), 'all' (every Iberian SyncUnit).
"""
import os, sys, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", type=float, nargs="+", default=[77.0, 78.0, 79.0, 79.5, 80.0])
ap.add_argument("--units", default="G4,G5,G6,G7"); ap.add_argument("--ref", type=float, default=76.2); ap.add_argument("--xd", type=float, default=0.45)
ap.add_argument("--qlim", type=float, default=0.0, help="cap on each held unit's extra Q, pu of its Sbase (0 = none): capability limit")
B_ = ap.parse_args()
sys.argv = [sys.argv[0], B_.run, "--lf2", "--xd", str(B_.xd), "--at", str(B_.ref)]
sys.path.insert(0, HERE); import slip_centre_op as S
GP = {"G1": 660.0, "G2": 1045.0, "G3": 1692.0, "G4": 570.0, "G5": 290.0, "G6": 320.0, "G7": 330.0, "G8": 600.0}
EMBP = (1520.0, 760.0, 1035.0, 621.0, 414.0, 535.0)
S.RESMAP_CALLS = True; S.resmap()
UB = {i: b for i, d, p0, sb, b in S.units}; UP = {i: p0 for i, d, p0, sb, b in S.units}; SBU = {i: sb for i, d, p0, sb, b in S.units}
want = set()
for u in B_.units.split(","):
    if u in GP: want |= {i for i, p in UP.items() if p == GP[u]}
    elif u == "emb": want |= {i for i, p in UP.items() if p in EMBP}
    elif u == "all": want |= {i for i, b in UB.items() if b not in ("CEW", "CEE", "Morocco term") and not str(b).startswith("PS-")}
SEL = ["WAN", "BAD-TS", "SCE", "MAD", "CAT", "N", "VAL"]
var = {"lf2": 1.0, "mz": 1.0}; Bc = S.build(var)
def solve(kk):
    net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, rs = S.state(var, Bc, kk); ids = list(S.state.ids)
    inj = np.zeros(len(Ya), complex)
    for (b, E, y) in src: inj[idx(b)] += y * E
    for (b, I) in rs: inj[idx(b)] += I
    return Ya, idx, src, ids, rs, inj
k_ref = int(np.searchsorted(S.r, B_.ref)); Ya, idx, src, ids, rs, inj = solve(k_ref); V0 = np.linalg.solve(Ya, inj)
vref = {i: abs(V0[idx(b)]) for (b, E, y), i in zip(src, ids) if i in want}
print(f"{B_.run}: units held at their r {B_.ref} terminal voltage: " + ", ".join(f"{S.UB.get(i, UB[i]) if hasattr(S, 'UB') else UB[i]}" for i in vref))
print("   r   |      " + "".join(f"{b:>15s}" for b in SEL) + " | extra Q absorbed by the held units [Mvar]")
for x in B_.at:
    kk = int(np.searchsorted(S.r, x)); Ya, idx, src, ids, rs, inj = solve(kk); Z = np.linalg.inv(Ya)
    V1 = Z @ inj; E = {i: E_ for (b, E_, y), i in zip(src, ids)}; Y = {i: y for (b, E_, y), i in zip(src, ids)}; Bn = {i: b for (b, E_, y), i in zip(src, ids)}
    Eh = dict(E)
    for it in range(60):                                         # fixed-point on the EMF magnitudes of the held units
        injh = inj + sum(Y[i] * (Eh[i] - E[i]) * np.eye(1, len(Ya), idx(Bn[i]))[0] for i in vref)
        V2 = Z @ injh; d = 0.0
        for i in vref:
            vt = abs(V2[idx(Bn[i])]); f = vref[i] / max(vt, 1e-3); En = Eh[i] * f ** 0.7
            if B_.qlim > 0:                                      # capability: |Q(held) - Q(recorded)| <= qlim x Sbase
                qrec = (E[i] * np.conj(Y[i] * (E[i] - V1[idx(Bn[i])]))).imag
                qn = (En * np.conj(Y[i] * (En - V2[idx(Bn[i])]))).imag; lim = B_.qlim * SBU[i] / S.SB
                if abs(qn - qrec) > lim: En = Eh[i]                  # at the limit: keep the EMF (no further move)
            d = max(d, abs(En / Eh[i] - 1)); Eh[i] = En
        if d < 1e-5: break
    q = sum(((Eh[i] * np.conj(Y[i] * (Eh[i] - V2[idx(Bn[i])]))).imag - (E[i] * np.conj(Y[i] * (E[i] - V1[idx(Bn[i])]))).imag) * S.SB for i in vref)
    print(f"  {x:5.2f} | " + "".join(f"{abs(V1[idx(b)]) * S.VB:7.0f}->{abs(V2[idx(b)]) * S.VB:5.0f} " for b in SEL) + f"| {q:+7.0f}")
