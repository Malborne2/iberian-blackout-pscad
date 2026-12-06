r"""Whole-network dynamic model of stage C (S31 sec 121): fullnet_swing.py (sec 118) with the frequency- and voltage-driven parts
modelled instead of replayed, so a different cascade (stage values, relay retiming) can be predicted offline.

usage: python iberia_eq\pscad\fullnet_dyn.py <base run> --work <its build folder> [--from 76.1] [--to 81.4]
              [--spec FILE --name VARIANT [--pre-from v18]] [--cmp <PSCAD run>] [--var "name:key=val,.." ...]
Modelled (settings read from the base build's Main.f; --spec / --name applies a make_stagec variant's aggregate stage values):
- SyncUnit / PumpUnit: classical swing as fullnet_swing (EMF magnitude replayed, xd 0.6, start residual bias); governor
  DPGOV = lag(Kgov (1 - w), Tgov) limited [-0.3, GovLim] in place of the recorded one: Pm = (TMECH - DPGOV_rec + DPGOV) w.
- Pump motors M1-M7: under-frequency trip on their bus frequency (49.5 / 49.5 / 49.8 / 49.7 / 49.6 / 49.5 / 49.3 Hz, 0.15 s,
  build_v2.py); a pump the record has tripped but the model has not keeps its last EMF and torque.
- LFDD: Spain on f(MAD), Portugal on f(PT_N), stages and shares as build_v2.py; Morocco tie: f(MA) < 49.4 Hz for 0.05 s.
  Bus frequency: model voltage angle, 20 ms filter (freq-meas Ts 0.02).
- RES_Plant: VDF(model) = VDF(record) x |V model| / |V record| at the plant bus; stage 1 on VMF (lag Trel), stages 2 / 3 on VDF,
  on-delay Tt (reset below the threshold), latched; stage 1 (or a forced trip) takes the whole plant; online share
  m = Share1 (1 - T1) + Share2 (1 - T2) + Share3 (1 - T3). Current = the recorded untripped current x m x |V rec| / |V model|
  (constant P), |I| <= Imax.
Options (--var): relrep (1: named relays R2-R11 trip at their report times: threshold = their model VMF at that time, Table 3-3)
Metrics: Iberian machine median speed through 49.5 / 49 / 48 Hz, CE vs Iberia rotor angle (CEW vs G1) through 180 deg,
G2 / G3 rotor angle vs G1 (> 180 deg = Catalonia slips), RES / pump / Morocco / LFDD event times; --cmp: the same from a PSCAD run.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", help="build folder (default <PSCAD work root>/<run without its stage suffix>)")
ap.add_argument("--from", dest="x0", type=float, default=76.1); ap.add_argument("--to", type=float, default=81.4)
ap.add_argument("--spec"); ap.add_argument("--name"); ap.add_argument("--pre-from", default="v18"); ap.add_argument("--cmp")
ap.add_argument("--var", nargs="*", default=[]); ap.add_argument("--events", action="store_true"); ap.add_argument("--vtrace", action="store_true"); A = ap.parse_args()
if not A.work:                                                   # sec 124: default build folder under the work root
    from legacy_out import WORK as _W; A.work = os.path.join(_W, re.sub(r"(c|c1|c2)$", "", A.run))
sys.argv = [sys.argv[0], A.run, "--work", A.work, "--at", str(A.x0), "--xd", "0.6"]
import slip_centre_op as S
from legacy_out import load
S.RESMAP_CALLS = True; RM = S.resmap(); S.centre_phasors(A.x0, A.to)
W0 = 2 * np.pi * 50; SB, VB = S.SB, S.VB; r, c = S.r, S.c
bf = os.path.join(A.work, "v2.gf81_x86"); fsrc = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
UP_ = {}
for (d, a), i in zip(re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((.*?)\)\s*\n", fsrc, flags=re.S), S.order):
    v = [x.strip() for x in a.split(",")]; o = 0 if d == "SyncUnit" else 1
    UP_[i] = dict(H=float(v[o + 4]), Sb=float(v[o]), Kgov=float(v[o + 12]), Tgov=float(v[o + 13]), GovLim=float(v[o + 14]))
RPAR = {}
cl = [[x.strip() for x in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fsrc, flags=re.S)]
for (i, nm, bus, Sb), v in zip(RM, cl):
    f = lambda j: float(v[j])
    RPAR[i] = dict(Vt=[f(14), f(16), f(18)], Tt=[f(15), f(17), f(19)], Nsub=f(20), Sh=[f(21), f(22), f(23)], Imax=f(12), Trel=f(28), nm=nm, bus=bus, Sb=Sb)
import copy; PAR0 = copy.deepcopy(RPAR)
if A.spec:                                                       # make_stagec variant: aggregate stage values (sec 116 form)
    blog = open(os.path.join(HERE, f"build_{A.pre_from}.log"), encoding="utf-8", errors="replace").read()
    PRE = {float(m.group(1)): float(m.group(3)) for m in re.finditer(r"aggregate Sbase ([\d.]+) at (\S+): pre ([\d.]+)", blog)}
    kv = [l.split("|", 1)[1] for l in open(A.spec, encoding="utf-8") if "|" in l and not l.startswith("#") and l.split("|")[0].strip() == A.name][0]
    P = dict(x.split("=", 1) for x in kv.split())
    d1, s1, t1 = (float(x) for x in P["agg1"].split(":")); d2, s2, t2 = (float(x) for x in P["agg2"].split(":")); d3, t3 = (float(x) for x in P["agg3"].split(":"))
    for i, p in RPAR.items():
        pre = next((pv for sb, pv in PRE.items() if abs(sb - p["Sb"]) < 0.05), None)
        if pre is not None:
            p.update(Vt=[(pre + d1) / 400, (pre + d2) / 400, (pre + d3) / 400], Tt=[t1, t2, t3], Sh=[s1, s2, max(0.0, 1 - s1 - s2)], Nsub=3.0)
    print(f"spec {A.name}: {kv.strip()} applied to {sum(1 for p in RPAR.values() if p['Nsub'] > 1)} aggregates")
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.820, "R4_Badajoz5b1": 77.520, "R7_BadajozTS3": 78.360, "R5_Segovia": 77.940,
        "R8_Caceres": 78.410, "R6_Sevilla": 77.780, "R11_Cuenca": 78.951, "R10_Malaga": 78.846, "R9_Cadiz": 78.680}   # Table 3-3
PUMPTHR = {-1049.0: 49.5, -1017.0: 49.5, -381.0: 49.8, -450.0: 49.7, -438.0: 49.6, -470.0: 49.5, -359.0: 49.3}
LFES = [(49.0, 0.040), (48.8, 0.056), (48.6, 0.053), (48.4, 0.051), (48.2, 0.044), (48.0, 0.043), (49.3, 588.0 / 25240.0)]
LFPT = [(49.0, 315 / 5865.), (48.8, 293 / 5865.), (48.6, 315 / 5865.), (48.4, 323 / 5865.), (48.2, 282 / 5865.), (48.0, 427 / 5865.),
        (49.2, 218 / 5865.), (49.8, -321 / 5865.), (49.5, -575 / 5865.)]
VTR = ("WAN", "SCE", "BAD", "CAC", "GRA", "VAL", "MAD", "CAT")
UB = {i: b for i, d, p0, sb, b in S.units}; UP = {i: p0 for i, d, p0, sb, b in S.units}; UD = {i: d for i, d, p0, sb, b in S.units}
G2 = next(i for i, b in UB.items() if b == "G2 Cat nuclear A term"); G3 = next(i for i, b in UB.items() if b == "G3 Cat nuclear B term")
G1 = next(i for i, b in UB.items() if b == "G1 Almaraz II term"); CEW = next(i for i, b in UB.items() if b == "CEW")
IBU = [i for i, b in UB.items() if b not in ("G2 Cat nuclear A term", "G3 Cat nuclear B term", "CAT", "CEW", "CEE", "Morocco term") and UD[i] == "SyncUnit"]
k0, k1 = int(np.searchsorted(r, A.x0)), int(np.searchsorted(r, A.to)); k76 = int(np.searchsorted(r, 76.0))
PBUS = lambda b: S.NB.get(b, b.replace("-", "_"))

def rec_m(i, kk): return max(0.0, S.ch(i + ":STGSH", kk)) * (1.0 - min(1.0, S.ch(i + ":TRIP", kk)))
def init_flags(i, p):                                            # tripped stages at the start, from the record (own build values)
    T1 = S.ch(i + ":TRIP", k0) > 0.5; m = S.ch(i + ":STGSH", k0)
    best = min(((t2, t3) for t2 in (0, 1) for t3 in (0, 1)), key=lambda q: abs(p["Sh"][0] * (1 - T1) + p["Sh"][1] * (1 - q[0]) + p["Sh"][2] * (1 - q[1]) - m))
    return [bool(T1), bool(best[0]), bool(best[1])]
for (i, nm, bus, Sb), v in zip(RM, cl): RPAR[i]["Sh0"] = [float(v[21]), float(v[22]), float(v[23])]   # the record's own shares

class Relay:
    """On-delay under/over threshold relay, latched (stage logic of build_v2 ufstage / RES_Plant XONDLAY + latch)."""
    def __init__(s, dl): s.dl, s.t, s.on = dl, 0.0, False
    def step(s, cond, dt):
        if not s.on: s.t = s.t + dt if cond else 0.0; s.on = s.t >= s.dl
        return s.on

def sim(var, base=None):
    """base None: replay run (RES, governors, breakers, LFDD as recorded) that stores the model's own V / f / speeds.
    base given: delta mode (sec 121): every relay sees the recorded signal + (this run - base run) model deviation; RES inject
    the recorded current + (m_model - m_ref) x the untripped current, m_ref = the same logic on the recorded signal with the
    run's own settings; breakers / LFDD differ from the record only where the model decision differs from the reference one."""
    var = dict(var, mz=1.0, lf2=1.0); S.k = k0; S.A.xd = 0.6; rep = base is None
    Bc = S.build(var); S.k = int(np.searchsorted(r, 81.0)); Bo = S.build(dict(var)) if c["BRKMA"][S.k] > 0.5 else None; S.k = k0
    if Bo is None: sys.exit("base run never opens the Morocco tie before r 81")
    th, w, dpm, ddp, last = {}, {}, {}, {}, {}; fb, ab = {}, {}; iunt = {}; ev = []; out = []; vmod = None
    rl = {}; vmfm, vmfr = {}, {}; rec = {"V": [], "f": [], "pe": []}
    for i, p in RPAR.items():                                    # model relays (variant settings) and reference relays (own settings)
        own = PAR0[i]
        rl[i] = ([Relay(p["Tt"][s_]) for s_ in range(3)], [Relay(own["Tt"][s_]) for s_ in range(3)])
        f0 = init_flags(i, own)
        for s_ in range(3):
            for R in rl[i]: R[s_].on = f0[s_]
        vmfm[i] = vmfr[i] = c[i + ":VDF"][k76]
    vt1 = {}
    if var.get("relrep"):
        for i, p in RPAR.items():
            if p["nm"] in REPT and p["Nsub"] < 1.5:
                kr = int(np.searchsorted(r, REPT[p["nm"]])); vf = c[i + ":VDF"]; vt1[i] = float(np.mean(vf[kr - 60:kr])) - 1e-4
    for i, p in RPAR.items():                                    # pre-run every relay on the record from the stage-C restart (r 76)
        own = PAR0[i]
        for R in rl[i]:
            for R_ in R: R_.on, R_.t = False, 0.0
        for kk in range(k76, k0):
            vd = c[i + ":VDF"][kk]; dtp = r[kk + 1] - r[kk]
            vmfm[i] += (vd - vmfm[i]) * dtp / max(p["Trel"], dtp); vmfr[i] += (vd - vmfr[i]) * dtp / max(own["Trel"], dtp)
            for R, P_, vm_, v1 in ((rl[i][0], p, vmfm[i], vt1.get(i, p["Vt"][0])), (rl[i][1], own, vmfr[i], own["Vt"][0])):
                R[0].step(vm_ > v1, dtp)
                if P_["Nsub"] > 1.5: R[1].step(vd > P_["Vt"][1], dtp); R[2].step(vd > P_["Vt"][2], dtp)
    if False and var.get("relrep"):                                        # named relays at their report times (Table 3-3)
        for i, p in RPAR.items():
            if p["nm"] in REPT and p["Nsub"] < 1.5:
                kr = int(np.searchsorted(r, REPT[p["nm"]])); vt1[i] = np.mean([S.ch(i + ":VD", kr - q) for q in range(0, 50, 5)]) - 1e-4
    UFB = ("MAD", "PT-N", "MA", "PS-CYL", "PS-ARA", "PS-PT")
    pm_r = {i: (Relay(0.15), Relay(0.15)) for i in UB if UD[i] == "PumpUnit"}
    les = [(Relay(0.15), Relay(0.15)) for _ in LFES]; lpt = [(Relay(0.15), Relay(0.15)) for _ in LFPT]; mar = (Relay(0.05), Relay(0.05))
    for kk in range(k0, k1):
        x = r[kk]; dt = r[kk + 1] - r[kk]; j = kk - k0
        frec = {nm: np.interp(x, S.Q[PBUS(nm)]["t"] - S.A.t0 - S.TSHIFT, S.Q[PBUS(nm)]["f"]) for nm in UFB}
        df = {nm: (fb[nm] - base["f"][j - 1][nm]) if (not rep and nm in fb and j > 0) else 0.0 for nm in UFB}
        # LFDD: record value + (model stages - reference stages)
        dm_es = sum(fr * (int(R[0].step(frec["MAD"] + df["MAD"] < thr, dt)) - int(R[1].step(frec["MAD"] < thr, dt))) for (thr, fr), R in zip(LFES, les))
        dm_pt = sum(fr * (int(R[0].step(frec["PT-N"] + df["PT-N"] < thr, dt)) - int(R[1].step(frec["PT-N"] < thr, dt))) for (thr, fr), R in zip(LFPT, lpt))
        var["_mes"], var["_mpt"] = S.ch("M_ES", kk) - dm_es, S.ch("M_PT", kk) - dm_pt
        mo, mref = mar[0].step(frec["MA"] + df["MA"] < 49.4, dt), mar[1].step(frec["MA"] < 49.4, dt)
        ma_open = (c["BRKMA"][kk] > 0.5) if mo == mref else mo
        net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, rsrc = S.state(var, Bo if ma_open else Bc, kk, vload=vmod); ids = list(S.state.ids)
        inj = np.zeros(len(Ya), complex); ys = {}
        for (b, E, y), i in zip(src, ids):
            if i not in th: th[i] = 0.0; w[i] = 0.0; ddp[i] = 0.0   # th / w: deviations from the recorded angle / speed
            if UD[i] == "PumpUnit":
                on_rec = abs(S.ch(i + ":POUT", kk)) > 0.02
                if on_rec: last[i] = (abs(E), S.ch(i + ":TMECH", kk))
                tm_, tr_ = pm_r[i][0].on, pm_r[i][1].on
                if tm_ and not tr_: Ya[idx(b), idx(b)] -= y; continue   # the model trips it earlier than the record
                if (not tm_) and (not on_rec) and i in last: E = last[i][0]   # the record tripped it, the model not yet
            ys[i] = (b, y, E * np.exp(1j * th[i])); inj[idx(b)] += y * ys[i][2]   # recorded EMF turned by the deviation
        for (ri, rnm, rb, rS), (b, I) in zip(RM, rsrc):
            p, own = RPAR[ri], PAR0[ri]; vr = abs(Vm[b])
            Irot = I * (np.exp(1j * (np.angle(vmod[b]) - np.angle(Vm[b]))) if vmod else 1.0)
            mr = rec_m(ri, kk)
            if mr > 0.05: iunt[ri] = Irot / mr
            elif ri in iunt: iunt[ri] = abs(iunt[ri]) * np.exp(1j * np.angle(vmod[b] if vmod else Vm[b]) + 1j * np.angle(iunt[ri] / (vmod[b] if vmod else Vm[b])))
            vd = c[ri + ":VDF"][kk]; dv = (abs(vmod[b]) - base["V"][j - 1][b]) if (not rep and vmod and j > 0) else 0.0   # both previous step
            vmfm[ri] += (vd + dv - vmfm[ri]) * dt / max(p["Trel"], dt); vmfr[ri] += (vd - vmfr[ri]) * dt / max(own["Trel"], dt)
            mm = []
            for R, P_, vm_, vd_, v1 in ((rl[ri][0], p, vmfm[ri], vd + dv, vt1.get(ri, p["Vt"][0])), (rl[ri][1], own, vmfr[ri], vd, own["Vt"][0])):
                was = [R_.on for R_ in R]
                R[0].step(vm_ > v1, dt)
                if P_["Nsub"] > 1.5: R[1].step(vd_ > P_["Vt"][1], dt); R[2].step(vd_ > P_["Vt"][2], dt)
                if R is rl[ri][0]:
                    for s_ in range(3):
                        if R[s_].on and not was[s_]: ev.append((x, f"{rnm} stage {s_ + 1}"))
                T1, T2, T3 = (R_.on for R_ in R)
                mm.append(0.0 if T1 else (1.0 if P_["Nsub"] < 1.5 else P_["Sh"][0] + P_["Sh"][1] * (1 - T2) + P_["Sh"][2] * (1 - T3)))
            dmr = 0.0 if rep else mm[0] - mm[1]
            inj[idx(b)] += Irot + (dmr * iunt[ri] if (dmr and ri in iunt) else 0.0)
        V = np.linalg.solve(Ya, inj); vmod = {nm: V[idx(nm)] for nm in BI}
        for nm in UFB:                                           # model bus frequencies, 20 ms filter
            a_ = np.angle(vmod[nm])
            fb[nm] = fb[nm] + (50 + np.angle(np.exp(1j * (a_ - ab[nm]))) / (2 * np.pi * dt) - fb[nm]) * dt / 0.02 if nm in ab else frec[nm]
            ab[nm] = a_
        for i in pm_r:
            if i in ys or i in last:
                thr = PUMPTHR.get(UP[i], 49.5); was = pm_r[i][0].on
                pm_r[i][0].step(frec[UB[i]] + df[UB[i]] < thr, dt); pm_r[i][1].step(frec[UB[i]] < thr, dt)
                if pm_r[i][0].on and not was: ev.append((x, f"pump {UB[i]} {UP[i]:g} trips"))
        if mo and not getattr(sim, "_mo", False): ev.append((x, "Morocco tie opens (model)"))
        sim._mo = mo
        pe = {}
        for i, (b, y, E) in ys.items():                          # deviation swing: d(dw)/dt = (dPm - (Pe - Pe_base)) / 2H
            pu = UP_[i]; pe[i] = (E * np.conj(y * (E - V[idx(b)]))).real * SB / pu["Sb"]
            if rep: continue
            wr = c[i + ":Wspd"][kk] / W0
            dpm_ = 0.0
            if UD[i] == "PumpUnit" and abs(S.ch(i + ":POUT", kk)) <= 0.02 and i in last: dpm_ = last[i][1] - S.ch(i + ":TMECH", kk)
            ddp[i] += dt * (-pu["Kgov"] * w[i] - ddp[i]) / max(pu["Tgov"], 1e-3)
            dP = (dpm_ + ddp[i]) * (wr + w[i]) - (pe[i] - base["pe"][j].get(i, pe[i]))
            if os.environ.get("FDBG") and abs(pe[i] - base["pe"][j].get(i, pe[i])) > 1e-4 and not getattr(sim, "_dbg", False):
                sim._dbg = True; print(f"DBG first Pe difference r {x:.4f} unit {UB[i]}: {pe[i]:.5f} vs base {base['pe'][j].get(i):.5f}; dmr / pumps / MA",
                                       ma_open, [(UB[k], pm_r[k][0].on, pm_r[k][1].on) for k in pm_r])
            w[i] += dt * dP / (2 * pu["H"]); th[i] += W0 * w[i] * dt
        if rep:
            rec["V"].append({nm: abs(vmod[nm]) for nm in BI}); rec["f"].append(dict(fb)); rec["pe"].append(pe)
        out.append((x, {i: c[i + ":Wspd"][kk] / W0 + w.get(i, 0.0) for i in ys}, {i: th[i] + np.angle(ys[i][2] * np.exp(-1j * th[i])) for i in ys},
                    {nm: abs(vmod[nm]) * VB for nm in VTR}))
    sim._mo = False
    return out, ev, rec

def metrics(T, sp, ang):
    """sp / ang: dict unit -> arrays (Hz, rad). Returns f crossings, CE slip time, G2 / G3 max angle vs G1."""
    fib = np.nanmedian(np.array([sp[i] for i in IBU if i in sp]), axis=0)
    cr = [next((T[j] for j in range(len(T)) if fib[j] < lv), None) for lv in (49.5, 49.0, 48.0)]
    a = lambda i: np.degrees(np.unwrap(ang[i] - ang[G1])) - np.degrees(np.unwrap(ang[i] - ang[G1]))[0]
    ce = a(CEW); tce = next((T[j] for j in range(len(T)) if ce[j] > 180), None)
    return cr, tce, np.nanmax(np.abs(a(G2))), np.nanmax(np.abs(a(G3)))
def fmt(cr, tce, a2, a3):
    s = lambda v: f"{v:6.2f}" if v else "   -  "
    return f"f<49.5/49/48 {s(cr[0])} {s(cr[1])} {s(cr[2])} | CE slip {s(tce)} | G2/G3 max {a2:5.0f}/{a3:5.0f} deg -> {'IN STEP' if max(a2, a3) < 180 else 'SLIP'}"
def rec_metrics(run):                                            # the same metrics from a PSCAD record (units matched by Sbase / P0 at r 76)
    t, cc = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); rr = t - 12; m = (rr >= A.x0) & (rr <= A.to)
    W = {}
    for u in sorted({k.split(':')[0] for k in cc if k.endswith(':Wspd') and k.startswith('SyncUnit')}):
        p = np.mean(cc[u + ':POUT'][(rr > 76.1) & (rr < 76.6)])
        for i in UB:
            if UD[i] == "SyncUnit" and abs(p - np.mean(c[i + ':POUT'][(r > 76.1) & (r < 76.6)])) < 0.004 and i not in W: W[i] = cc[u + ':Wspd']; break
    T = rr[m]; sp = {i: W[i][m] / (2 * np.pi) for i in W}; ang = {i: np.cumsum(W[i][m] - W0) * (rr[1] - rr[0]) for i in W}
    return metrics(T, sp, ang)

print(f"base record {A.run}" + (f", stage values {A.name}" if A.spec else "") + f", r {A.x0}-{A.to}")
print(f"  PSCAD {A.run:16s}: {fmt(*rec_metrics(A.run))}")
if A.cmp: print(f"  PSCAD {A.cmp:16s}: {fmt(*rec_metrics(A.cmp))}")
print("  replay base run ...", flush=True)
_, _, BASE = sim({})
for nm, var in [("model", {})] + [(v.split(":")[0], {kk: float(s) for kk, s in (x.split("=") for x in v.split(":")[1].split(","))}) for v in A.var]:
    out, ev, _ = sim(var, BASE); T = np.array([o[0] for o in out])
    sp = {i: np.array([o[1].get(i, np.nan) for o in out]) * 50 for i in UB}; ang = {i: np.array([o[2].get(i, np.nan) for o in out]) for i in UB}
    print(f"  {nm:22s}: {fmt(*metrics(T, sp, ang))}")
    if A.vtrace:
        for x in np.arange(A.x0 + 0.4, A.to, 0.5):
            j = min(int(np.searchsorted(T, x)), len(T) - 1)
            print(f"     r {x:5.2f} f Iberia model/rec {np.nanmedian([sp[i][j] for i in IBU]):.3f}/{np.nanmedian([np.interp(x, r, c[i + ':Wspd']) / (2 * np.pi) for i in IBU]):.3f}"
                  f" G2 {sp[G2][j]:.2f}/{np.interp(x, r, c[G2 + ':Wspd']) / (2 * np.pi):.2f} | kV CAT {out[j][3]['CAT']:.0f}/{np.interp(x, S.Q['CAT']['t'] - S.A.t0 - S.TSHIFT, S.Q['CAT']['V']):.0f}")
    if A.events: print("     events: " + "; ".join(f"{x:.2f} {e}" for x, e in ev))
