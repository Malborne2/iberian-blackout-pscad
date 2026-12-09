r"""Apply a dynamics design version to an RMS case (iberia_eq/V5_DYNAMICS_DESIGN.md, S30 sec 44).

usage (module): from design import apply_design; C = apply_design_case(C, "v5"); sm = Sim(C, ...); apply_design(sm, "v5")
                tools: rms_sim.py / rms_modes.py / rms_cefit.py / rms_ramp.py / rms_gep.py --design v5
"v4" (default) = the PSCAD case as built: nothing changes.
"v5" = the design in V5_DYNAMICS_DESIGN.md section 3, all parameters from iberia_eq/rms/v5_params.json (one place):
  3.1 RES: power control (Sim.RES_PL; IDREF = Pref / VDF, current lag TC), POD term off (KPOD 0), Pref factors reset to
      1 (with power control the plant delivers Pref; the res_pref factors were fitted to the P ~ V law);
  3.2 PSS1A on the units listed in the file (CCGTs), with the file's Kpss / Tw / T1..T4;
  3.3 loads: Q of the exponential loads x f_bus^kqf with kqf -1 (mirror of the PSCAD R-L loads), P independent of f;
  3.4 CE equivalent (ce_equiv.add_ce with the file's "ce" block), replacing the France source.
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def params(design):
    return json.load(open(os.path.join(HERE, f"{design}_params.json"), encoding="utf-8")) if design != "v4" else {}


def apply_design_case(C, design, ce_over=None):
    """Case-level changes (before Sim is built): the CE equivalent. ce_over: add_ce keyword overrides (S34 sec 19: P_t / Q_t from
    the PSCAD record, rms_replay --init-json)."""
    P = params(design)
    if P.get("ce"):
        from ce_equiv import add_ce
        add_ce(C, **{**{k: v for k, v in P["ce"].items() if not k.startswith("_")}, **(ce_over or {})})
    # S31 sec 22: the design file must describe the case, not silently override it. Each design unit parameter is
    # compared with the case's instance value (published SyncUnit / PumpUnit parameters); differences are printed as
    # TWIN DESIGN != CASE and kept in C["design_vs_case"]. The design value is used (design studies), but a twin result
    # is valid for that PSCAD case only if the list is empty (V5_DYNAMICS_DESIGN.md sec 5.0 rule 1).
    PUB = dict(Kiq="Kiq", Kdrp="Kdrp", KA="KA", TA="ExTA", TB="ExTB", TC="ExTC", Kpss="PSSK", T1="PSST1", T2="PSST2", T3="PSST3", T4="PSST4", Tw="PSSTw", Tq01="MTq01",
               KF="KF", TF="TF")
    diff = C.setdefault("design_vs_case", [])
    for nm, kv in P.get("unit_params", {}).items():
        for u in C["units"]:
            if u["name"] != nm: continue
            prm = u.get("prm", {})
            for k, v in kv.items():
                pk = PUB.get(k)
                if pk is None or pk not in prm or prm[pk] in ("", None): continue
                try: cv = float(prm[pk])
                except ValueError: continue
                if abs(cv - float(v)) > 1e-9 * max(1.0, abs(cv)):
                    diff.append(f"{nm} {k}: design {v} != case {pk} {cv}")
            u.update(kv)
    import sys as _s
    for d in diff: print(f"TWIN DESIGN != CASE ({C.get('tag')}): {d}", file=_s.stderr)
    return C


def apply_design(sm, design):
    """Sim-level changes (after Sim is built, before run)."""
    P = params(design)
    if not P: return sm
    r = P["res"]; sm.RES_PL = r["power_control"]; sm.KPOD = r["kpod"]; sm.TC = r["TC"]; sm.TVDF = r["TVDF"]
    if r.get("pref_factor_reset"): sm.rf = np.full_like(sm.rf, 0.9)            # Pref = 0.9 pu of S = plant MW (S = MW / 0.9)
    sm.LOAD_KPF, sm.LOAD_KQF = P["loads"]["kpf"], P["loads"]["kqf"]
    ps = P["pss"]; U = [u["name"] for u in sm.C["units"]]
    for nm in ps["units"]:
        i = U.index(nm)
        sm.Kpss[i], sm.Tw[i], sm.T1[i], sm.T2[i], sm.T3[i], sm.T4[i] = ps["Kpss"], ps["Tw"], ps["T1"], ps["T2"], ps["T3"], ps["T4"]
    return sm


def locked_equilibrium(sm, tset=12.0):
    """Settle with the rotors locked (rms_sim.T_L2N moved past tset), then make that state an exact equilibrium of the
    released system: PMH = P, QH = Q, VH = |Vt| at that state, outer Q loop DVR = 0, release time back to 0
    (S30 sec 44). Used to linearise designs whose released time response is unstable before tuning."""
    import rms_sim as rs
    rs.T_L2N = 1e9; sm.run(tset); x, V, t = sm.xf, sm.Vf, sm.tf
    It = sm.mcur(x, V[sm.ib])[0]; S = V[sm.ib] * np.conj(It)
    sm.PMH = S.real - sm.Pmec * 1.0 - x["DPG"]; sm.QH = S.imag.copy(); sm.VH = np.abs(V[sm.ib]).copy(); sm.held = True
    x["DVR"][:] = 0.0; x["PMf"] = S.real.copy(); rs.T_L2N = 0.0
    return x, V, t
