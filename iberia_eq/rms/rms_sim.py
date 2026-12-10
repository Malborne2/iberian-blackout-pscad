r"""RMS (phasor) simulation of a built v2 PSCAD case (S30 sec 31): the cold start-up and settle, as PSCAD runs it.

usage: python iberia_eq\rms\rms_sim.py C:\PSCAD_work\v4b [--tend 20] [--dt 0.001] [--out iberia_eq\rms\out_v4b.npz]
                                       [--set name=value ...]   (overrides on every unit, e.g. Kiq=0)

Transcribed from the case's module definitions (iberia_eq/rms/defn_*.txt, dumped by dump_defn.py):
SyncUnit / PumpUnit
  - 0-2 s: the machine is a source (S2M = 0) holding V0/Ph0 (PSCAD v4b: unit buses at the load flow within 0.2 kV
    at 1.6-1.9 s); here an EMF V0/Ph0 behind 0.001 pu (option --src xd2: behind Xd'' at the load-flow current).
  - 2 s (S2M): machine on, initialised from the source's terminal state at that instant (smooth hand-over; option
    --init lf: from P0, Q0, V0, Ph0 instead); exciter AC1C in equilibrium there; VREF held from then on.
  - 2-5 s: speed locked at 1 pu (Enab L2N = 0), electrical dynamics free.
  - 5 s (L2N): rotor released; PMH = POUT through a 0.1 s lag, held at 5 s; QH = QOUT and VH = |Vt| held at 5 s;
    the outer Q loop DVR = int Kiq*[(QH - Q) - Kdrp*(|Vt| - VH)] (+-0.15, reset before 5 s) is added to VREF.
  - TMECH = PMH + Pmec * ramp(5 -> 7 s) + DPGOV;  DPGOV = realpole(Kgov*(1 - w), Tgov) limited [-0.3, GovLim].
  - machine: 6th-order (Anderson-Fouad), stator transients neglected, no saturation (AGFC linear), Ra 0.002;
    exciter AC1C: TA 0.02 (TC/TB lead-lag on the error, TB 0 = bypass, S31 sec 29), VA +-14.5, VR [-5.43, 6.03], TE 0.8, KE 1, KC 0.2, KD 0.38, SE (4.18, 0.10) (3.14, 0.03),
    rate feedback KF/TF, load compensation VC = |Vt + j XC It|.
RES_Plant (grid-following, Qmode 0): current source. IDREF0 = PSET / 1 (div by ONE) = Pref (pu of S), limited to Imax;
    plus the S22 power-oscillation term still in the module: ID = IDREF_L + 0.4 (PMEAS - PLAG), PLAG = realpole(PMEAS,
    T 0.5 s; YO 0.9 is not used: a realpole starts from its t = 0 input, skill P3), PMEAS = VD ID (VQ ~ 0); IQ = Kpf * ID (IQREF_FF from the same IDREF); Pref = 0.9 * fpr *
    ramp(0.3 -> 1.5 s); PLL, current loops and the 0.32 ms measurement lags ideal. The controlled current is the POI
    current Isrc = ICx - ILx (build_resplant.py), so the Rf-Cf filter is inside the loop and not in the network.
Loads: exponential on the 20 ms filtered |V| (build_v2: G = P0 * VF^(alpha-2) / vlf^alpha, same for Q with beta).
France: ideal 50 Hz source Ef behind ZF (source3 of the case).
Integration: Heun, fixed dt; network solved each stage by fixed-point iteration on an LU factor (refactored at events).
Events (S30 sec 32), "--event t:kind[:arg[:value]]", any number:
  hvdc:off             HVDC load (exp load "HVDC to FR", 1,000 MW at CAT) removed (the defence plan's HVDC block)
  trip:<unit>          unit / pump <unit> disconnected (e.g. trip:M1)
  load:<PT|ES|MA>:<MW> loads of a country scaled down by MW in total, pro rata (LFDD / DSO step: R, L / m)
  resfac:<N|S|O>:<f>   RES driver factor of a group (build_v2 RESGRP: N = CYL, ARA; S = BAD, BAD-TS, WAN, WAN-TS, GRA,
                       CAC, SCE, SE; O = the rest), multiplies Pref
  frbrk:open           France tie breaker opened
  frdang:<deg>         France source angle step
Writes an .npz with t, bus |V| (kV), angles, tie P/Q, unit P/Q/w/Efd/DVR, RES P/Q; prints a settle summary.
"""
import argparse, os, sys, time
import numpy as np
import scipy.linalg as sla
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from case_v2 import load_case, SB, VB

WB = 2 * np.pi * 50
T_S2M, T_L2N, T_EXI = 2.0, 5.0, 2.1


class Sim:
    def __init__(s, C, dt=0.001, over=None, src="stiff"):
        s.C, s.dt = C, dt
        U = C["units"]; s.nu = len(U)
        for k_, v_ in (over or {}).items():
            for u in U: u[k_] = v_
        g = lambda k: np.array([u[k] for u in U], float)
        s.S, s.H, s.P0, s.Q0, s.V0, s.Ph0 = g("S"), g("H"), g("P0") / g("S"), g("Q0") / g("S"), g("V0"), g("Ph0")
        s.Pmec, s.Kgov, s.Tgov, s.GovLim = g("Pmec"), g("Kgov"), g("Tgov"), g("GovLim")
        s.KA, s.KF, s.TF, s.XC, s.Kdrp, s.Kiq = g("KA"), g("KF"), g("TF"), g("XC"), g("Kdrp"), g("Kiq")
        gd = lambda k, d: np.array([u.get(k, d) for u in U], float)
        s.QDB, s.KDB = gd("QDB", 9.0), gd("KDB", 0.0)   # S34b sec 41: Q-hold dead band (pu of S) and extra gain beyond it (off by default)
        s.Xd, s.Xd1, s.Xd2, s.Xq, s.Xq1, s.Xq2, s.Ra = g("Xd"), g("Xd1"), g("Xd2"), g("Xq"), g("Xq1"), g("Xq2"), g("Ra")
        s.Td01, s.Td02, s.Tq01, s.Tq02 = g("Td01"), g("Td02"), g("Tq01"), g("Tq02")
        if C.get("nq1"): s.Xq1 = s.Xq.copy()                                   # S31 sec 19: PSCAD Nqaxw 1 (one q damper) = 5th order
        gd = lambda k, d: np.array([u.get(k, d) for u in U], float)          # PSS (S30 sec 36; Kpss 0 = no PSS, the PSCAD SyncUnit)
        s.TA = gd("TA", 0.02)
        s.TB, s.TC = gd("TB", 0.0), gd("TC", 0.0)                             # S31 sec 29: AC1C TB_1 / TC_1 lead-lag (TGR); TB 0 = bypass
        s.TLP = gd("TLP", 0.0)                                                 # S30 sec 46: PSS output 2-pole low-pass (0 = none)                                                  # S30 sec 45: exciter amplifier time constant (TA_1)
        s.Kpss, s.Tw, s.T1, s.T2, s.T3, s.T4 = gd("Kpss", 0.0), gd("Tw", 10.0), gd("T1", 0.4), gd("T2", 0.05), gd("T3", 0.4), gd("T4", 0.05)
        s.ib = np.array([u["ib"] for u in U]); s.kb = s.S / SB
        n = len(C["buses"]); s.n = n
        Y0 = C["Y"] + np.diag(C["shunt"])
        s.FR = C["ifr"]; yF = 1 / C["ZF"]; Y0[s.FR, s.FR] += yF; s.IF = C["Ef"] * yF; s.yF = yF
        s.E = C["expl"]; s.eb = np.array([e["bus"] for e in s.E]); s.eP = np.array([e["P"] for e in s.E]); s.eQ = np.array([e["Q"] for e in s.E])
        s.eal = np.array([e["al"] for e in s.E]); s.ebe = np.array([e["be"] for e in s.E])
        s.e_vlf = np.array([C["Vlf"][C["buses"][b]] for b in s.eb])
        s.ye0 = (s.eP * s.e_vlf ** (s.eal - 2) - 1j * s.eQ * s.e_vlf ** (s.ebe - 2))          # admittance at VF = vlf in Y
        for b, y in zip(s.eb, s.ye0): Y0[b, b] += y
        s.Y0 = Y0
        R = C["res"]; s.rb = np.array([r["ib"] for r in R]); s.rS = np.array([r["S"] for r in R]) / SB
        s.rf = np.array([0.9 * r["fpr"] for r in R]); s.rK = np.array([r["Kpf"] for r in R]); s.rI = np.array([r["Imax"] for r in R])
        # Norton admittances: source stage (0.001 pu) and machine stage (Xd'')
        s.ymac = s.kb / (s.Ra + 1j * s.Xd2)
        s.ysrc = s.ymac.copy() if src == "xd2" else s.kb / (1j * 0.001)
        s.lu = {}
        for st, ym in (("src", s.ysrc), ("mac", s.ymac)):
            Ys = Y0.copy()
            for b, y in zip(s.ib, ym): Ys[b, b] += y
            s.lu[st] = sla.lu_factor(Ys)
        Vt0 = s.V0 * np.exp(1j * s.Ph0)
        s.Esrc = Vt0 + (s.Ra + 1j * s.Xd2) * np.conj((s.P0 + 1j * s.Q0) / Vt0) if src == "xd2" else Vt0
        s.init_mode = "state"
        # SE(VE) = B (VE - A)^2 / VE through (4.18, 0.10), (3.14, 0.03)
        r_ = np.sqrt(0.10 * 4.18 / (0.03 * 3.14)); s.seA = (4.18 - r_ * 3.14) / (1 - r_); s.seB = 0.10 * 4.18 / (4.18 - s.seA) ** 2
        s.stage = "src"; s.held = False
        s.on = np.ones(s.nu, bool); s.lm = np.ones(len(s.E)); s.rfac = np.ones(len(s.rb)); s.fr_on = True; s.Ef = C["Ef"]
        grp = lambda b: "N" if b in ("CYL", "ARA") else ("S" if b in ("BAD", "BAD-TS", "WAN", "WAN-TS", "GRA", "CAC", "SCE", "SE") or b.startswith(("BAD-TS", "WAN-TS")) else "O")
        s.rgrp = np.array([grp(r["bus"]) for r in R])
        s.ctry = np.array(["PT" if C["buses"][b] in ("PT-N", "PT-S", "PS-PT") else ("MA" if C["buses"][b] in ("MA", "Morocco term") else "ES") for b in s.eb])
        s.events = []; s.Ysh = Y0.copy(); s.Ysh[s.FR, s.FR] -= yF        # network without France, loads at m = 1

    def refactor(s):
        """LU of the machine-stage network for the present breaker / load state (called at events)."""
        Ys = s.Ysh.copy()
        for b, y, m in zip(s.eb, s.ye0, s.lm): Ys[b, b] += (m - 1.0) * y
        if s.fr_on: Ys[s.FR, s.FR] += s.yF
        if getattr(s, "ma_open", False):                                    # S31 sec 83: Morocco tie opened (branch MA-B - MA out)
            B_ = s.C["buses"]; i_, j_ = B_.index("MA-B"), B_.index("MA")
            yt = -s.C["Y"][i_, j_]; Ys[i_, i_] -= yt; Ys[j_, j_] -= yt; Ys[i_, j_] += yt; Ys[j_, i_] += yt   # Morocco runs on as its own island
        for b, y, on in zip(s.ib, s.ymac, s.on):
            if on: Ys[b, b] += y
        s.lu["mac"] = sla.lu_factor(Ys); s.IF = s.Ef * s.yF if s.fr_on else 0.0

    def apply_event(s, kind, arg, val, t):
        U = [u["name"] for u in s.C["units"]]
        if kind == "hvdc":
            for i, e in enumerate(s.E):
                if e["name"].startswith("HVDC"): s.lm[i] = 0.0
        elif kind == "trip":
            s.on[U.index(arg)] = False
        elif kind == "load":
            m = s.ctry == arg; P = (s.eP * s.e_vlf ** s.eal * SB * s.lm)[m]
            s.lm[m] *= 1 - float(val) / P.sum()
        elif kind == "resfac":
            s.rfac[s.rgrp == arg] = float(val)
        elif kind == "matie":
            s.ma_open = True
        elif kind == "frbrk":
            s.fr_on = False
            if "tie" in s.C and not getattr(s, "tie_open", False):            # S31 sec 37: with the CE equivalent the tie is the
                i_, j_, y_ = s.C["tie"]                                        # branch FR -> CE-West (ce_equiv.py); open it
                s.Ysh[i_, i_] -= y_; s.Ysh[j_, j_] -= y_; s.Ysh[i_, j_] += y_; s.Ysh[j_, i_] += y_; s.tie_open = True
        elif kind == "frdang":
            s.Ef = s.Ef * np.exp(1j * np.radians(float(val)))
        else:
            raise ValueError(kind)
        s.refactor(); print(f"event at {t:.3f} s: {kind} {arg or ''} {val or ''}")

    # ---------------- exciter helpers
    def SE(s, VE):
        return np.where(VE > s.seA, s.seB * (VE - s.seA) ** 2 / np.maximum(VE, 1e-6), 0.0)

    @staticmethod
    def FEX(IN):
        return np.where(IN <= 0.433, 1 - 0.577 * IN, np.where(IN <= 0.75, np.sqrt(np.maximum(0.75 - IN ** 2, 0)), np.where(IN <= 1, 1.732 * (1 - IN), 0.0)))

    # ---------------- machine stator: currents (machine pu, network frame) for terminal V and states
    def mcur(s, x, V):
        d = x["d"]; rot = np.exp(-1j * (d - np.pi / 2))
        vdq = V * rot; vd, vq = vdq.real, vdq.imag
        ed, eq = x["Edpp"] - vd, x["Eqpp"] - vq
        det = s.Ra ** 2 + s.Xd2 * s.Xq2
        idd = (s.Ra * ed + s.Xq2 * eq) / det; iq = (-s.Xd2 * ed + s.Ra * eq) / det
        return (idd + 1j * iq) / rot, idd, iq, vd, vq

    def network(s, x, t, V):
        """Solve the network for given states (fixed point on the constant LU factor)."""
        lu = s.lu[s.stage]
        VF = x["VF"]
        if s.LOAD_KPF or s.LOAD_KQF:
            fb = 1.0 + (np.angle(V[s.eb]) - x["THF"]) / s.TFL / WB                  # bus frequency, pu
            ge = (s.eP * VF ** (s.eal - 2) * fb ** s.LOAD_KPF - 1j * s.eQ * VF ** (s.ebe - 2) * fb ** s.LOAD_KQF) * s.lm
        else:
            ge = (s.eP * VF ** (s.eal - 2) - 1j * s.eQ * VF ** (s.ebe - 2)) * s.lm
        idr0 = s.iref(t)
        for it in range(30):
            I = np.zeros(s.n, complex); I[s.FR] += s.IF
            if s.stage == "src":
                np.add.at(I, s.ib, s.ysrc * s.Esrc)
            else:
                Im = s.mcur(x, V[s.ib])[0]
                np.add.at(I, s.ib, np.where(s.on, (Im * s.kb) + s.ymac * V[s.ib], 0.0))
            np.add.at(I, s.eb, -(ge - s.ye0 * s.lm) * V[s.eb])
            Vr = V[s.rb]; u_ = Vr / np.maximum(np.abs(Vr), 1e-6)
            idr = x["IDs"] if s.RES_PL else s.resid(idr0, x["PL"], np.abs(Vr))
            iqr = idr0 if (s.RES_PL and s.RES_QI) else idr                  # sec 41 test: Q current fixed at Kpf * Pref
            np.add.at(I, s.rb, (idr - 1j * s.rK * iqr) * u_ * s.rS)
            Vn = sla.lu_solve(lu, I)
            err = np.max(np.abs(Vn - V)); V = Vn
            if err < 1e-9: break
        return V

    def iref(s, t):
        return np.minimum(s.rf * s.rfac * np.clip((t - 0.3) / 1.2, 0, 1), s.rI)    # Pref ramp 0.3 -> 1.5 s x driver factor, hard limit

    KPOD = 0.4
    RES_CP = False                     # test (S30 sec 40): RES as constant power, ID = Pref / |V| (the PSCAD plant is constant current)
    RES_PL = False                     # S30 sec 41: power loop, IDREF = Pref / VDF (8 ms filtered |V|) + POD, current lag TC (state IDs)
    TVDF, TC = 0.008, 0.02
    RES_QI = False
    LOAD_KPF, LOAD_KQF, TFL = 0.0, 0.0, 0.05   # S30 sec 42: exponential loads x f_bus^kpf (P), ^kqf (Q); f_bus from the 50 ms
                                               # filtered derivative of the bus voltage angle (state THF). Default 0 = old.                     # sec 41 test: with RES_PL, the reactive current stays Kpf * Pref (not Kpf * ID)
    def resid(s, idr0, PL, Vr):
        base = idr0 / Vr if s.RES_CP else idr0
        return (base - s.KPOD * PL) / (1 - s.KPOD * Vr)

    # ---------------- initialise the machine stage at S2M from the load-flow P0, Q0, V0, Ph0 (icTyp 1)
    def init_machines(s, x, V=None):
        if s.init_mode == "lf" or V is None:
            Vt = s.V0 * np.exp(1j * s.Ph0); It = np.conj((s.P0 + 1j * s.Q0) / Vt)
        else:
            Vt = V[s.ib]; It = s.ysrc * (s.Esrc - Vt) / s.kb
        EQ = Vt + (s.Ra + 1j * s.Xq) * It; d = np.angle(EQ)
        rot = np.exp(-1j * (d - np.pi / 2)); vdq = Vt * rot; idq = It * rot
        vd, vq, idd, iq = vdq.real, vdq.imag, idq.real, idq.imag
        Edpp = vd + s.Ra * idd - s.Xq2 * iq; Eqpp = vq + s.Ra * iq + s.Xd2 * idd
        Edp = (s.Xq - s.Xq1) * iq; Eqp = Eqpp + (s.Xd1 - s.Xd2) * idd
        Efd = Eqp + (s.Xd - s.Xd1) * idd; IFD = Efd
        VE = np.maximum(Efd, 0.1)
        for _ in range(50): VE = Efd / s.FEX(0.2 * IFD / VE)
        VFE = VE + s.SE(VE) * VE + 0.38 * IFD
        VC = np.abs(Vt + 1j * s.XC * It)
        x.update(d=d, w=np.ones(s.nu), Edpp=Edpp, Eqpp=Eqpp, Edp=Edp, Eqp=Eqp, VA=VFE.copy(), VE=VE, XF=VFE.copy(), LL=VFE / s.KA)
        s.VREF = VC + VFE / s.KA
        s.Efd0 = Efd
        if getattr(s, "vref_mode", "state") == "lf":          # VREF from the load-flow initial conditions (icTyp 1 EFD0), not the hand-over state
            Vl = s.V0 * np.exp(1j * s.Ph0); Il = np.conj((s.P0 + 1j * s.Q0) / Vl); EQl = Vl + (s.Ra + 1j * s.Xq) * Il; rl = np.exp(-1j * (np.angle(EQl) - np.pi / 2))
            idl = (Il * rl).real; Eqpl = (Vl * rl).imag + s.Ra * (Il * rl).imag + s.Xd2 * idl + (s.Xd1 - s.Xd2) * idl; Efl = Eqpl + (s.Xd - s.Xd1) * idl
            VEl = np.maximum(Efl, 0.1)
            for _ in range(50): VEl = Efl / s.FEX(0.2 * Efl / VEl)
            s.VREF = np.abs(Vl + 1j * s.XC * Il) + (VEl + s.SE(VEl) * VEl + 0.38 * Efl) / s.KA

    def deriv(s, x, t, V):
        dx = {k: np.zeros_like(v) for k, v in x.items()}
        Vm = np.abs(V)
        dx["VF"] = (Vm[s.eb] - x["VF"]) / 0.02
        dx["THF"] = (np.angle(V[s.eb]) - x["THF"]) / s.TFL
        idr0 = s.iref(t); Vr = Vm[s.rb]
        if s.RES_PL:
            dx["VDFr"] = (Vr - x["VDFr"]) / s.TVDF
            pm = Vr * x["IDs"]                                           # PMEAS
            idref = np.minimum(idr0 / np.maximum(x["VDFr"], 0.3), s.rI) + s.KPOD * (pm - x["PL"])
            dx["IDs"] = (idref - x["IDs"]) / s.TC
            dx["PL"] = (pm - x["PL"]) / 0.5
        else:
            dx["PL"] = (Vr * s.resid(idr0, x["PL"], Vr) - x["PL"]) / 0.5
        if s.stage == "src":
            I_ = s.ysrc * (s.Esrc - V[s.ib]) / s.kb                         # source current (machine pu)
            P = (V[s.ib] * np.conj(I_)).real
            dx["PMf"] = (P - x["PMf"]) / 0.1
            return dx
        It, idd, iq, vd, vq = s.mcur(x, V[s.ib]); Vt = V[s.ib]
        s._ifd = x["Eqp"] + (s.Xd - s.Xd1) * idd
        Se = Vt * np.conj(It); P, Q = Se.real, Se.imag
        Te = x["Edpp"] * idd + x["Eqpp"] * iq + (s.Xq2 - s.Xd2) * idd * iq
        dx["Eqp"] = (-x["Eqp"] - (s.Xd - s.Xd1) * idd + s.EFD(x)) / s.Td01
        dx["Edp"] = (-x["Edp"] + (s.Xq - s.Xq1) * iq) / s.Tq01
        dx["Eqpp"] = (-x["Eqpp"] + x["Eqp"] - (s.Xd1 - s.Xd2) * idd) / s.Td02
        dx["Edpp"] = (-x["Edpp"] + x["Edp"] + (s.Xq1 - s.Xq2) * iq) / s.Tq02
        IFD = x["Eqp"] + (s.Xd - s.Xd1) * idd
        VFE = x["VE"] + s.SE(x["VE"]) * x["VE"] + 0.38 * IFD
        VF = s.KF / s.TF * (VFE - x["XF"]); dx["XF"] = (VFE - x["XF"]) / s.TF
        VC = np.abs(Vt + 1j * s.XC * It)
        u_ = x["w"] - 1.0; yw = u_ - x["PW"]; dx["PW"] = (u_ - x["PW"]) / s.Tw          # PSS1A: washout, two lead-lags
        y1 = x["P1"] + s.T1 / s.T2 * (yw - x["P1"]); dx["P1"] = (yw - x["P1"]) / s.T2
        y2 = x["P2"] + s.T3 / s.T4 * (y1 - x["P2"]); dx["P2"] = (y1 - x["P2"]) / s.T4
        tl = np.maximum(s.TLP, 1e-4)
        dx["P3"] = np.where(s.TLP > 0, (y2 - x["P3"]) / tl, 0.0); dx["P4"] = np.where(s.TLP > 0, (x["P3"] - x["P4"]) / tl, 0.0)
        vs = np.clip(s.Kpss * np.where(s.TLP > 0, x["P4"], y2), -0.1, 0.1)
        vref = s.VREF + ((x["DVR"] + vs) if t >= T_L2N else 0.0)
        if getattr(s, "UELQ", None) is not None and t >= T_L2N:            # S31 sec 79: under-excitation limiter (CSN [EXT-5]: Almaraz II at -500 Mvar)
            vref = vref + s.KUEL * np.maximum(s.UELQ - Q, 0.0)
        err = vref - VC - VF; tb = np.maximum(s.TB, 1e-4)                  # AC1C TC/TB lead-lag on the error (S31 sec 29)
        yll = np.where(s.TB > 0, x["LL"] + s.TC / tb * (err - x["LL"]), err); dx["LL"] = np.where(s.TB > 0, (err - x["LL"]) / tb, 0.0)
        dx["VA"] = (s.KA * yll - x["VA"]) / s.TA                           # TA = exciter TA_1 (0.02 s in the v4 SyncUnit)
        dx["VA"] = np.where((x["VA"] >= 14.5) & (dx["VA"] > 0) | (x["VA"] <= -14.5) & (dx["VA"] < 0), 0.0, dx["VA"])
        VR = np.clip(x["VA"], -5.43, 6.03)
        dx["VE"] = (VR - VFE) / 0.8
        dx["PMf"] = (P - x["PMf"]) / 0.1
        if t >= T_L2N:
            Tm = s.PMH + s.Pmec * np.clip((t - 5.0) / 2.0, 0, 1) + x["DPG"]
            dx["w"] = (Tm - Te / x["w"]) / (2 * s.H)
            dx["d"] = WB * (x["w"] - 1)
            e = (s.QH - Q) - s.Kdrp * (np.abs(Vt) - s.VH)
            dv = s.Kiq * e + s.Kiq * s.KDB * np.sign(e) * np.maximum(np.abs(e) - s.QDB, 0.0)   # S34b sec 41: two-slope Q-hold
            dx["DVR"] = np.where((x["DVR"] >= 0.15) & (dv > 0) | (x["DVR"] <= -0.15) & (dv < 0), 0.0, dv)
            if t < getattr(s, "TQH", 0.0): dx["DVR"] = 0.0 * dv                     # S31 sec 67: Q-hold released at TQH
        g_ = (s.Kgov * (1 - x["w"]) - x["DPG"]) / s.Tgov
        dx["DPG"] = np.where((x["DPG"] >= s.GovLim) & (g_ > 0) | (x["DPG"] <= -0.3) & (g_ < 0), 0.0, g_)
        if not s.on.all():
            for k_ in ("d", "w", "Eqp", "Edp", "Eqpp", "Edpp", "VA", "VE", "XF", "PMf", "DPG", "DVR", "PW", "P1", "P2", "P3", "P4", "LL"): dx[k_] = np.where(s.on, dx[k_], 0.0)
        return dx

    def EFD(s, x):
        IFD = x["Eqp"]                                                        # FEX argument: KC*IFD/VE (IFD ~ Eqp + (Xd-Xd')id, use state value)
        return x["VE"] * s.FEX(0.2 * np.maximum(s._ifd, 0) / np.maximum(x["VE"], 1e-6))

    def run(s, tend, record=0.01, resume=None):
        C = s.C; n = s.n
        if resume is not None:                                            # S31 sec 82: continue a forked state (x, V, t, k, evq, out)
            x, V, t, k, evq, out = resume; nrec = max(1, int(round(record / s.dt))); t0w = time.time()
            return s._loop(x, V, t, k, evq, out, tend, nrec, t0w)
        x = dict(P3=np.zeros(s.nu), P4=np.zeros(s.nu), THF=np.zeros(len(s.eb)), IDs=np.zeros(len(s.rb)), VDFr=np.ones(len(s.rb)), PW=np.zeros(s.nu), P1=np.zeros(s.nu), P2=np.zeros(s.nu), PL=np.zeros(len(s.rb)), VF=s.e_vlf.copy(), PMf=s.P0.copy(), DPG=np.zeros(s.nu), DVR=np.zeros(s.nu), LL=np.zeros(s.nu), d=s.Ph0.copy(), w=np.ones(s.nu),
                 Edpp=np.zeros(s.nu), Eqpp=np.zeros(s.nu), Edp=np.zeros(s.nu), Eqp=np.zeros(s.nu), VA=np.zeros(s.nu), VE=np.ones(s.nu), XF=np.zeros(s.nu))
        V = np.array([C["Vlf"][b] * np.exp(1j * np.radians(C["Alf"][b])) for b in C["buses"]])
        s._ifd = np.zeros(s.nu); s.PMH = s.P0.copy(); s.QH = s.Q0.copy(); s.VH = s.V0.copy()
        x["THF"] = np.angle(V[s.eb]); V = s.network(x, 0.0, V); x["THF"] = np.angle(V[s.eb])
        out = {k: [] for k in ("t", "V", "A", "Ptie", "Qtie", "P", "Q", "w", "Efd", "DVR", "Pres", "Qres")}
        t = 0.0; nrec = max(1, int(round(record / s.dt))); k = 0; t0w = time.time()
        evq = sorted(s.events, key=lambda e: e[0])
        return s._loop(x, V, t, k, evq, out, tend, nrec, t0w)

    def _loop(s, x, V, t, k, evq, out, tend, nrec, t0w):
        rec_dt = nrec * s.dt; nxt = getattr(s, "_nxt", t)                    # S31 sec 82: time-based recording (the step may change)
        while t < tend - 1e-9:
            dq = getattr(s, "dt_quiet", None)
            h = dq if (dq and s.stage == "mac" and s.tq[0] <= t < s.tq[1]) else s.dt      # coarser step in the quiet minute
            rec = t >= nxt - 1e-9
            if getattr(s, "fork_t", None) is not None and not getattr(s, "forked", False) and t >= s.fork_t - 1e-9 and rec:
                s._nxt = nxt; s.forked = True; s.fork_state = (x, V, t, k, list(evq), out); return None   # S31 sec 82: stop at the fork, caller copies
            while evq and t >= evq[0][0] - 1e-9 and s.stage == "mac":
                te, kind, arg, val = evq.pop(0); s.apply_event(kind, arg, val, t); V = s.network(x, t, V)
            if s.stage == "src" and t >= T_S2M - 1e-12:
                s.init_machines(x, V); s.stage = "mac"; V = s.network(x, t, V)
            if not s.held and t >= T_L2N - 1e-12:
                It = s.mcur(x, V[s.ib])[0]; Se = V[s.ib] * np.conj(It)
                s.PMH = x["PMf"].copy(); s.QH = Se.imag.copy(); s.VH = np.abs(V[s.ib]).copy(); s.held = True
                if getattr(s, "PMH_T", None) is not None:              # S34 sec 20: dispatch targets from the PSCAD record (P, Q in pu of S; nan = keep)
                    m_ = ~np.isnan(s.PMH_T); s.Pmec = np.where(m_, np.nan_to_num(s.PMH_T) - s.PMH, s.Pmec)   # PSCAD form: the trim ramps 5 -> 7 s
                    if getattr(s, "QH_SET", False): m_ = ~np.isnan(s.QH_T); s.QH[m_] = s.QH_T[m_]
            if getattr(s, "TQH", 0.0) > T_L2N and not getattr(s, "qheld", False) and t >= s.TQH - 1e-12:   # S31 sec 67 (patch_qhold.py)
                It = s.mcur(x, V[s.ib])[0]; Se = V[s.ib] * np.conj(It); s.QH = Se.imag.copy(); s.VH = np.abs(V[s.ib]).copy(); s.qheld = True
            if rec:
                nxt += rec_dt
                s.record(out, x, t, V)
                s.Vcur = V                                                            # S31 sec 34: hooks see the bus voltages
                if getattr(s, "stop", None) is not None and s.stop(x, t): break          # e.g. loss of synchronism (rms_ramp.py)
            try:
                d1 = s.deriv(x, t, V)
                x1 = {kk: x[kk] + h * d1[kk] for kk in x}
                V1 = s.network(x1, t + h, V)
                d2 = s.deriv(x1, t + h, V1)
                xn = {kk: x[kk] + 0.5 * h * (d1[kk] + d2[kk]) for kk in x}
                if s.stage == "mac": xn["VE"] = np.maximum(xn["VE"], 0.0)
                Vn_ = s.network(xn, t + h, V1)
            except (ValueError, FloatingPointError, np.linalg.LinAlgError) as e_:   # S31 sec 37: a collapse ends the run,
                print(f"numerical collapse at t = {t:.3f} s ({type(e_).__name__}); run ended, series kept")   # output kept
                s.collapsed = t; break
            x, V = xn, Vn_
            t += h; k += 1
        s.record(out, x, t, V); s.wall = time.time() - t0w; s.xf, s.Vf, s.tf = x, V, t
        return {kk: np.array(v) for kk, v in out.items()}

    def record(s, out, x, t, V):
        out["t"].append(t); out["V"].append(np.abs(V) * VB); out["A"].append(np.degrees(np.angle(V)))   # bus angles (S31 sec 39)
        if "tie" in s.C:                                                   # CE equivalent: tie = branch FR -> CE-West (ce_equiv.py)
            i_, j_, y_ = s.C["tie"]; St = 0j if getattr(s, "tie_open", False) else V[i_] * np.conj((V[i_] - V[j_]) * y_) * SB
        else:
            Ifr = (V[s.FR] - s.Ef) * s.yF if s.fr_on else 0.0; St = V[s.FR] * np.conj(Ifr) * SB
        out["Ptie"].append(St.real); out["Qtie"].append(St.imag)
        if s.stage == "src":
            I_ = s.ysrc * (s.Esrc - V[s.ib]); Se = V[s.ib] * np.conj(I_) * SB
            out["Efd"].append(np.full(s.nu, np.nan))
        else:
            It = s.mcur(x, V[s.ib])[0]; Se = np.where(s.on, V[s.ib] * np.conj(It) * s.S, 0.0)
            out["Efd"].append(s.EFD(x))
        out["P"].append(Se.real); out["Q"].append(Se.imag); out["w"].append(x["w"].copy()); out["DVR"].append(x["DVR"].copy())
        idr0 = s.iref(t); Vr = np.abs(V[s.rb]); idr = x["IDs"] if s.RES_PL else s.resid(idr0, x["PL"], Vr)
        out["Pres"].append(Vr * idr * s.rS * SB); out["Qres"].append(-Vr * idr * s.rK * s.rS * SB)      # Q absorbed > 0 (cal_pre convention)


def parse_event(e):
    f = e.split(":") + [None, None]
    return float(f[0]), f[1], f[2], f[3]


def summary(C, o, w0, w1):
    s = (o["t"] >= w0) & (o["t"] <= w1)
    es = [i for i, b in enumerate(C["buses"]) if b not in ("PT-N", "PT-S", "PS-PT", "FR", "MA", "MA-B", "Morocco term") and not b.startswith("PS-")]
    dv = o["V"][s].mean(0) - np.array([C["Vlf"][b] * VB for b in C["buses"]])
    isu = [i for i, u in enumerate(C["units"]) if u["kind"] == "unit"]
    f = o["w"][s][:, isu].mean(1) * 50
    print(f"window {w0:g}-{w1:g} s: ES dV mean {dv[es].mean():+.2f} min {dv[es].min():+.2f} max {dv[es].max():+.2f} kV; "
          f"tie P {o['Ptie'][s].mean():+.0f} MW Q {o['Qtie'][s].mean():+.0f} Mvar; machines P {o['P'][s][:, isu].sum(1).mean():.0f} "
          f"Q {o['Q'][s][:, isu].sum(1).mean():+.0f}; RES P {o['Pres'][s].sum(1).mean():.0f} Q abs {o['Qres'][s].sum(1).mean():+.0f}; "
          f"f {f.mean():.4f} Hz (p-p {1e3 * np.ptp(f):.1f} mHz)")
    return dv


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--tend", type=float, default=20.0)
    ap.add_argument("--dt", type=float, default=0.001); ap.add_argument("--out"); ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--init", choices=("state", "lf"), default="state")
    ap.add_argument("--cf", type=float, default=0.0)      # RES Rf-Cf shunt in the network (test only; 0 = as PSCAD, filter in the loop)
    ap.add_argument("--src", choices=("stiff", "xd2"), default="stiff")
    ap.add_argument("--vref", choices=("state", "lf"), default="state")   # exciter VREF from the hand-over state or the load-flow init
    ap.add_argument("--event", nargs="*", default=[])                       # t:kind[:arg[:value]] (see the docstring)
    ap.add_argument("--xc-sign", type=float, default=1.0)                  # test: VC = |Vt + j sign*XC It| (S30 sec 32)
    ap.add_argument("--kpod", type=float, default=0.4)                      # RES power-feedback gain (module block at (26,336); S30 sec 32 test)
    ap.add_argument("--respl", action="store_true")                         # RES power loop (S30 sec 41), default = PSCAD constant current
    ap.add_argument("--design", default="v4")                               # v4 = PSCAD as built; v5 = V5_DYNAMICS_DESIGN.md (design.py)
    ap.add_argument("--kqf", type=float, default=0.0)                       # load Q frequency exponent (-1 = PSCAD R-L mirror; sec 44)
    a = ap.parse_args()
    C = load_case(a.work)
    from design import apply_design_case, apply_design
    apply_design_case(C, a.design)
    for r in C["res"]: C["shunt"][r["ib"]] += a.cf * r["ycf"]
    over = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.set}
    sm = Sim(C, a.dt, over, a.src); sm.init_mode = a.init; sm.vref_mode = a.vref; sm.KPOD = a.kpod; sm.RES_PL = a.respl; sm.LOAD_KQF = a.kqf; apply_design(sm, a.design); sm.XC = sm.XC * a.xc_sign
    sm.events = [parse_event(e) for e in a.event]
    o = sm.run(a.tend)
    print(f"{C['tag']}: {a.tend:g} s in {sm.wall:.1f} s wall (dt {a.dt * 1e3:g} ms)" + (f"; overrides {over}" if over else ""))
    for w in ((4.5, 5.0), (9.5, 10.0), (14.0, 18.0)):
        if o["t"][-1] >= w[1]: summary(C, o, *w)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), f"out_{C['tag']}.npz")
    np.savez_compressed(out, buses=np.array(C["buses"]), units=np.array([u["name"] for u in C["units"]]), res=np.array([r["name"] for r in C["res"]]),
                        Vlf=np.array([C["Vlf"][b] * VB for b in C["buses"]]), **o)
    print(out)
