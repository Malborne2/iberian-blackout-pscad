r"""Reactive balance of the Iberian network during the r 79.3-81 sag of a PSCAD record (RUNLOG S34c sec 71, agent claude-main).

usage: python iberia_eq/pscad/q_sag_balance.py <stage-C run, e.g. v36gk1ec> [--work <build folder>] [--at 78.5 79.3 79.8 80.2 80.5 81.0]
                                              [--ref 79.3] [--fig <png>] [--quiet]
Part A, from the record only (3-cycle centred PMU phasors of every 400 kV bus, slip_centre_op.centre_phasors): every reactive
term of the Iberian network (all buses except Morocco and the CE equivalents; the FR hub and the CAT-FR / FR-N lines count as
Iberian, the France import is -QFR at the FR hub, the Morocco import is the MA-B -> MA line flow) in Mvar, + = produced:
  units         SyncUnit / PumpUnit QOUT x Sbase (terminal), Iberian units only (embedded E1-E3 incl.)
  unit trafos   -|I|^2 X of the unit step-up transformers (pp net vk)
  RES           -(VQ ID - VD IQ) x Sbase (RES_Plant, + = produced; the plants absorb, Kpf -0.15)
  import FR     -QFR (QFR > 0 = Iberia exports Q to France)          import MA   Morocco line flow into MA-B
  charging      line B/2 (|Vi|^2 + |Vj|^2) (pp line c_nf)            series      -|I|^2 X of every line (pi model) and transformer
  shunts        Cint (capacitive), Reac (reactors), Qdso (fitted distribution shunts): -q_mvar |V|^2 (constant admittance in PSCAD)
  loads         zone loads by the built law (lf2: Q ~ V^2 VF^4 = V^6, x MZ = M_ES x PVF), pumps / HVDC constant R (Q 0)
  mismatch      sum of the above (phasor / law error; the replay of a 1 ms EMT record in a fast swing, should stay < ~5 %)
Part B, network solve (slip_centre_op.state, xd 0.25 behind the recorded EMFs, lf2 loads): the 400 kV voltages at each time when
one group is set back to its r --ref state (CE EMFs turned with the Iberian reference = no slip-angle growth; Iberian unit EMF
magnitudes; RES currents; load admittances) and the shunt capacitance (Mvar at 1 pu, spread over the Spanish load buses pro rata
to their load) that holds Madrid at its r --ref voltage.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); os.environ.setdefault("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work"); ap.add_argument("--ref", type=float, default=79.3)
ap.add_argument("--at", type=float, nargs="+", default=[78.5, 79.3, 79.8, 80.2, 80.5, 81.0]); ap.add_argument("--fig"); ap.add_argument("--quiet", action="store_true")
ap.add_argument("--xd", type=float, default=0.25, help="Part B EMF reactance (fullnet_swing default 0.25)")
A = ap.parse_args()
if not A.work:
    from legacy_out import WORK as _W; A.work = os.path.join(_W, re.sub(r"(c|c1|c2|b|b1)$", "", A.run))
T = sorted(set(A.at) | {A.ref})
sys.argv = [sys.argv[0], A.run, "--work", A.work, "--at", str(T[0]), "--xd", str(A.xd)]
import slip_centre_op as S
S.RESMAP_CALLS = True; S.resmap(); S.centre_phasors(T[0] - 0.2, T[-1] + 0.2)
SB, VB = S.SB, S.VB; W = 2 * np.pi * 50
OUT_B = ("MA", "Morocco term", "CEW", "CEE")                      # outside the Iberian balance
VAR = {"lf2": 1.0, "mz": 1.0, "poff": 0.02, "vtx": 1.0}             # as fullnet_swing's defaults (S34 sec 2 / 4)

def phasors(kk, net):
    x = S.r[kk]; Vm = {S.PB.get(b, b): S.ph(b, x) for b in S.buses}
    return Vm

def balance(kk):
    """Part A at record index kk: dict of reactive terms (Mvar, + = produced in Iberia) and per-line series losses."""
    S.k = kk; net, BI, Ya, idx, iw, ie, zw = S.build(VAR); x = S.r[kk]
    Vm = phasors(kk, net); out = {}; perline = {}
    # units (terminal Q) and their step-up transformer losses
    xt = {net.bus.name[tr.lv_bus]: tr.vk_percent / 100 * SB / tr.sn_mva for _, tr in net.trafo.iterrows()}
    qu = {"units sync (G1-G8)": 0.0, "units embedded (E1-E3)": 0.0, "pumps (motor Q)": 0.0}; qtr = 0.0; per_unit = {}
    for i, d, p0, sb, b in S.units:
        if b is None or b in OUT_B: continue
        s = (S.ch(i + ":POUT", kk) + 1j * S.ch(i + ":QOUT", kk)) * sb
        if abs(s) < 1e-3 * SB: continue
        g = "pumps (motor Q)" if d == "PumpUnit" else "units sync (G1-G8)" if b.endswith(" term") else "units embedded (E1-E3)"
        qu[g] += s.imag; per_unit[f"{b[:12]}({p0:g})"] = s.imag
        if b.endswith(" term"):
            hv = net.bus.name[net.trafo.hv_bus[net.trafo.lv_bus == BI[b]].iloc[0]]; I = np.conj(s / SB / Vm[hv]); qtr += abs(I) ** 2 * xt[b] * SB
    out.update(qu); out["unit trafo I2X"] = -qtr
    # pump-unit transformers (PS-* buses recorded on both sides): counted with the other transformers below
    # RES
    qres = 0.0; qres_tr = 0.0; pres = 0.0
    for i, nm, bus, Sb in S.resmap():
        VD, VQ, ID, IQ = (S.ch(i + f":{q}", kk) for q in ("VD", "VQ", "ID", "IQ"))
        q = -(VQ * ID - VD * IQ) * Sb; pres += (VD * ID + VQ * IQ) * Sb
        if S.ch(i + ":TRIP", kk) > 0.5: qres_tr += q
        else: qres += q
    out["_Pres"] = pres; out["RES running"] = qres; out["RES tripped (filter residue)"] = qres_tr
    # ties
    out["import FR (-QFR)"] = -S.ch("QFR", kk); out["_PFR"] = S.ch("PFR", kk)
    qma = 0.0; pma = 0.0
    if not ("BRKMA" in S.c and S.c["BRKMA"][kk] > 0.5):
        ln = net.line[net.line.name == "MA-B-MA"].iloc[0]; zb = VB ** 2 / SB
        z = (ln.r_ohm_per_km + 1j * ln.x_ohm_per_km) * ln.length_km / ln.parallel / zb; ysh = 1j * W * ln.c_nf_per_km * 1e-9 * ln.length_km * ln.parallel * zb / 2
        Vb, Va = Vm["MA-B"], Vm["MA"]; I = (Va - Vb) / z - Vb * ysh   # into MA-B from the line
        smb = Vb * np.conj(I) * SB; qma, pma = smb.imag, smb.real
    out["import MA"] = qma
    Ifr = np.conj((S.ch("PFR", kk) + 1j * S.ch("QFR", kk)) / SB / Vm["FR"]); Vcew = Vm["FR"] - zw * Ifr
    ce = {"V CEW kV": abs(Vcew) * VB, "I2X L_CEW Mvar": abs(Ifr) ** 2 * zw.imag * SB}
    for i, d, p0, sb, b in S.units:
        if b in ("CEW", "CEE"): ce[f"Q {b} unit Mvar"] = S.ch(i + ":QOUT", kk) * sb; ce[f"P {b} unit MW"] = S.ch(i + ":POUT", kk) * sb
    out["_ce"] = ce
    # lines: charging and series losses (Iberian lines only)
    qch = 0.0; qser = {"France path (CAT-FR, FR-N)": 0.0, "Iberian lines": 0.0}
    for _, ln in net.line.iterrows():
        a, b = net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]
        if a in OUT_B or b in OUT_B: continue
        zb = net.bus.vn_kv[ln.from_bus] ** 2 / SB; z = (ln.r_ohm_per_km + 1j * ln.x_ohm_per_km) * ln.length_km / ln.parallel / zb
        B2 = W * ln.c_nf_per_km * 1e-9 * ln.length_km * ln.parallel * zb / 2
        qch += B2 * (abs(Vm[a]) ** 2 + abs(Vm[b]) ** 2) * SB
        I = (Vm[a] - Vm[b]) / z; ql = abs(I) ** 2 * z.imag * SB; perline[ln["name"]] = ql
        qser["France path (CAT-FR, FR-N)" if ln["name"] in ("CAT-FR", "FR-N") else "Iberian lines"] += ql
    out["line charging"] = qch
    for kx, v in qser.items(): out["series I2X " + kx] = -v
    qtp = 0.0
    for _, tr in net.trafo.iterrows():                           # pump transformers (both ends recorded); unit trafos done above
        a, b = net.bus.name[tr.hv_bus], net.bus.name[tr.lv_bus]
        if b.endswith(" term") or b in OUT_B or a in OUT_B: continue
        I = (Vm[a] - Vm[b]) / (1j * tr.vk_percent / 100 * SB / tr.sn_mva); qtp += abs(I) ** 2 * tr.vk_percent / 100 * SB / tr.sn_mva * SB
    out["series I2X pump trafos"] = -qtp
    # shunts
    qs = {"Cint": 0.0, "Reac": 0.0, "Qdso": 0.0}
    for _, sh in net.shunt.iterrows():
        b = net.bus.name[sh.bus]
        if b in OUT_B: continue
        kx_ = sh["name"].split()[0]                               # S34 sec 154: Qdso leaves with LFDD as built (Main.f DSQa = -Qdso x M_ES / M_PT)
        m_ = (S.ch("M_PT", kk) if b.startswith("PT") else S.ch("M_ES", kk)) if kx_ == "Qdso" else 1.0
        qs[kx_] -= sh.q_mvar * sh.step * m_ * abs(Vm[b]) ** 2
    for kx, v in qs.items(): out["shunts " + kx] = v
    # loads (built law, slip_centre_op.state lf2 + mz)
    if not hasattr(S.state, "net_res"): S.state(VAR, kk=kk)
    ql = 0.0; pl = 0.0; ql_bus = {}
    for _, ld in net.load.iterrows():
        b = net.bus.name[ld.bus]
        if b in OUT_B: continue
        v = abs(Vm[b]); v0 = net.res_bus.vm_pu[ld.bus]; vf = min(1.5, max(0.5, v))
        if ld["name"].startswith("Load "):
            np_, nq_ = S.state.net_res.get(ld["name"].split()[-1], (0.0, 0.0))
            p, q = (ld.p_mw - np_) * (v / v0) ** 2 * (vf / v0) ** -1.2, (ld.q_mvar - nq_) * (v / v0) ** 2 * (vf / v0) ** 4
            ctry = "PT" if b.startswith("PT") else "ES"
            m = S.ch("M_PT", kk) if ctry == "PT" else S.ch("M_ES", kk) * S.ch("PVF_CAT" if b == "CAT" else "PVF_MAD", kk)
            p, q = p * m, q * m
        elif ld["name"] == "HVDC to FR": p, q = ld.p_mw * (S.ch("MHV", kk) if "MHV" in S.c else 1.0) * v ** 2 / vf ** 2, 0.0
        else: p, q = ld.p_mw * v ** 2, ld.q_mvar * v ** 2
        ql += q; pl += p; ql_bus[b] = ql_bus.get(b, 0.0) + q
    out["loads (V^6 law x MZ)"] = -ql; out["_Pload"] = pl
    out["mismatch"] = sum(v for kx, v in out.items() if not kx.startswith("_"))
    out["_V"] = {b: abs(Vm[b]) * VB for b in ("CAT", "CAT-S", "FR", "N", "ARA", "MAD", "CYL", "VAL", "WAN", "GRA", "PT-N")}
    out["_Vcar"] = abs(S.ph("CAR", x)) * VB if "CAR" in S.buses else np.nan
    out["_ang"] = np.degrees(np.angle(Vm["MAD"] / Vm["FR"]))
    out["_units"] = per_unit; out["_lines"] = perline; out["_qlbus"] = ql_bus
    return out

TA = A.at; KK = {x: int(np.searchsorted(S.r, x)) for x in T}
R = {x: balance(KK[x]) for x in T}
keys = [kx for kx in R[T[0]] if not kx.startswith("_") and kx != "mismatch"]
print(f"{A.run}: Iberian reactive balance, Mvar (+ = produced in Iberia), centred 3-cycle phasors, build {A.work}")
hdr = f"  {'r':40s}" + "".join(f"{x:9.2f}" for x in T)
print(hdr)
for b in ("MAD", "CAT", "N", "WAN", "FR"): print(f"  {'V ' + b + ' kV':40s}" + "".join(f"{R[x]['_V'][b]:9.1f}" for x in T))
print(f"  {'V Carmona (CAR) kV':40s}" + "".join(f"{R[x]['_Vcar']:9.1f}" for x in T))
print(f"  {'angle MAD - FR deg':40s}" + "".join(f"{R[x]['_ang']:9.1f}" for x in T))
print(f"  {'PFR MW (+ export)':40s}" + "".join(f"{R[x]['_PFR']:9.0f}" for x in T))
print(f"  {'RES P MW (all plants)':40s}" + "".join(f"{R[x]['_Pres']:9.0f}" for x in T))
print(f"  {'zone load P MW (law)':40s}" + "".join(f"{R[x]['_Pload']:9.0f}" for x in T))
for kx in keys: print(f"  {kx:40s}" + "".join(f"{R[x][kx]:9.0f}" for x in T))
print(f"  {'MISMATCH (sum)':40s}" + "".join(f"{R[x]['mismatch']:9.0f}" for x in T))
# S34 sec 154: network reactances at the island frequency (EMT PSCAD: wC, wL follow f; the phasor model above is at 50 Hz)
def fib(x):                                                      # mean Iberian unit speed (pu), SyncUnit Wspd of units with |P0| < 2000
    ks = [k for k in S.c if k.startswith("SyncUnit(") and k.endswith(":Wspd")]
    w = sorted(np.interp(x, S.r, S.c[k]) / (2 * np.pi * 50) for k in ks)   # rad/s -> pu
    ce = sorted(ks, key=lambda k: abs(np.interp(83.0, S.r, S.c[k]) / (2 * np.pi * 50) - 1.0))[:2]   # the two CE equivalents stay at ~50 Hz
    return float(np.mean([np.interp(x, S.r, S.c[k]) / (2 * np.pi * 50) for k in ks if k not in ce]))
def fcorr(x):
    kf = fib(x); o_ = R[x]; cap = o_["line charging"] + o_["shunts Cint"] + o_["shunts Qdso"]; ser = sum(v for k, v in o_.items() if k.startswith("series I2X") or k == "unit trafo I2X")
    return kf, (kf - 1) * cap + (1 / kf - 1) * o_["shunts Reac"] + (kf - 1) * ser
print(f"  {'Iberian unit speed pu':40s}" + "".join(f"{fcorr(x)[0]:9.4f}" for x in T))
print(f"  {'f-correction of network Q':40s}" + "".join(f"{fcorr(x)[1]:9.0f}" for x in T))
print(f"  {'MISMATCH at island f':40s}" + "".join(f"{R[x]['mismatch'] + fcorr(x)[1]:9.0f}" for x in T))
for kx in R[T[0]]["_ce"]: print(f"  {'CE side: ' + kx:40s}" + "".join(f"{R[x]['_ce'][kx]:9.0f}" for x in T))
x0 = A.ref
print(f"\n  change from r {x0:g} (Mvar; + = more Q available to Iberia):")
for kx in keys: print(f"  {kx:40s}" + "".join(f"{R[x][kx] - R[x0][kx]:9.0f}" for x in T))
if not A.quiet:
    print("\n  largest series-loss lines (Mvar absorbed):")
    top = sorted(R[T[-1]]["_lines"], key=lambda n: -max(R[x]["_lines"][n] for x in T))[:10]
    for n in top: print(f"  {n:40s}" + "".join(f"{R[x]['_lines'][n]:9.0f}" for x in T))
    print("\n  units Q (Mvar, terminal):")
    for u in R[x0]["_units"]: print(f"  {u:40s}" + "".join(f"{R[x]['_units'].get(u, 0.0):9.0f}" for x in T))
    print("\n  sync units: VREFO / EFD0ch (excitation signals, pu):")
    for i, d, p0, sb, b in S.units:
        if d == "SyncUnit" and b not in ("CEW", "CEE", "Morocco term") and (i + ":VREFO") in S.c:
            print(f"  {f'{b[:14]}({p0:g})':40s}" + "".join(f"{S.ch(i + ':VREFO', KK[x]):9.3f}" for x in T) + "   EFD0ch " + " ".join(f"{S.ch(i + ':EFD0ch', KK[x]):.3f}" for x in T))
    print("\n  zone load Q by bus (Mvar absorbed):")
    for b in R[x0]["_qlbus"]: print(f"  {b:40s}" + "".join(f"{R[x]['_qlbus'].get(b, 0.0):9.0f}" for x in T))

# ---------------- Part B: network solve, groups set back to r --ref
S.A.xd = A.xd
def solve(kk, var=None, vload=None):
    S.k = kk; var = dict(VAR, **(var or {})); st = S.state(var, kk=kk, vload=vload); return st
SEL = ("MAD", "CAT", "N", "WAN", "VAL", "FR")
def vsel(Ya, idx, inj): V = np.linalg.solve(Ya, inj); return {b: abs(V[idx(b)]) * VB for b in SEL}, V
st0 = solve(KK[x0]); src0 = {b: (E, y) for b, E, y in st0[8]}; rs0 = st0[10]
CATU = ("G2 Cat nuclear A term", "G3 Cat nuclear B term")
print(f"\nPart B: 400 kV voltages (kV) from the network solve (EMFs behind xd {A.xd:g}); groups set back to r {x0:g}")
print(f"  {'case':44s}" + "".join(f"{b:>7s}" for b in SEL))
LB = {}
for x in T:
    if x <= x0: continue
    net, BI, Ya, idx, ice, iib, ires, Vm, src1, nres, rs1 = solve(KK[x])
    ib = lambda SS: sum(y * E for b, E, y in SS if b not in ("CEW", "CEE", "Morocco term") and b not in CATU)
    th = np.exp(1j * np.angle(ib(src1) / ib(st0[8])))
    def inj(srcs, rss):
        v = np.zeros(len(Ya), complex)
        for b, E, y in srcs: v[idx(b)] += y * E
        for b, I in rss: v[idx(b)] += I
        return v
    base, Vb = vsel(Ya, idx, inj(src1, rs1)); LB[x] = {}
    E0 = {}
    for b_, E_, y_ in st0[8]: E0.setdefault(b_, []).append(abs(E_))
    E1 = {}
    for b_, E_, y_ in src1: E1.setdefault(b_, []).append(abs(E_))
    print("  EMF |E| pu (r ref -> r " + f"{x:g}" + "): " + ", ".join(f"{b_[:10]} {sum(E0[b_]) / len(E0[b_]):.2f}->{sum(E1[b_]) / len(E1[b_]):.2f}" for b_ in E1 if b_ in E0))
    print(f"  r {x:g}")
    print(f"  {'recorded':44s}" + "".join(f"{abs(Vm[b]) * VB:7.0f}" for b in SEL))
    print(f"  {'solved (check)':44s}" + "".join(f"{base[b]:7.0f}" for b in SEL)); LB[x]["base"] = base
    cases = {
        "CE EMFs at r ref angle vs Iberia (no slip growth)": ([(b, src0[b][0] * th, y) if b in ("CEW", "CEE") and b in src0 else (b, E, y) for b, E, y in src1], rs1),
        "Iberian unit |E| as r ref": ([(b, abs(src0[b][0]) * np.exp(1j * np.angle(E)), y) if b not in ("CEW", "CEE") and b in src0 else (b, E, y) for b, E, y in src1], rs1),
        "RES currents as r ref (turned)": (src1, [(b, I * th) for b, I in rs0]),
        "CE |E| x 1.05 (French side voltage up)": ([(b, E * 1.05, y) if b in ("CEW", "CEE") else (b, E, y) for b, E, y in src1], rs1),
        "CE |E| x 1.10": ([(b, E * 1.10, y) if b in ("CEW", "CEE") else (b, E, y) for b, E, y in src1], rs1),
        "sync G1-G8 |E| as r ref": ([(b, abs(src0[b][0]) * np.exp(1j * np.angle(E)), y) if b.endswith(" term") and b != "Morocco term" and b in src0 else (b, E, y) for b, E, y in src1], rs1),
        "embedded E1-E3 |E| as r ref": ([(b, abs(src0[b][0]) * np.exp(1j * np.angle(E)), y) if not b.endswith(" term") and not b.startswith("PS-") and b not in ("CEW", "CEE") and b in src0 else (b, E, y) for b, E, y in src1], rs1),
        "pump motors |E| as r ref": ([(b, abs(src0[b][0]) * np.exp(1j * np.angle(E)), y) if b.startswith("PS-") and b in src0 else (b, E, y) for b, E, y in src1], rs1),
    }
    for nm, (ss, rr) in cases.items():
        v, _ = vsel(Ya, idx, inj(ss, rr)); LB[x][nm] = v; print(f"  {nm:44s}" + "".join(f"{v[b]:7.0f}" for b in SEL))
    # load admittances evaluated at the r ref voltages (law and V of r ref, shedding factors of r x; same sources / network)
    YaL = solve(KK[x], vload={b: st0[7][b] for b in st0[7]})[2]
    v, _ = vsel(YaL, idx, inj(src1, rs1)); LB[x]["loads at r ref V"] = v
    print(f"  {'load admittances at r ref V (law)':44s}" + "".join(f"{v[b]:7.0f}" for b in SEL))
    # capacitive Mvar (at 1 pu) spread over the Spanish zone-load buses that holds MAD at its r ref voltage
    lbus = {}
    for _, ld in net.load.iterrows():
        b = net.bus.name[ld.bus]
        if ld["name"].startswith("Load ") and not b.startswith(("PT", "MA")): lbus[b] = lbus.get(b, 0.0) + ld.p_mw
    tot = sum(lbus.values()); target = abs(st0[7]["MAD"]) * VB
    def vmad(q):
        Y2 = Ya.copy()
        for b, p in lbus.items(): Y2[idx(b), idx(b)] += 1j * q * p / tot / SB
        return vsel(Y2, idx, inj(src1, rs1))[0]
    lo, hi = 0.0, 40000.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if vmad(mid)["MAD"] < target: lo = mid
        else: hi = mid
    v = vmad(lo); LB[x]["qneed"] = lo
    print(f"  {'+ ' + f'{lo:.0f} Mvar cap. (Spanish loads) -> MAD ' + f'{target:.0f}':44s}" + "".join(f"{v[b]:7.0f}" for b in SEL))
    for bq in ("FR", "CAT", "MAD"):                              # a concentrated capacitive source (Mvar at 1 pu) at one bus
        row = []
        for q in (1000.0, 3000.0):
            Y2 = Ya.copy(); Y2[idx(bq), idx(bq)] += 1j * q / SB; v = vsel(Y2, idx, inj(src1, rs1))[0]; row.append(v)
        for q, v in zip((1000, 3000), row): print(f"  {f'+ {q} Mvar cap. at {bq} only':44s}" + "".join(f"{v[b]:7.0f}" for b in SEL))

if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from legacy_out import load as _ld
    xs = np.arange(T[0], T[-1] + 1e-9, 0.05); KX = [int(np.searchsorted(S.r, x)) for x in xs]
    RR = [balance(k_) for k_ in KX]
    groups = {"France import (-QFR)": ["import FR (-QFR)"], "series I2X France path": ["series I2X France path (CAT-FR, FR-N)"],
              "series I2X Iberian lines + trafos": ["series I2X Iberian lines", "series I2X pump trafos", "unit trafo I2X"],
              "line charging + shunts": ["line charging", "shunts Cint", "shunts Reac", "shunts Qdso"],
              "loads": ["loads (V^6 law x MZ)"], "units (sync + emb + pumps)": ["units sync (G1-G8)", "units embedded (E1-E3)", "pumps (motor Q)"],
              "RES": ["RES running", "RES tripped (filter residue)"], "Morocco": ["import MA"]}
    fig, ax = plt.subplots(3, 1, figsize=(10, 10), sharex=True)
    for nm, ks in groups.items(): ax[0].plot(xs, [sum(q[k_] for k_ in ks) for q in RR], label=nm)
    ax[0].plot(xs, [q["mismatch"] for q in RR], "k:", label="mismatch"); ax[0].axhline(0, color="grey", lw=0.5)
    ax[0].set_ylabel("Mvar (+ = produced)"); ax[0].legend(fontsize=7, ncol=3); ax[0].set_title(f"{A.run}: Iberian reactive balance")
    for b in ("MAD", "CAT", "N", "WAN"): ax[1].plot(xs, [q["_V"][b] for q in RR], label=f"model {b}")
    ax[1].plot(xs, [q["_Vcar"] for q in RR], label="model Carmona (CAR)")
    try:
        import csv
        rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig4-90.csv"), encoding="utf-8")))
        tt = np.array([float(r_["t_sim_s"]) for r_ in rows]); vv = np.array([float(r_["V_pmu_pu"]) if r_["V_pmu_pu"] else np.nan for r_ in rows]) * 400
        m = (tt >= xs[0]) & (tt <= xs[-1]); ax[1].plot(tt[m], vv[m], "k-", lw=2, label="report La Cereal PMU")
        sys.path.insert(0, os.path.join(HERE, "..", "rms")); import carmona_ref as CR
        tc, vc = CR.fig37b(); m = (tc >= xs[0]) & (tc <= xs[-1]); ax[1].plot(tc[m], vc[m], "k--", lw=2, label="report Carmona Fig 3-7b")
    except Exception as e: print("reference curves:", e)
    ax[1].set_ylabel("kV"); ax[1].legend(fontsize=7, ncol=3)
    ax[2].plot(xs, [-q["_PFR"] for q in RR], label="France import P (MW)"); ax[2].plot(xs, [q["_ang"] * 10 for q in RR], label="angle MAD-FR x10 (deg)")
    ax[2].plot(xs, [-(q["series I2X France path (CAT-FR, FR-N)"]) for q in RR], label="I2X France path (Mvar)")
    ax[2].plot(xs, [-(q["series I2X Iberian lines"]) for q in RR], label="I2X Iberian lines (Mvar)")
    ax[2].axhline(0, color="grey", lw=0.5); ax[2].legend(fontsize=7, ncol=2); ax[2].set_xlabel("r (s after 12:32:00)")
    fig.tight_layout(); fig.savefig(A.fig, dpi=120); print("figure", A.fig)
