r"""RMS (phasor) model of a built v2 PSCAD case: case data (S30 sec 31).

usage (module): from case_v2 import load_case; C = load_case(r"C:\PSCAD_work\v4b")
usage (cli):    python iberia_eq\rms\case_v2.py C:\PSCAD_work\v4b      (prints a summary)

One source of truth: everything that build_v2.py put into the PSCAD case is read back from the case itself or from the
data build_v2 used, never re-typed:
  - network: the accepted pandapower state (cal_s29/base_vk3_net.p, as build_v2), with build_v2's rules: unit step-up
    transformers "T G*" dropped (lumped into the machine), pump / Morocco transformers kept, RES and dispatch-shift sgens
    of zones without a RES plant netted into the zone load, the "HVDC from ES" sgen dropped (France source supplies it);
  - units: SyncUnit / PumpUnit instance parameters from the case .pscx (Main), named and placed with the build log lines
    "unit <name> at <bus> P .. Q .. S .." (pumps: build_v2's PUMPS list, parsed from build_v2.py);
  - RES plants: build log lines "RES <name> at <bus> <mw> MW S <S> [Pref factor f]" and "RES Kpf"; Cf / Rf from the
    RES_Plant instances;
  - France source: the source3 instance (Es, Ph incl. --fr-dang, Z1, Phi1);
  - loads: build_v2's exponential loads (ALPHA 0.8, BETA 4.1 on "Load ..." of metered buses, HVDC constant P) and
    constant-impedance elements (other loads, shunts) at the load-flow voltage.
System base 100 MVA, 400 kV.
"""
import ast, os, re, sys
import numpy as np
import pandapower as pp
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PSC = os.path.join(HERE, "..", "pscad")
SB, VB, W50 = 100.0, 400.0, 2 * np.pi * 50
ZB = VB ** 2 / SB
ALPHA, BETA = 0.8, 4.1          # = build_v2.py
PTB = {"PT-N", "PT-S", "PS-PT"}


def _num(s):
    return float(re.match(r"\s*([-+0-9.eE]+)", str(s)).group(1))


def _instances(pscx):
    r = ET.parse(pscx).getroot()
    m = [d for d in r.iter("Definition") if d.get("name") == "Main"][0]
    out = []
    for c in m.iter("User"):
        out.append((c.get("defn"), {p.get("name"): p.get("value") for p in c.iter("param")}))
    return out


def _pumps():
    src = open(os.path.join(PSC, "build_v2.py"), encoding="utf-8").read()
    return ast.literal_eval(re.search(r"PUMPS = (\[.*?\])\n", src, re.S).group(1))


def load_case(work, net_path=None, blog=None):
    work = os.path.abspath(work); tag = os.path.basename(work)
    blog = blog or os.path.join(PSC, f"build_{tag}.out")
    net = pp.from_pickle(net_path or os.path.join(HERE, "..", "cal_s29", "base_vk3_net.p"))
    V = dict(zip(net.bus.name, net.res_bus.vm_pu)); A = dict(zip(net.bus.name, net.res_bus.va_degree))
    # S34 sec 23: build_v2 normalised every load (G = P0 VF^(alpha-2) / vlf^alpha) and constant-Z element with the BASE load-flow
    # voltages; the patches (Catalonia split, CAT-S load) moved bus voltages but not those coefficients. So the coefficients use the
    # base voltages (VB_) also when net_path is a patched network.
    VB_ = V
    if net_path:
        _nb = pp.from_pickle(os.path.join(HERE, "..", "cal_s29", "base_vk3_net.p")); pp.runpp(_nb)
        VB_ = {**V, **dict(zip(_nb.bus.name, _nb.res_bus.vm_pu))}
    log = open(blog, encoding="utf-8", errors="replace").read().splitlines()
    ins = _instances(os.path.join(work, "v2.pscx"))
    # ---- buses: drop the unit terminal buses whose transformer is lumped into the machine
    gterm = {net.bus.name[t.lv_bus] for _, t in net.trafo.iterrows() if t["name"].startswith("T G")}
    buses = [b for b in net.bus.name if b not in gterm]
    ix = {b: i for i, b in enumerate(buses)}; n = len(buses)
    Y = np.zeros((n, n), complex)
    def series(a, b, z, ya=0.0, yb=0.0):
        y = 1 / z; i, j = ix[a], ix[b]
        Y[i, i] += y + ya; Y[j, j] += y + yb; Y[i, j] -= y; Y[j, i] -= y
    BN = dict(zip(net.bus.index, net.bus.name))
    for _, ln in net.line.iterrows():
        nc = ln.parallel; Lk = ln.length_km
        R = ln.r_ohm_per_km * Lk / nc; X = ln.x_ohm_per_km * Lk / nc; C = max(ln.c_nf_per_km * Lk * nc * 1e-3, 1e-6)   # = build_v2
        b2 = 1j * W50 * C * 1e-6 * ZB / 2
        series(BN[ln.from_bus], BN[ln.to_bus], (R + 1j * X) / ZB, b2, b2)
    for _, tr in net.trafo.iterrows():
        if not (tr["name"].startswith("T PS") or tr["name"] == "T Morocco"): continue
        S = tr.sn_mva; ym = (0.0016 - 1j * 0.02) * S / SB          # xfmr-3p2w NLL 0.0016 pu, Im1 2 % (on winding 1)
        series(BN[tr.hv_bus], BN[tr.lv_bus], 1j * tr.vk_percent / 100 * SB / S, ym, 0.0)
    # ---- shunts (Mvar at 1 pu, constant Z) and loads
    shunt = np.zeros(n, complex)
    for _, sh in net.shunt.iterrows():
        shunt[ix[BN[sh.bus]]] += -1j * sh.q_mvar * sh.step / SB
    plant_zones = set(); res = []
    kpf = None
    for ln in log:
        m = re.match(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)(?:\s+Pref factor ([\d.]+))?", ln.strip())
        if m:
            res.append(dict(name=m.group(1), bus=m.group(2), mw=float(m.group(3)), S=float(m.group(4)),
                            fpr=float(m.group(5) or 1.0))); plant_zones.add(m.group(2))
        m = re.match(r"RES Kpf (\S+)", ln.strip())
        if m: kpf = float(m.group(1))
    plant_zones |= {"BAD", "WAN"}
    NET = {}
    for _, s_ in net.sgen.iterrows():
        nm = s_["name"]
        if nm.startswith(("RES ", "DSP ")):
            z = nm.split()[-1]
            if z not in plant_zones: NET[z] = (NET.get(z, (0, 0))[0] + s_.p_mw, NET.get(z, (0, 0))[1] + s_.q_mvar)
    metb = {b for b in buses if " term" not in b and b != "FR"}
    expl = []                                                    # (bus index, P coefficient, Q coefficient, alpha, beta)
    for i_, ld in net.load.iterrows():
        bus = BN[ld.bus]; z = ld["name"].split()[-1]
        P_, Q_ = net.res_load.at[i_, "p_mw"], net.res_load.at[i_, "q_mvar"]
        if ld["name"].startswith("Load ") and z in NET: P_ -= NET[z][0]; Q_ -= NET[z][1]
        vlf = VB_[bus]
        if bus in metb and (ld["name"].startswith("Load ") or ld["name"].startswith("HVDC")):
            al, be = (0.0, 0.0) if ld["name"].startswith("HVDC") else (ALPHA, BETA)
            expl.append(dict(bus=ix[bus], P=max(P_, 0.0) / vlf ** al / SB if P_ > 1.0 else 0.0,
                             Q=Q_ / vlf ** be / SB if Q_ > 1.0 else 0.0, al=al, be=be, name=ld["name"]))
            if Q_ < -1.0: shunt[ix[bus]] += -1j * Q_ / (vlf ** 2 * SB)        # capacitive remainder, constant Z
        else:
            shunt[ix[bus]] += ((P_ if P_ > 1.0 else 0.0) - 1j * (Q_ if abs(Q_) > 1.0 else 0.0)) / (vlf ** 2 * SB)
    # ---- RES plants
    rinst = [p for d, p in ins if d and d.endswith(":RES_Plant")]
    Rf = _num(rinst[0]["Rf"]) if rinst else 10.6667
    for r_ in res:
        cand = [p for p in rinst if abs(_num(p["Sbase"]) - r_["S"]) < 0.06]   # log prints S to 0.1
        p = cand[0] if cand else {}
        r_["Cf"] = _num(p.get("Cf", 0.001167 * r_["S"])); r_["Kpf"] = _num(p.get("Kpf", kpf if kpf is not None else -0.135)); r_["Imax"] = _num(p.get("Imax", 1.1))
        r_["ib"] = ix[r_["bus"]]
        r_["ycf"] = ZB / (Rf + 1 / (1j * W50 * r_["Cf"] * 1e-6))   # NOT added to the network: the plant controls the POI current
        # Isrc = ICx - ILx (stage3/build_resplant.py, S17), i.e. the Rf-Cf filter is inside the current loop (S30 sec 31)
    # ---- units
    sinst = [p for d, p in ins if d and d.endswith(":SyncUnit")]
    pinst = [p for d, p in ins if d and d.endswith(":PumpUnit")]
    units = []
    for ln in log:
        m = re.match(r"unit (.+?)\s+at (\S+(?: term)?)\s+P\s+(-?[\d.]+) Q\s+([-+\d.]+) S\s+([\d.]+) V ([\d.]+) ang\s+([-+\d.]+)", ln.strip())
        if not m: continue
        nm, bus, P0, Q0, S = m.group(1).strip(), m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5))
        Vl, al = float(m.group(6)), np.radians(float(m.group(7)))        # pairs with equal S, P0 (E1 N / CYL, E3 VAL / CAT) differ in V0, Ph0
        cand = [p for p in sinst if abs(_num(p["Sbase"]) - S) < 1.0 and abs(_num(p["P0"]) - P0) < 1.0
                and abs(_num(p["V0"]) - Vl) < 2e-4 and abs(_num(p["Ph0"]) - al) < 2e-4]
        if not cand and net_path:                                    # S34 sec 19: a patched network (Catalonia split, CAT-S load) moved
            # every V0 / Ph0. Match by S / P0, then by Ph0 = the bus angle of this network's load flow (patch_lfstate.py rule);
            # the unit's bus is that bus (G2 / G3: CAT -> CAT-S).
            for p in sinst:
                if abs(_num(p["Sbase"]) - S) >= 1.0 or abs(_num(p["P0"]) - P0) >= 1.0 or any(u_["prm"] is p for u_ in units): continue
                hit = [b for b in buses if abs(np.radians(A[b]) - _num(p["Ph0"])) < 2e-4]
                if bus in hit or (bus == "CAT" and "CAT-S" in hit):
                    cand = [p]; bus = bus if bus in hit else "CAT-S"; break
        if not cand: raise ValueError(f"no SyncUnit instance for {nm} (S {S}, P0 {P0})")
        units.append(dict(name=nm, kind="unit", bus=bus, prm=cand[0]))
    for m_, bus, mw in _pumps():
        cand = [p for p in pinst if abs(_num(p["P0"]) + mw) < 0.5]
        if not cand: raise ValueError(f"no PumpUnit instance for {m_}")
        units.append(dict(name=m_, kind="pump", bus=bus, prm=cand[0]))
    for u in units:
        p = u["prm"]; g = lambda k, d=0.0: _num(p[k]) if k in p and p[k] not in ("", None) else d
        u.update(ib=ix[u["bus"]], S=g("Sbase"), H=g("H"), P0=g("P0"), Q0=g("Q0"), V0=g("V0"), Ph0=g("Ph0"),
                 Pmec=g("Pmec"), Kgov=g("Kgov"), Tgov=g("Tgov", 5.0), GovLim=g("GovLim"), KA=g("KA", 400.0), KF=g("KF", 0.03),
                 TF=g("TF", 1.0), XC=g("XCc"), Kdrp=g("Kdrp"), Kiq=g("Kiq"),
                 TA=g("ExTA", 0.02), TB=g("ExTB", 0.0), TC=g("ExTC", 0.0), Kpss=g("PSSK", 0.0), Tw=g("PSSTw", 10.0),   # S31 sec 29:
                 T1=g("PSST1", 0.391), T2=g("PSST2", 0.02), T3=g("PSST3", 0.391), T4=g("PSST4", 0.02),           # the twin reads
                 Tq01=g("MTq01", 0.85),                                                                          # the published values
                 Xd=g("XmD", 1.79), Xd1=g("XmD1", 0.169), Xd2=g("XmD2", 0.135), Xq=g("XmQ", 1.71), Xq1=g("XmQ1", 0.228),
                 Xq2=g("XmQ2", 0.2), Ra=0.002, Td01=4.3, Td02=0.032, Tq02=0.05)
    # ---- France source
    src = [p for d, p in ins if d == "master:source3"][0]
    Ef = _num(src["Es"]) / VB * np.exp(1j * np.radians(_num(src["Ph"])))
    ZF = _num(src["Z1"]) * np.exp(1j * np.radians(_num(src.get("Phi1", "85")))) / ZB
    from audit_twin import audit                                  # S31 sec 19: structure audit; the twin follows Nqaxw
    findings, nq1 = audit(os.path.join(work, "v2.pscx"))
    for f_ in findings: print(f"TWIN AUDIT ({tag}): {f_}", file=sys.stderr)
    return dict(audit=findings, nq1=nq1, tag=tag, buses=buses, ix=ix, Y=Y, shunt=shunt, expl=expl, res=res, units=units, Ef=Ef, ZF=ZF, ifr=ix["FR"],
                Vlf={b: V[b] for b in buses}, Alf={b: A[b] for b in buses}, kpf=kpf, net_tag=os.path.basename(net_path or "base_vk3_net.p"))


if __name__ == "__main__":
    C = load_case(sys.argv[1])
    print(f"{C['tag']}: {len(C['buses'])} buses, {len(C['units'])} machines ({sum(u['kind'] == 'pump' for u in C['units'])} pumps), "
          f"{len(C['res'])} RES (Kpf {C['kpf']}), {len(C['expl'])} exponential loads")
    print(f"France: Ef {abs(C['Ef']) * VB:.2f} kV {np.degrees(np.angle(C['Ef'])):+.3f} deg behind {abs(C['ZF']) * ZB:.1f} ohm")
    for u in C["units"]:
        print(f"  {u['kind']:4s} {u['name']:24s} at {u['bus']:13s} S {u['S']:7.1f} P0 {u['P0']:7.1f} Q0 {u['Q0']:+7.1f} H {u['H']:.2f} "
              f"KA {u['KA']:.0f} XC {u['XC']:.2f} Kdrp {u['Kdrp']:.1f} Kiq {u['Kiq']:.3f} Kgov {u['Kgov']:.3f} Pmec {u['Pmec']:+.4f} Xd'' {u['Xd2']:.3f}")
    print("  RES P lf", round(sum(r['mw'] for r in C['res'])), "MW; Cf Q at 1 pu", round(sum((-C['shunt'][r['ib']] * 0 + r['ycf']).imag for r in C['res']) * SB), "Mvar")
