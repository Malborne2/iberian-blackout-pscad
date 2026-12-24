r"""PSCAD SyncUnit excitation chain, emulated from a record (RUNLOG S34c sec 77, agent claude-main).

Library for fullnet_swing's record-driven excitation model (key exc=1) and a CLI that checks the emulation against a PSCAD
record before it is used.

usage: python iberia_eq\pscad\exc_chain.py <run> [--work <build folder>] [--from 76.0] [--to 84] [--units 660,320,...]
       prints per unit: (1) DVR reconstruction: DVR_rec vs DVRI + VSS + UELS (DVRI integrated from the recorded QERR with the
       unit's KIQS and limits +-0.15, VSS = the PSS chain run on the recorded speed, UELS from QOUT); (2) the AC1C exciter run
       on the recorded reference (VREFO channel = VREF0 + DVR) and terminal signals (VIT) vs the recorded field voltage EFD0ch;
       (3) the d-axis transient EMF E'q from the record (P, Q, V, Xq, X'd) vs the flux equation Td0' dE'q/dt = EFD - IFD driven
       by the recorded EFD0ch.

The chain, as SyncUnit.f (v36g builds), per unit (arguments of CALL SyncUnitDyn in Main.f, SUBROUTINE header names):
  Q-hold:  QERR = QH - QOUT - Kdrp (VIT1 - VH)  (QH / VH sampled at t 11.5 s);  KIQS = Kiq (1 + Krt1 lim01(IRmp (t - Trt)))
           DVRI = integral KIQS QERR, limited +-0.15 (non-windup)
  PSS:     PSU = w - 1; PSY = PSU - lag(PSU, PSSTw); PS2 = (1 + s PSST1)/(1 + s PSST2) (1 + s PSST3)/(1 + s PSST4) PSY;
           VSS = lim(PSSK PS2, +-0.1)
  UEL:     UELS = Kuel lim(Uelq - QOUT, 0, 10)
  DVR0 = DVRI + VSS; DVR = DVR0 + UELS; exciter reference = VREF0 (held at init) + DVR
  Exciter: IEEE 421.5-2016 AC1C (EXCAC1C2_CFG(ExTB, ExTC, KA, ExTA, VAMAX 14.5, VAMIN -14.5, VRMAX 6.03, VRMIN -5.43, VFEMAX 99,
           VEMIN 0, SE1 0.1 @ E1 4.18, SE2 0.03 @ E2 3.14, TE 0.8, KE 1.0, KD 0.38, KC 0.2, KF, TF, RC 0, XC = XCc, TR 0)):
           VC = |VT + j XC IT|; VA = KA/(1 + s TA) (1 + s TC)/(1 + s TB) (VREF - VC - VF) in [VAMIN, VAMAX]; VR = lim(VA, VRMIN,
           VRMAX); TE dVE/dt = VR - VFE, VE >= 0; VFE = VE (KE + SE(VE)) + KD IFD; VF = s KF/(1 + s TF) VFE;
           EFD = VE FEX(KC IFD / VE)
  Machine: SYNCMC3P2 with Td0' 4.3 s, Td0'' 0.032 s (SyncUnit.f CFG), Xd XmD, X'd XmD1, Xq XmQ; d-axis flux (one-axis model):
           Td0' dE'q/dt = EFD - IFD,  IFD (= Xad ifd = Eq) = E'q + (Xd - X'd) Id  (no saturation: the CFG curve is the air-gap line)
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W0 = 2 * np.pi * 50
HDR = ("Sbase, Vbase, VbaseLN, Ibase, H, P0, Q0, V0, Ph0, Vctl, Tstart, Pmec, Kgov, Tgov, GovLim, KA, KF, TF, Ttrip, Ptrip, XCc, Kdrp, "
       "Kiq, XmD, XmD1, XmD2, XmQ, XmQ1, XmQ2, XmP, PSSK, PSSTw, PSST1, PSST2, PSST3, PSST4, ExTA, MTq01, ExTB, ExTC, Krt1, Trt, IRmp, "
       "Uelq, Kuel, Wuf, Tuf").split(", ")
AC1C = dict(VAMAX=14.5, VAMIN=-14.5, VRMAX=6.03, VRMIN=-5.43, VFEMAX=99.0, VEMIN=0.0, SE1=0.1, E1=4.18, SE2=0.03, E2=3.14, TE=0.8,
            KE=1.0, KD=0.38, KC=0.2)
DBG = [float(x) for x in os.environ.get("EXC_DEBUG", "").split(",") if x]
TD0P = 4.3                                                       # SyncUnit.f SYNCMC3P2_CFG: Td0' (all SyncUnits)
NAME = {660.0: "G1", 1045.0: "G2", 1692.0: "G3", 570.0: "G4", 290.0: "G5", 320.0: "G6", 330.0: "G7", 600.0: "G8",
        1520.0: "E1-NW", 760.0: "E1/2", 1035.0: "E2-SCE", 621.0: "E2-BAD", 414.0: "E2-WAN", 535.0: "E3", -795.0: "CEW", 0.0: "CEE",
        4033.4: "MA"}
GROUPS = {"T": (660.0, 570.0, 290.0, 320.0, 330.0, 600.0), "C": (1045.0, 1692.0), "E": (1520.0, 760.0, 1035.0, 621.0, 414.0, 535.0),
          "P": (660.0, 320.0, 330.0, 600.0)}                    # P: units with a PSS or the S34 screen's PSS set (G1, G6-G8)
GROUPS["A"] = GROUPS["T"] + GROUPS["C"] + GROUPS["E"]
GROUPS["M"] = (4033.4,); GROUPS["F"] = (-795.0,)                # S36 sec 27: Moroccan and France / CE-West equivalents
import os as _os
if _os.environ.get("EXC_ALL") == "1": GROUPS["A"] = GROUPS["A"] + GROUPS["M"] + GROUPS["F"]   # S36 sec 27: emulate their AVR / PSS too (ka.M, pssk.M, ka.F ..)


def unit_params(work):
    """{SyncUnit(n): params} for the build in <work> (v2.map instance order = CALL order)."""
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
    out = {}
    for u, v in zip(order, cl):
        d = {k: float(x) for k, x in zip(HDR, v)}; out[u] = d
    return out


def se(ve):                                                      # exciter saturation SE(VE) VE = B (VE - A)^2 through (E1, SE1), (E2, SE2)
    x1, x2 = np.sqrt(AC1C["SE1"] * AC1C["E1"]), np.sqrt(AC1C["SE2"] * AC1C["E2"])
    a = (AC1C["E1"] - AC1C["E2"] * x1 / x2) / (1 - x1 / x2); b = (x1 / (AC1C["E1"] - a)) ** 2
    return b * (ve - a) ** 2 / ve if ve > a else 0.0


def fex(i_n):
    if i_n <= 0: return 1.0
    if i_n <= 0.433: return 1 - 0.577 * i_n
    if i_n <= 0.75: return np.sqrt(0.75 - i_n ** 2)
    if i_n <= 1.0: return 1.732 * (1 - i_n)
    return 0.0


class Exciter:
    """AC1C, explicit steps (dt 1 ms << TA 0.02). init(vref, vc, ifd, efd) sets the steady state at efd (the reference offset
    that the state implies is kept in self.voff, so the record emulation starts flat)."""
    def __init__(s, P, ka=None, vrmax=None):
        s.KA = P["KA"] if ka is None else ka; s.TA = max(P["ExTA"], 1e-4); s.TB = P["ExTB"]; s.TC = P["ExTC"]
        s.KF = P["KF"]; s.TF = P["TF"]; s.VRMAX = AC1C["VRMAX"] if vrmax is None else vrmax
    def init(s, vref, vc, ifd, efd):
        ve = max(efd, 1e-3)
        for _ in range(50): ve = efd / max(fex(AC1C["KC"] * ifd / ve), 1e-3)
        s.ve = ve; vfe = ve * (AC1C["KE"] + se(ve)) + AC1C["KD"] * ifd
        s.va = vfe; s.xf = vfe                                   # rate feedback state (lag of VFE): VF = KF / TF (VFE - xf)
        s.ll = vfe / s.KA                                        # lead-lag state: input = output = VA / KA in steady state
        s.voff = vfe / s.KA - (vref - vc)                        # steady-state error the AVR needs (KA finite)
        s.efd = efd
    def step(s, vref, vc, ifd, dt):
        vfe = s.ve * (AC1C["KE"] + se(s.ve)) + AC1C["KD"] * ifd
        vf = s.KF / s.TF * (vfe - s.xf); s.xf += dt * (vfe - s.xf) / s.TF
        u = vref - vc + s.voff - vf
        if s.TB > 0: y = s.ll + s.TC / s.TB * (u - s.ll); s.ll += dt * (u - s.ll) / s.TB   # (1 + s TC)/(1 + s TB)
        else: y = u
        s.va += dt * (s.KA * y - s.va) / s.TA; s.va = min(AC1C["VAMAX"], max(AC1C["VAMIN"], s.va))
        vr = min(s.VRMAX, max(AC1C["VRMIN"], s.va))
        s.ve = max(AC1C["VEMIN"], s.ve + dt * (vr - min(vfe, AC1C["VFEMAX"])) / AC1C["TE"])
        s.efd = s.ve * fex(AC1C["KC"] * ifd / max(s.ve, 1e-6)); return s.efd


class PSS:
    def __init__(s, P, k=None, lim=0.1, tw=None, tw2=None):
        s.K = P["PSSK"] if k is None else k; s.Tw = P["PSSTw"] if tw is None else tw; s.T = (P["PSST1"], P["PSST2"], P["PSST3"], P["PSST4"]); s.lim = lim
        s.Tw2 = tw2                                              # S34c sec 87: optional second washout (PSS2B-style: a frequency ramp gives 0)
    def init(s, w):
        s.l = w - 1.0; s.x1 = 0.0; s.x2 = 0.0; s.l2 = 0.0
    def step(s, w, dt):
        psu = w - 1.0; s.l += dt * (psu - s.l) / s.Tw; y = psu - s.l
        if s.Tw2: s.l2 += dt * (y - s.l2) / s.Tw2; y = y - s.l2
        T1, T2, T3, T4 = s.T
        p1 = s.x1 + T1 / T2 * (y - s.x1); s.x1 += dt * (y - s.x1) / T2
        p2 = s.x2 + T3 / T4 * (p1 - s.x2); s.x2 += dt * (p1 - s.x2) / T4
        s.raw = s.K * p2; return min(s.lim, max(-s.lim, s.raw))


def kiqs(P, t, kiq=None):                                        # t = PSCAD time [s]
    k = P["Kiq"] if kiq is None else kiq
    return k * (1 + P["Krt1"] * min(1.0, max(0.0, P["IRmp"] * (t - P["Trt"]))))


def uels(P, q, kuel=None, uelq=None): return (P["Kuel"] if kuel is None else kuel) * min(10.0, max(0.0, (P["Uelq"] if uelq is None else uelq) - q))   # S34 sec 154: uelq lever (UEL Q floor, pu)


def vc_of(P, v, p, q):                                           # AC1C load compensation, RC 0: |V + j XC I|, I = (P - jQ) / V
    i = (p - 1j * q) / v; return abs(v + 1j * P["XCc"] * i)


def eq_ifd(P, vt, i):
    """From a terminal phasor vt and current i (own base): (E'q, IFD = Eq, Id). Two-axis steady relations (Xq for the rotor axis)."""
    eQ = vt + 1j * P["XmQ"] * i; d = np.angle(eQ); idd = (i * 1j * np.exp(-1j * d)).real
    return abs(eQ) - (P["XmQ"] - P["XmD1"]) * idd, abs(eQ) + (P["XmD"] - P["XmQ"]) * idd, idd


def record_signals(c, u, P, t):
    """Recorded / reconstructed chain signals of unit u: dict of arrays (t = PSCAD time)."""
    g = lambda q: np.asarray(c[f"{u}:{q}"], float)[:len(t)]
    v, pv, mqv = g("VIT[1]"), g("VIT[2]"), g("VIT[3]"); p, q = pv * v, -mqv * v
    w = g("Wspd") / W0; dt = np.diff(t, prepend=t[0]); n = len(t)
    pss = PSS(P); pss.init(w[0]); vss = np.zeros(n)
    for k in range(n): vss[k] = pss.step(w[k], dt[k])
    qout = g("QOUT"); ue = np.array([uels(P, x) for x in qout])
    dvr = g("DVR"); qerr = g("QERR"); dvri = np.zeros(n); x = dvr[0] - vss[0] - ue[0]
    for k in range(n):
        x = min(0.15, max(-0.15, x + dt[k] * kiqs(P, t[k]) * qerr[k])); dvri[k] = x
    vt = v.astype(complex); i = (p - 1j * q) / v
    ep, ifd, idd = np.array([eq_ifd(P, a, b) for a, b in zip(vt, i)]).T
    return dict(v=v, p=p, q=q, qout=qout, w=w, vss=vss, uels=ue, dvri=dvri, dvr=dvr, qerr=qerr, vref=g("VREFO"), efd=g("EFD0ch"),
                vc=np.array([vc_of(P, a, b, cc) for a, b, cc in zip(v, p, q)]), ep=ep, ifd=ifd, id=idd)


def ps2_of(P, w):                                                # PSS filter (washout + lead-lags) BEFORE gain / limit; linear in w
    p = PSS(dict(P, PSSK=1.0), lim=1e9); p.init(w[0]); dt = 1e-3
    return np.array([p.step(x, dt) for x in w])


def lever(var, key, p0, dflt=None):
    """Lever value for unit P0: '<key>.<P0>' wins over '<key>.<group>' (groups T, C, E, P, A of GROUPS)."""
    k_ = f"{key}.{p0:g}"
    if k_ in var: return var[k_]
    for g, mem in GROUPS.items():
        if f"{key}.{g}" in var and p0 in mem: return var[f"{key}.{g}"]
    return dflt


class DevUnit:
    """Record-driven excitation DEVIATION of one unit (fullnet_swing key exc=1). The record gives the base trajectory of every
    chain signal (reconstructed as record_signals; exciter VE / VFE / VR inverted from the recorded EFD0ch); the variant adds
    deviations driven by (i) the lever (Kiq / PSS gain / PSS limit / PSS blocking / Q-hold freeze / UEL gain / KA / VRMAX) and
    (ii) the variant's own terminal deviations against its plain replay (dV, dVC, dQ, dw, dId). Linear in the AVR path, with the
    limits applied on the absolute signals (VR ceiling / floor, VE >= 0, PSS limit, DVRI +-0.15, UEL >= 0)."""
    def __init__(s, P, S, t, k0, var, tlev):
        s.P, s.S, s.t, s.k0, s.tlev = P, S, t, k0, tlev; p0 = P["P0"]
        s.kiq = lever(var, "kiq", p0); s.pssk = lever(var, "pssk", p0); s.pssl = lever(var, "pssl", p0, 0.1)
        s.pssb = lever(var, "pssb", p0); s.qfz = lever(var, "qfz", p0); s.kuel = lever(var, "kuel", p0); s.uelq = lever(var, "uelq", p0); s.stx = lever(var, "stx", p0)   # stx: static exciter (S34 sec 157)
        s.kam = lever(var, "ka", p0, 1.0); s.vrmax = lever(var, "vrmax", p0, AC1C["VRMAX"]); s.efdmax = lever(var, "efdmax", p0)
        s.kacold = bool(var.get("kacold", 0))                    # sec 173: KA set before the cold start (v43): the record VR is already the steady state, not scaled by KA
        s.vrclip = bool(var.get("vrclip", 0))                    # sec 173: clip the record VR estimate at the built ceiling before a vrmax lever (its noise above 6.03 gave a spurious field boost)
        s.kfit = lever(var, "kfit", p0, var.get("excka", 1.0))   # S34c sec 92: AVR deviation gain x excka (record fit: KA_eff ~ 0.1 KA); S36 sec 29: kfit.<P0|group> per unit
        s.dvri = S["dvri"][k0 - 1]; s.ps2d = PSS(dict(P, PSSK=1.0), lim=1e9); s.ps2d.init(1.0)
        # S34c sec 87: PSS input-filter levers (rebuild changes): pssw = washout Tw [s] (built 10), pssw2 = second washout [s] (ramp
        # tracking); psslo = lower output limit magnitude (asymmetric: VSS in [-psslo, pssl]). The changed filter runs on the record's
        # speed from the record start (its state at k0 is the rebuilt unit's), then on record speed + the variant's dw.
        s.pssw = lever(var, "pssw", p0); s.pssw2 = lever(var, "pssw2", p0); s.psslo = lever(var, "psslo", p0); s.pf = None
        if s.pssw is not None or s.pssw2 is not None:
            s.pf = PSS(dict(P, PSSK=1.0), lim=1e9, tw=s.pssw, tw2=s.pssw2); s.pf.init(S["w"][0])
            for k_ in range(1, k0): s.pf.step(S["w"][k_], t[k_] - t[k_ - 1])
        s.va = 0.0; s.ll = 0.0; s.dve = 0.0; s.xf = 0.0; s.dep = 0.0; s.dE = 0.0; s.log = {}
    def step(s, k, dt, dv, dvc, dq, dw, did, v_mod):
        P, S = s.P, s.S; on = s.t[k] >= s.tlev; dt = s.t[k] - s.t[k - 1]   # the record's own step (record_signals convention)
        if v_mod is None: v_mod = S["v"][k] + dv                 # thresholds on the record's terminal V + the variant's deviation
        # (1) reference: DVR_var = DVRI_var + VSS_var + UELS_var, against the reconstructed record DVR (its errors cancel)
        qerr = S["qerr"][k] - dq - P["Kdrp"] * dv
        kq = kiqs(P, s.t[k], s.kiq if (on and s.kiq is not None) else None)
        if not (on and s.qfz is not None and v_mod < s.qfz): s.dvri = min(0.15, max(-0.15, s.dvri + dt * kq * qerr))
        ps2 = S["ps2"][k] + s.ps2d.step(1.0 + dw, dt)
        if s.pf is not None:
            ps2f = s.pf.step(S["w"][k] + dw, dt)
            if on: ps2 = ps2f
        K = s.pssk if (on and s.pssk is not None) else P["PSSK"]; L = s.pssl if on else 0.1
        Llo = s.psslo if (on and s.psslo is not None) else L
        vss = 0.0 if (on and s.pssb is not None and v_mod < s.pssb) else min(L, max(-Llo, K * ps2))
        ue = uels(P, S["qout"][k] + dq, (s.kuel * P["Kuel"]) if (on and s.kuel is not None) else None, s.uelq if on else None)
        dref = (s.dvri + vss + ue) - (S["dvri"][k] + S["vss"][k] + S["uels"][k])
        # (2) AC1C deviation: VR = VR_rec (x KA ratio) + KA lag(lead-lag(dref - dVC - dVF)), clipped on the absolute value
        vfe_r, ve_r, ifd_r = S["vfe"][k], S["ve"][k], S["ifd"][k]
        dIFD = s.dep + (P["XmD"] - P["XmD1"]) * did
        ve = max(0.0, ve_r + s.dve)                              # VFE deviation (saturation exact, KD IFD linear); computed - computed so
        dvfe = ve * (AC1C["KE"] + se(ve)) - ve_r * (AC1C["KE"] + se(ve_r)) + AC1C["KD"] * dIFD   # that zero input gives exactly zero
        dvf = P["KF"] / P["TF"] * (dvfe - s.xf); s.xf += dt * (dvfe - s.xf) / P["TF"]
        u = dref - dvc - dvf
        if P["ExTB"] > 0: y = s.ll + P["ExTC"] / P["ExTB"] * (u - s.ll); s.ll += dt * (u - s.ll) / P["ExTB"]
        else: y = u
        ka = P["KA"] * (s.kam if on else 1.0); s.va += dt * (ka * s.kfit * y - s.va) / max(P["ExTA"], 1e-4)   # kfit: sec 92
        vr0 = (min(AC1C["VRMAX"], max(AC1C["VRMIN"], S["vr"][k])) if s.vrclip else S["vr"][k]) * (1.0 if s.kacold else ka / P["KA"])
        vr = min(s.vrmax if on else AC1C["VRMAX"], max(AC1C["VRMIN"], vr0 + s.va))
        vrb = min(AC1C["VRMAX"], max(AC1C["VRMIN"], S["vr"][k]))   # the record's VR estimate, clipped the same way (its noisy
        s.dve = max(-ve_r, s.dve + dt * (vr - vrb - dvfe) / AC1C["TE"])   # derivative can exceed the ceiling: no spurious dVR)
        # EFD = VE FEX(IN): linearised at the record's FEX (= EFD0ch / VE_rec); the KC IFD / VE regulation is not perturbed (its
        # IN ~ 1 corner made dEFD jump on the deep-sag embedded units, where the record's IFD estimate is noisy)
        defd = s.dve * S["fx"][k]
        if on and s.stx: defd = max(vr - vrb, AC1C["VRMIN"] - S["efd"][k])   # S34 sec 157 [hyp]: static exciter: EFD follows VR (no TE, no VE >= 0 floor)
        if on and s.efdmax is not None: defd = min(defd, max(0.0, s.efdmax - S["efd"][k]))
        # (3) d-axis flux: Td0' d(dE'q)/dt = dEFD - dIFD
        s.dep += dt * (defd - dIFD) / TD0P; s.dE = s.dep
        s.log = dict(dref=dref, vss=vss, dvri=s.dvri, ue=ue, defd=defd, vr=vr)
        if DBG and P["P0"] in DBG and k % 50 == 0:
            print(f"  exc dbg r {s.t[k] - 12:.3f} P0 {P['P0']:g}: dref {dref:+.5f} dv {dv:+.4f} dvc {dvc:+.4f} dq {dq:+.4f} did {did:+.4f} "
                  f"dVFE {dvfe:+.4f} dVF {dvf:+.4f} va {s.va:+.3f} vr {vr:.2f} (rec {S['vr'][k]:.2f}) dVE {s.dve:+.4f} dEFD {defd:+.4f} dE' {s.dep:+.4f}")
        return s.dE


def prepare(c, u, P, t):
    """record_signals + the exciter's base states. S34c sec 92 (claude-main): EFD0ch is the FIELD CURRENT in Efd units
    (Ifd = Xad ifd, the 'EF0' the machine hands the exciter for its initialisation), not the exciter output: from 15 start times
    on v36gu10c a 0.4 s open-loop AC1C run (KA 80) through the d-axis flux reproduces EFD0ch 2-6x better than AC1C output = EFD0ch,
    and KA 80 fits best (exc_efd_test.py). Before (sec 85-91) EFD0ch was taken as Efd: the exciter's base VR came from the
    derivative of a smooth field current, so the regulator never saturated, and every reference change went through the full
    KA 80 (effective gain ~8x too high: G8 dE' +0.050 vs PSCAD +0.013 at r 77 on the PSS-off pair).
    Now: IFD = EFD0ch exactly; VE ~ EFD0ch (its slow level, for FEX / saturation); the regulator VA = KA lag(VREF - VC - VF)
    is emulated on the recorded inputs (VF from VFE; VAMAX / VAMIN windup limits), its start offset set so VA = VFE at the record
    start; S["vr"] = that unclipped VA (DevUnit clips base and variant the same way: VRMAX / VRMIN). The PSS swings drive this VA
    into its limits (G6 / G7 / G1 19-38 % of the time), so a removed PSS swing changes VR much less than KA x its size."""
    S = record_signals(c, u, P, t)
    sm = lambda x, n=20: np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
    ifd = np.asarray(S["efd"], float); ve = np.maximum(ifd, 1e-3).copy()
    for _ in range(30): ve = np.maximum(ifd, 1e-3) / np.maximum([fex(AC1C["KC"] * a_ / max(b_, 1e-3)) for a_, b_ in zip(ifd, ve)], 1e-3)
    vfe = ve * (AC1C["KE"] + np.array([se(x) for x in ve])) + AC1C["KD"] * ifd
    xf = vfe[0]; va = np.empty(len(t)); ll = None; off = None; a_ = vfe[0]
    for k in range(len(t)):
        dt = t[k] - t[k - 1] if k else 0.0
        vf = P["KF"] / P["TF"] * (vfe[k] - xf); xf += dt * (vfe[k] - xf) / P["TF"]
        if off is None: off = vfe[0] / P["KA"] - (S["vref"][0] - S["vc"][0])
        u_ = S["vref"][k] - S["vc"][k] + off - vf
        if P["ExTB"] > 0:
            ll = u_ if ll is None else ll; y = ll + P["ExTC"] / P["ExTB"] * (u_ - ll); ll += dt * (u_ - ll) / P["ExTB"]
        else: y = u_
        a_ = min(AC1C["VAMAX"], max(AC1C["VAMIN"], a_ + dt * (P["KA"] * y - a_) / max(P["ExTA"], 1e-4))); va[k] = a_
    S.update(ifd=ifd, ve=ve, vfe=vfe, vr=va, ps2=ps2_of(P, S["w"]), fx=np.clip(fex_arr(ifd, ve), 0.0, 1.0),
             sat=np.mean((va > AC1C["VRMAX"]) | (va < AC1C["VRMIN"])))
    return S


def fex_arr(ifd, ve): return np.array([fex(AC1C["KC"] * a_ / max(b_, 1e-3)) for a_, b_ in zip(ifd, ve)])


if __name__ == "__main__":
    from legacy_out import load, WORK
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work"); ap.add_argument("--from", dest="x0", type=float, default=76.0)
    ap.add_argument("--to", type=float, default=84.0); ap.add_argument("--units", default="660,570,290,320,330,600,1045,1692,535")
    ap.add_argument("--t0", type=float, default=12.0); A = ap.parse_args()
    work = A.work or os.path.join(WORK, re.sub(r"(c|c1|c2)$", "", A.run))
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2"); r = t - A.t0
    UP = unit_params(work); sel = [float(x) for x in A.units.split(",")]
    m = (r >= A.x0) & (r <= A.to); t, r = t[m], r[m]; c = {k: np.asarray(v)[:len(m)][m] for k, v in c.items() if k.startswith("SyncUnit")}
    print(f"{A.run} ({work}), r {r[0]:.2f}-{r[-1]:.2f}")
    print("unit   P0  | DVR rec - (DVRI+VSS+UELS) rms / max | VREFO - DVR (VREF0) span | VSS min / max  DVRI span  UELS max | "
          "EFD emu - rec rms / max (r 79-82) | E'q flux - rec rms / max (r 79-82)")
    for u, P in UP.items():
        if P["P0"] not in sel: continue
        S = record_signals(c, u, P, t); dt = np.diff(t, prepend=t[0])
        res = S["dvr"] - (S["dvri"] + S["vss"] + S["uels"]); vr0 = S["vref"] - S["dvr"]
        ex = Exciter(P); ex.init(S["vref"][0], S["vc"][0], S["ifd"][0], S["efd"][0]); efd = np.zeros(len(t))
        for k in range(len(t)): efd[k] = ex.step(S["vref"][k], S["vc"][k], S["ifd"][k], dt[k])
        ep = np.zeros(len(t)); e = S["ep"][0]
        for k in range(len(t)):                                    # Td0' dE'q/dt = EFD - (E'q + (Xd - X'd) Id), recorded EFD and Id
            e += dt[k] * (S["efd"][k] - e - (P["XmD"] - P["XmD1"]) * S["id"][k]) / TD0P; ep[k] = e
        w_ = (r >= 79.0) & (r <= 82.0)
        print(f"{NAME.get(P['P0'], '?'):6s} {P['P0']:5.0f} | {np.sqrt(np.mean(res ** 2)):.4f} / {np.max(np.abs(res)):.4f} | {np.ptp(vr0):.4f} | "
              f"{S['vss'].min():+.3f} / {S['vss'].max():+.3f}  {np.ptp(S['dvri']):.3f}  {S['uels'].max():.3f} | "
              f"{np.sqrt(np.mean((efd - S['efd'])[w_] ** 2)):.3f} / {np.max(np.abs(efd - S['efd'])[w_]):.3f} | "
              f"{np.sqrt(np.mean((ep - S['ep'])[w_] ** 2)):.4f} / {np.max(np.abs(ep - S['ep'])[w_]):.4f}")
        if os.environ.get("EXC_TRACE"):
            for x in np.arange(76.5, min(r[-1], 83.0), 0.25):
                k = int(np.searchsorted(r, x))
                print(f"   r {x:5.2f} V {S['v'][k]:.3f} Q {S['q'][k]:+.3f} DVR {S['dvr'][k]:+.3f} = I {S['dvri'][k]:+.3f} + S {S['vss'][k]:+.3f} + U {S['uels'][k]:.3f}"
                      f" | EFD rec {S['efd'][k]:.2f} emu {efd[k]:.2f} | IFD {S['ifd'][k]:.2f} E'q rec {S['ep'][k]:.3f} flux {ep[k]:.3f}")
