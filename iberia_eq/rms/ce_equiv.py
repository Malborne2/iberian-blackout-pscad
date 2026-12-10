r"""Continental-Europe (CE) equivalent for the RMS model, replacing the France infinite bus (S30 sec 33).

usage (module): from ce_equiv import add_ce; add_ce(C, **prm)      (C from case_v2.load_case)
Structure (RUNLOG S30 sec 30 B / sec 33):
    Iberia ... bus FR --[X_IW ohm]-- bus CEW (machine CE-West, S_W, H_W) --[X_EW ohm]-- bus CEE (machine CE-East, S_E, H_E)
The France source3 (Ef behind ZF) is removed; with X_inf > 0 a stiff 50 Hz source (the rest of CE, which is much
larger than the modal masses) sits behind X_inf at CEE, carrying no power at the start. Both CE machines use the SyncUnit model (6th order, AC1C, no outer Q loop,
no XC; their own governor Kgov/Tgov/GovLim = CE primary control). The tie flow is the branch FR -> CEW.
Initial state: the load-flow voltage at FR; the tie carries P_t + jQ_t from FR to CEW (P_t = pre-event AC export
target, Q_t = Iberian Q export, PSCAD v4b +320 Mvar); CE-West absorbs it all (flow CEW -> CEE zero), CE-East floats at
zero output. The units start as stiff sources at these voltages (rms_sim start-up), so P_t is the tie flow until release.
Parameters (defaults are a starting point for the fit, not a result):
    S_W, S_E [MVA], H_W, H_E [s], X_IW, X_EW [ohm at 400 kV], Kgov_W, Kgov_E [pu/pu on own S], Tgov [s], GovLim [pu],
    P_t, Q_t [MW, Mvar]
"""
import numpy as np
from case_v2 import SB, VB, ZB


def add_ce(C, S_W=100000.0, H_W=4.0, S_E=100000.0, H_E=4.0, X_IW=20.0, X_EW=60.0, Kgov_W=3.0, Kgov_E=3.0, Tgov=5.0,
           GovLim=0.03, P_t=500.0, Q_t=320.0, R_frac=0.0, X_inf=0.0, inf_at_W=0.0, Tgov_W=None, Tgov_E=None):
    b = C["buses"]; n = len(b); iFR = C["ifr"]
    Y = np.zeros((n + 2, n + 2), complex); Y[:n, :n] = C["Y"]
    sh = np.zeros(n + 2, complex); sh[:n] = C["shunt"]
    iW, iE = n, n + 1
    def br(i, j, z):
        y = 1 / z; Y[i, i] += y; Y[j, j] += y; Y[i, j] -= y; Y[j, i] -= y
    zIW = (R_frac + 1j) * X_IW / ZB; zEW = (R_frac + 1j) * X_EW / ZB
    br(iFR, iW, zIW); br(iW, iE, zEW)
    Vfr = C["Vlf"]["FR"] * np.exp(1j * np.radians(C["Alf"]["FR"]))
    It = np.conj((P_t + 1j * Q_t) / SB / Vfr)                       # FR -> CEW
    VW = Vfr - zIW * It; VE = VW                                     # no W -> E flow
    C["buses"] = b + ["CEW", "CEE"]; C["ix"].update(CEW=iW, CEE=iE); C["Y"] = Y; C["shunt"] = sh
    C["Vlf"].update(CEW=abs(VW), CEE=abs(VE)); C["Alf"].update(CEW=np.degrees(np.angle(VW)), CEE=np.degrees(np.angle(VE)))
    SW = VW * np.conj(-It) * SB                                      # CE-West output (it absorbs the tie flow)
    base = dict(Ra=0.002, Td01=4.3, Td02=0.032, Tq01=0.85, Tq02=0.05, Xd=1.79, Xd1=0.169, Xd2=0.135, Xq=1.71, Xq1=0.228, Xq2=0.2,
                KA=80.0, KF=0.03, TF=1.0, XC=0.0, Kdrp=0.0, Kiq=0.0, Pmec=0.0, Tgov=Tgov, GovLim=GovLim, kind="ce")
    C["units"].append(dict(base, name="CE-West", bus="CEW", ib=iW, S=S_W, H=H_W, P0=SW.real, Q0=SW.imag, V0=abs(VW),
                           Ph0=np.angle(VW), Kgov=Kgov_W, Tgov=Tgov if Tgov_W is None else Tgov_W))   # S34 sec 19: PSCAD c4t CE-West Tgov 1.0
    C["units"].append(dict(base, name="CE-East", bus="CEE", ib=iE, S=S_E, H=H_E, P0=0.0, Q0=0.0, V0=abs(VE),
                           Ph0=np.angle(VE), Kgov=Kgov_E, Tgov=Tgov if Tgov_E is None else Tgov_E))   # S34 sec 29: slow CE-East term
    if X_inf > 0:                                                    # rest of CE: stiff 50 Hz source behind X_inf at CE-East
        if inf_at_W:                                                 # S30 sec 37: rest of CE at CE-West (joint fit candidate)
            C["Ef"] = VW; C["ZF"] = (R_frac + 1j) * X_inf / ZB; C["ifr"] = iW
        else:
            C["Ef"] = VE; C["ZF"] = (R_frac + 1j) * X_inf / ZB; C["ifr"] = iE
    else:
        C["Ef"] = 0.0; C["ZF"] = 1e9                                 # France source removed, no infinite bus
    C["tie"] = (iFR, iW, 1 / zIW)
    C["ce"] = dict(S_W=S_W, H_W=H_W, S_E=S_E, H_E=H_E, X_IW=X_IW, X_EW=X_EW, Kgov_W=Kgov_W, Kgov_E=Kgov_E, Tgov=Tgov,
                   GovLim=GovLim, P_t=P_t, Q_t=Q_t, R_frac=R_frac, X_inf=X_inf, inf_at_W=inf_at_W)
    return C
