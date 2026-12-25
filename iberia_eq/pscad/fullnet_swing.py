r"""Whole-network driven swing model of the Iberia - CE slip (S31 sec 118): every synchronous machine swings, so Iberia's own
motion answers a lever (catalonia_swing.py, sec 115, replays it). Seconds per variant, no PSCAD run.

usage: python iberia_eq\pscad\fullnet_swing.py <run> --work <build folder> [--from 79.6] [--to 81.3] [--var "name:key=val,.." ...]
  keys: catfr / ccs / aracs / csval / arac / nfr / cew  line X scale (slip_centre_op.build); lx.<line>=s any line by name (S34c sec 58)
        hvdc (1: HVDC as VSC constant P, current-limited, [FR] p.136), hvq (capacitive current [Mvar at 1 pu] of AC voltage support
        at the Spanish end, 405 kV set-point, full at 5 % below; a current injection, not a shunt)
        frsplit (x: French hub split into Baixas / Argia, each to CE through x 16 ohm; frl: Baixas-Argia ohm), vic (f: Vic border
        node at fraction f of CAT-FR from CAT, the HVDC load moved there)                        (slip_centre_op.build, sec 122)
        ldz (1: loads constant Z), qcat (Mvar shunt at CAT)            (slip_centre_op.state)
        nli (MW: net load increase on the Spanish loads, pro rata, constant P, ramped over r nl0 77 .. nl1 79.6: embedded
        generation tripping, [FR] Fig 3-7a 'generation loss + net load increase'; S32 sec 23)  (slip_centre_op.state)
        pa (Spanish load P exponent, built 0.8), vfmin (its low-voltage clamp, built 0.5), lcat (1: only CAT / CAT-S)
        hc / ec  H / EMF scale of the Catalan units (G2, G3, E3-CAT); hib  H scale of all other Iberian units
        eavr (embedded E3-CAT / E3-VAL get an AVR: field forcing dE/dt = min(fmax 0.3 pu/s, eavr (1 - V)); eall 1: all E1-E3);
        fx (same extra forcing on G2 / G3, beyond the replayed PSCAD AVR)
        rtr / rset (r: RES plants at the rset bus group trip: 1 ARA, 2 ARA+VAL, 3 ARA+VAL+CYL, 4 VAL)
        rshift (1: named relay plants R2-R11 moved to their report times, Table 3-3), bshift (s: the stage-3 burst plants
        A4_SCE / A2_BAD / A8_PTS / A3_CAC moved by this, > 0 earlier, < 0 later), bspread (1: burst spread over r 80.1-81.0),
        boff (s: extra shift of all four burst plants, > 0 earlier; with bshift / bspread: plant k at boff + k bshift; S32 sec 23,
        Fig 3-7a: the report's imbalance grows 891 -> 4771 MW over r 76-80, the model's burst is one 4.6 GW step at r 80.09),
        rforce (1: named relays that the record never trips are tripped (current 0) at their Table 3-3 time + rfoff s; S33 sec 7)
        relay (1: closed-loop named relays R2-R11, rs = n: n-th spec of env RELAY_SPECS, S32 sec 18; env RELAY_BASE = the dump
        of the plain replay with the same D / xd: the relays then see record + (model - replay), so the model's own bias cancels)
        rres (x: current of tripped RES plants, TRIP = 1, scaled by x; 0 = the plant leaves no capacitive residue, S32 sec 15)
        dsoshed (1: Qdso x (1 - M_ES / M_PT) out of Ybus, passed to slip_centre_op.state; S32 sec 6, 22)
        lfsh (1: LFDD shedding M_ES / M_PT follows the model frequency, not the record's time; S32 sec 28)
        resp (1: RES hold recorded P / Q at the model voltage, current x V_rec / V_mod <= rescap, default 1.2; sec 29)
        xdce (pu: EMF reactance of the CE units CEW / CEE, default = xd; S32 sec 29)
        loss (1: constant SyncUnit loss TMECH w - POUT at the start taken out of Pm; S32 sec 29)
        frmod (s: France ties open this long after the model's own CE slip; S32 sec 28; frsep 1 = at the recorded BRKFR)
        bfrac (with bfrz: this share of the recorded burst step is kept, 0..1)
        bfrz (r: burst plants hold their output of that time: no r 80.09 stage-2 step; report +~1 GW over r 79.7-80.56)
        pkeep (r: Ebro / Duero pumps stay online until this time; report 13a / 13b staged 12:33:20.13-20.51)
        g3e (G3 EMF magnitude = G2's x g3e: G3 without the VREF run-down of its Q-hold loop, sec 118)
        efix (1: every EMF magnitude held at its start value; default: replayed from the record = excitation as in PSCAD)
        tve (r: E3-CAT turbine power removed for good at this time)
        tma (r: Morocco tie opens at this time instead of the recorded BRKMA; the report: 80.47)
        tvc (r: G2 / G3 turbine power removed for good at this time, as make_stagec trip=1045/-0.855,1692/-0.789@r)
        plu (power-load unbalance trigger, pu: Pm - Pe above it), opc (over-speed trigger, pu speed, e.g. 1.03): the Catalan nuclear
        turbines' steam valves close (time constant vtc 0.15 s) for vct 1.0 s (opc: while above), then reopen (vto 5 s);
        [FR] p.175: the slip's swing closed the steam valves of Golfech twice within 1 s (over-speed protection)
        emof (embedded units E1-E3 trip above this frequency [Hz] after emd 0.2 s: distribution interface protection)
        pine3 / pinma / pince / pinpump (1: that unit follows its recorded EMF angle and speed: replay element, no own swing)
        e3out (r: E3-CAT out of the network), emuv / emud (embedded units trip below emuv pu for emud s, default 0.15)
        hw / he (H of CEW / CEE [s, 50 GVA]), xew (CEW-CEE reactance [ohm], built 65), cegov / cedl / cetg (CE primary response
        [GW/Hz] / load self-regulation [GW/Hz] / FCR lag [s], shared by KE, replacing the replayed CE TMECH)
        cl (1: closed-loop protections from the model's own meters: pump UF stages, LFDD ES / PT, Morocco tie 49.4 Hz, France ties by the
        DRS two-beat counter on MAD - CEW; prints model / record event times. Start the window before the first event, e.g. r 76.5)
        ptdg / ptdgt (MW lost as Portuguese DG at r, default 81.0: [FR] Table 3-1 ev 25, 1,073 MW est.), ccl / cct (MW CCGT trip, Spanish loads,
        default r 80.1: ev 12b, 165 MW): constant-P load steps, pro rata
        hce (H scale of the CE units CEW / CEE), cerep (pu P per pu speed: CE speed pulled to the report's Fig 1-10 f_CE; diagnostic)
        (S34 sec 2: for c4-path runs use resp=1,rescap=2,xd=0.25 in every variant; the defaults xd 0.6 / constant RES current
        do not reproduce v26c4tc: see fns_validate.sh)
        uvt / uvd (RES plants trip, latched, when their bus V stays below uvt pu for uvd s (default 0.15): FRT-curve trips)
        frt (RES dip support: reactive current frt x (0.9 - V) pu of the plant rating below 0.9 pu, |I| <= 1.1 pu; P.O. 12.3-style)
        xd (machine reactance behind the EMF, default 0.6), D (damper torque, pu power per pu speed against the local bus
        frequency, 20 ms filter; default 0; dce = D of the CE units CEW / CEE, default = D), init (1: EMF angles adjusted at the start so that Pe = POUT; default 0),
        pmfix (default 1: the start residual Pe - POUT of each unit is added to its Pm for the whole window, so the start
        accelerations equal the recorded ones; the slip is an unstable trajectory and 0.05 pu residuals grow, sec 118)
Model, every recorded sample (1 ms), slip_centre_op.state(mz=1): network as built (Morocco tie out once BRKMA opens), loads by
the PSCAD law at the model voltage with the recorded shedding factor (M_ES x PVF, M_PT), every SyncUnit / PumpUnit (Iberian, CEW,
CEE, Morocco) as an EMF behind xd 0.6 (sec 115 validation) whose magnitude is replayed from the record (P, Q, V at the unit) and
whose angle follows the swing equation dw/dt = (Pm - Pe) / 2H (H, Sbase from the build's Main.f; Pm = recorded TMECH x speed:
governors and turbine trips replayed); units the record shows off (|S| < 1e-3 pu) drop out. RES plants: recorded current
magnitude, angle held against the model's local bus voltage (grid-following; trips replayed).
Validation (no --var): unit speeds, 400 kV voltages and the tie flows CAT-FR (Vic) / N-FR against the PSCAD record.
Criterion: speed of G2 minus the median speed of the other Iberian SyncUnits (pumps, CE, Morocco excluded) and the back-swing export through CAT-FR (report Vic +2,180 MW at r 80.55, [FR] Fig 3-15).
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", help="build folder (default <PSCAD work root>/<run without its stage suffix>)")
ap.add_argument("--from", dest="x0", type=float, default=79.6); ap.add_argument("--to", type=float, default=81.3)
ap.add_argument("--var", nargs="*", default=[]); ap.add_argument("--dt", type=float, default=0.1, help="print step [s]")
ap.add_argument("--quiet", action="store_true", help="levers: summary line only")
ap.add_argument("--fig", help="sec 118: save a figure (G2 and Iberian speeds, CAT 400 kV) of the base vs PSCAD and each variant"); A = ap.parse_args()
if not A.work:                                                   # sec 124: default build folder under the work root
    from legacy_out import WORK as _W; A.work = os.path.join(_W, re.sub(r"(c|c1|c2)$", "", A.run))
sys.argv = [sys.argv[0], A.run, "--work", A.work, "--at", str(A.x0), "--xd", "0.6"] + (["--ref", os.environ["SCO_REF"]] + (["--ref-work", os.environ["SCO_REF_WORK"]] if os.environ.get("SCO_REF_WORK") else []) if os.environ.get("SCO_REF") else [])   # S36 sec 18: env SCO_REF / SCO_REF_WORK (identity check of a restarted record, e.g. B2 against its B1)
import slip_centre_op as S
S.RESMAP_CALLS = True; S.resmap(); S.centre_phasors(A.x0, A.to)                       # sec 118: centred 1 kHz phasors (resmap first: it reads r 76)
W0 = 2 * np.pi * 50; SB, VB = S.SB, S.VB
# H and Sbase per instance from Main.f (map order = CALL order, as slip_centre_op.map_calls)
bf = os.path.join(A.work, "v2.gf81_x86"); fsrc = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
HS = [(float(v[(o := 0 if d == "SyncUnit" else 1) + 4]), float(v[o])) for d, a in re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((?:(?<=SyncUnitDyn\()[A-Za-z]\w*, *)?(.*?)\)\s*\n", fsrc, flags=re.S)
      for v in [[x.strip() for x in a.split(",")]]]
UH = {i: hs for i, hs in zip(S.order, HS)}
# S34 sec 4 (claude-main): each machine's own transient / subtransient reactance (own base): SyncUnit CALL arguments 24 / 25
# (XmD1 = X'd, XmD2 = X''d); PumpUnit machines are fixed in PumpUnit.f (SYNCMC3P2: X'd 0.169, X''d 0.135)
XDU = [((float(v[24]), float(v[25])) if d == "SyncUnit" else (0.169, 0.135)) for d, a in re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((?:(?<=SyncUnitDyn\()[A-Za-z]\w*, *)?(.*?)\)\s*\n", fsrc, flags=re.S)
       for v in [[x.strip() for x in a.split(",")]]]
XDU = {i: x for i, x in zip(S.order, XDU)}
CATB = ("G2 Cat nuclear A term", "G3 Cat nuclear B term", "CAT"); NUC = CATB[:2]
PK = ("PS-ARA", "PS-CYL")
BURST = ("A4_SCE", "A2_BAD", "A8_PTS", "A3_CAC")                 # stage-3 burst at r 80.08-80.10 (r1a, ~4.6 GW in 20 ms)
SHIFT = {"R2_Badajoz4a": 1.30, "R3_Badajoz4b": 1.13, "R4_Badajoz5b1": 0.59, "R7_BadajozTS3": 0.75, "R5_Segovia": 1.10,
         "R8_Caceres": 0.71, "R6_Sevilla": 1.56, "R11_Cuenca": 0.40, "R10_Malaga": 0.54, "R9_Cadiz": 0.81}   # model - report [s]
# S32 sec 15 (claude-mac): the table above is the shift of an older run (sec 121); rshift now uses this run's own trip times:
# first sample after r --from where the plant's P falls below 10 % of its start value, minus the Table 3-3 time
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.82, "R4_Badajoz5b1": 77.52, "R6_Sevilla": 77.78, "R5_Segovia": 77.94,
        "R7_BadajozTS3": 78.36, "R8_Caceres": 78.41, "R9_Cadiz": 78.68, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
def _ptrip(ri, rS):
    p = lambda k: (S.ch(ri + ":VD", k) * S.ch(ri + ":ID", k) + S.ch(ri + ":VQ", k) * S.ch(ri + ":IQ", k)) * rS
    k_0 = int(np.searchsorted(S.r, A.x0)); p0 = p(k_0)
    if p0 < 5: return None
    for k_ in range(k_0, len(S.r) - 1, 5):
        if p(k_) < 0.1 * p0: return S.r[k_]
    return None
for ri_, rnm_, rb_, rS_ in S.resmap():
    if rnm_ in REPT:
        tt_ = _ptrip(ri_, rS_); SHIFT[rnm_] = (tt_ - REPT[rnm_]) if tt_ is not None else 0.0
print("rshift table (record trip - report) [s]: " + " ".join(f"{k.split('_')[1]} {v:+.2f}" for k, v in SHIFT.items()))
# S32 sec 18 (claude-mac): closed-loop named relays (key relay=1; rs=n picks the n-th spec of env RELAY_SPECS, ';'-separated
# "rvt=Sbase:pu,.. rtt=Sbase:s,..", 0 = the build's own Vt1 / Tt1). As RES_Plant.f stage 1: VMF = lag(VDF, Trel) > Vt1 into a
# resetting on-delay Tt1, latched. Plant VDF = model bus |V| + (recorded VDF - recorded bus |V|) at the record time replayed. Before
# its model trip a plant replays its record up to 30 ms before its recorded trip and then holds that state; after the model trip
# it replays its record from the recorded trip on (the trip transient moved to the model trip time). Aggregates stay as recorded.
_bf = os.path.join(A.work, "v2.gf81_x86"); _mp = open(os.path.join(_bf, "v2.map"), encoding="latin-1").read(); _ord = []
for _x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', _mp):
    if _x not in _ord: _ord.append(_x)
_fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(_bf, "Main.f"), encoding="latin-1").read())
RPAR = {}
for _i, _v in zip(_ord, [[x.strip() for x in a_.split(",")] for a_ in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", _fs, flags=re.S)]):
    if _v[2][2:] in REPT: RPAR[_v[2][2:]] = {"Sb": float(_v[3]), "Vt1": float(_v[14]), "Tt1": float(_v[15]), "Trel": float(_v[28])}
RTREC = {}
for ri_, rnm_, rb_, rS_ in S.resmap():
    if rnm_ in REPT:
        _tt = S.c.get("T_" + rnm_); RTREC[rnm_] = float(S.r[np.argmax(_tt > 0.5)]) if _tt is not None and (_tt > 0.5).any() else None
RSPECS = [None] + [x.strip() for x in os.environ.get("RELAY_SPECS", "").split(";") if x.strip()]
def relay_params(n):
    P = {k: dict(v) for k, v in RPAR.items()}
    if n and RSPECS[n]:
        for part in RSPECS[n].split():
            key, val = part.split("="); f_ = {"rvt": "Vt1", "rtt": "Tt1"}[key]
            for sv in val.split(","):
                sb_, x_ = sv.split(":")
                for k in P:
                    if abs(P[k]["Sb"] - float(sb_)) < 0.01: P[k][f_] = float(x_)
    return P
RLOG = {}                                                        # S34c sec 86: the relay logic's own trip time on the recorded VDF (record start on)
for ri_, rnm_, rb_, rS_ in S.resmap():
    if rnm_ in RPAR and (ri_ + ":VDF") in S.c:
        P_ = RPAR[rnm_]; vd_ = S.c[ri_ + ":VDF"]; vm_ = float(vd_[0]); tm_ = 0.0
        for k_ in range(1, len(S.r)):
            d_ = S.r[k_] - S.r[k_ - 1]; vm_ += (vd_[k_] - vm_) * min(1.0, d_ / max(P_["Trel"], d_)); tm_ = tm_ + d_ if vm_ > P_["Vt1"] else 0.0
            if tm_ >= P_["Tt1"] - 1e-9: RLOG[rnm_] = float(S.r[k_]); break
RTRIP = {}
# S33 sec 6 (claude-mac): closed-loop zone aggregates (key aggcl=1; as=n picks the n-th spec of env AGG_SPECS, ';'-separated; a spec is
# either "case:<build folder>" (that case's Main.f values: Vt1-3 / Tt1-3 / Share1-3) or "agg1=dV:share:Tt agg2=dV:share:Tt agg3=dV:Tt"
# as make_stagec.py (dV over the pre-event V from env AGG_PRE, a build log with "aggregate Sbase X at BUS: pre V")). As RES_Plant.f:
# stage 1 = VMF (lag Trel) > Vt1 for Tt1, stages 2 / 3 = VDF > Vt2 / Vt3 for Tt2 / Tt3 (resetting on-delays, latched); the plant
# current is the recorded one x (model remaining share) / (recorded STGSH), held per unit of share while the record is fully tripped.
def _agg_from(fs_txt, mp_txt):
    o_ = []
    for x_ in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp_txt):
        if x_ not in o_: o_.append(x_)
    out_ = {}
    for i_, v_ in zip(o_, [[x.strip() for x in a_.split(",")] for a_ in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs_txt, flags=re.S)]):
        if float(v_[20]) >= 2: out_[v_[2][2:]] = {"Sb": float(v_[3]), "Vt": [float(v_[14]), float(v_[16]), float(v_[18])],
                                                  "Tt": [float(v_[15]), float(v_[17]), float(v_[19])],
                                                  "sh": [float(v_[21]), float(v_[22]), float(v_[23])], "Trel": float(v_[28])}
    return out_
APAR = _agg_from(_fs, _mp)
ASPECS = [None] + [x.strip() for x in os.environ.get("AGG_SPECS", "").split(";") if x.strip()]
def agg_params(n):
    P = {k: {kk: (list(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()} for k, v in APAR.items()}
    if not n or not ASPECS[n]: return P
    sp = ASPECS[n]
    if sp.startswith("case:"):
        bf_ = os.path.join(sp[5:], "v2.gf81_x86")
        Q = _agg_from(re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf_, "Main.f"), encoding="latin-1").read()), open(os.path.join(bf_, "v2.map"), encoding="latin-1").read())
        for k in P:
            if k in Q: P[k].update({q: Q[k][q] for q in ("Vt", "Tt", "sh")})
        return P
    blog_ = open(os.environ["AGG_PRE"], encoding="utf-8", errors="replace").read()
    PRE_ = {float(m.group(1)): float(m.group(3)) for m in re.finditer(r"aggregate Sbase ([\d.]+) at (\S+): pre ([\d.]+)", blog_)}
    K = dict(x.split("=", 1) for x in sp.split())
    d1, s1, t1 = (float(x) for x in K["agg1"].split(":")); d2, s2, t2 = (float(x) for x in K["agg2"].split(":")); d3, t3 = (float(x) for x in K["agg3"].split(":"))
    for k in P:
        pre = next((v for sb_, v in PRE_.items() if abs(sb_ - P[k]["Sb"]) < 0.01), None)
        if pre is None: continue
        P[k].update(Vt=[(pre + d1) / 400, (pre + d2) / 400, (pre + d3) / 400], Tt=[t1, t2, t3], sh=[s1, s2, max(0.0, 1 - s1 - s2)])
    return P
ATRIP = {}
RBASE = np.load(os.environ["RELAY_BASE"]) if os.environ.get("RELAY_BASE") else None   # sec 18: the model's own replay (same D, xd)
BSPR = {}
RTB = {1: ("ARA",), 2: ("ARA", "VAL"), 3: ("ARA", "VAL", "CYL"), 4: ("VAL",)}   # rtr / rset: RES plant buses tripped                                        # Ebro / Duero pump motors
EMB = (1520.0, 760.0, 1035.0, 621.0, 414.0, 535.0)              # embedded units E1-E3 (P0), as make_stagec 'emb'
UB = {i: b for i, d, p0, sb, b in S.units}; UP = {i: p0 for i, d, p0, sb, b in S.units}
AVRK = {660.0: "avrg1", 1045.0: "avrg2", 1692.0: "avrg3", 570.0: "avrg4", 290.0: "avrg5", 320.0: "avrg6", 330.0: "avrg7", 600.0: "avrg8"}   # S32 AVR keys
# S34c sec 77 (claude-main): record-driven excitation model, key exc=1 (exc_chain.py). Each variant with exc=1 first runs its own
# plain replay (same keys without the exc keys) and stores every exciter unit's terminal V, current and speed; the variant then
# adds dE'q to the replayed EMF magnitude, from the PSCAD chain (Q-hold DVRI, PSS VSS, UEL, AC1C exciter, Td0' flux) driven by the
# lever and by its own deviations from that replay. Lever keys (value per unit P0 '<key>.<P0>' or group '<key>.<T|C|E|P|A>',
# exc_chain.GROUPS: T = G1, G4-G8; C = G2, G3; E = embedded E1-E3; P = G1, G6-G8; A = all): kiq (Q-hold gain Kiq), pssk (PSS
# gain), pssl (PSS output limit, built 0.1), pssb (PSS output 0 while V_term < pssb pu), qfz (Q-hold integrator frozen while
# V_term < qfz pu), kuel (UEL gain multiplier), ka (KA multiplier), vrmax (exciter VRMAX, built 6.03), efdmax (EFD cap);
# exct0 (r: levers act from this time; default the window start). exc=1 alone reproduces the plain replay exactly.
# S34c sec 87: + pssw (PSS washout Tw, built 10 s), pssw2 (second washout, ramp tracking), psslo (lower PSS limit magnitude).
# Closed-loop relays for lever screens: relay=1,rfix=1 (+aggcl=1) with env RELAY_BASE = the plain replay dump of the same window
# (rfix: relays whose recorded trip precedes their own logic on the recorded VDF -- forced / report-timed -- keep the recorded time).
import exc_chain as XC
EXCP = None; EXCS = {}
EXK = ("rt.", "at1.", "at2.", "at3.", "ah1.", "ah2.", "ah3.", "kiq.", "pssk.", "pssl.", "pssb.", "qfz.", "kuel.", "uelq.", "stx.", "qsh.", "hold.", "dsoq.", "ka.", "vrmax.", "efdmax.", "pssw.", "pssw2.", "psslo.", "kfit.")   # sec 87: + PSS filter / asymmetric limit
def isexc(k_): return k_ in ("exc", "exct0", "excka", "kacold", "vrclip") or k_.startswith(EXK)
def exc_prep():
    global EXCP
    if EXCP is None:
        EXCP = {i: p for i, p in XC.unit_params(A.work).items() if p["P0"] in XC.GROUPS["A"] and i in UB}
        for i, p in EXCP.items(): EXCS[i] = XC.prepare(S.c, i, p, S.r + S.A.t0)
k0, k1 = int(np.searchsorted(S.r, A.x0)), int(np.searchsorted(S.r, A.to))
kma = next((kk for kk in range(k0, k1) if S.c["BRKMA"][kk] > 0.5), None)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mitigation", "gfm"))
from gfm_twin import Gfm                                             # checked against the PSCAD gate A records (gfm_twin.py)
def GFMX(var): return ("R1_Granada",)                                # tripped before every window start
def lines(net):
    Z = {}
    for _, ln in net.line.iterrows():
        nm = ln["name"]
        if nm in ("CAT-FR", "FR-N"):
            zb = net.bus.vn_kv[ln.from_bus] ** 2 / SB
            Z[nm] = ((ln.r_ohm_per_km + 1j * ln.x_ohm_per_km) * ln.length_km / ln.parallel / zb, net.bus.name[ln.from_bus], net.bus.name[ln.to_bus])
    return Z
def tie(Z, V):                                                   # MW, P > 0 = Spain -> France at the Spanish end
    out = {}
    for nm, (z, fb, tb) in Z.items():
        sp, fr = (fb, tb) if tb in ("FR", "FRW") else (tb, fb); i = (V(sp) - V(fr)) / z; out[nm] = (V(sp) * np.conj(i)).real * SB
    return out

def sim(var):
    global DUMP
    EXREF = None; EXBR = None                                    # S34c sec 77: exc=1 -> own plain replay first (reference)
    if var.get("exc") and not var.get("_exref"):
        exc_prep(); d_ = DUMP; DUMP = None; EXREF = {}
        rv_ = {k_: v_ for k_, v_ in var.items() if not isexc(k_)}   # S34c sec 99: env EXC_REF_DROP (keys left out of the reference,
        for k_ in [x for x in os.environ.get("EXC_REF_DROP", "").split(",") if x]: rv_.pop(k_, None)   # e.g. topology levers) and
        rv_.update({k_: float(v_) for k_, v_ in (x.split("=") for x in os.environ.get("EXC_REF_SET", "").split(",") if x)})   # EXC_REF_SET
        EXBR = {}                                                # sec 99: the reference's own bus |V| every step (relay deltas)
        sim(dict(rv_, _exref=1.0, _exstore=EXREF, _exbus=EXBR)); DUMP = d_    # (k=v set in it): the EMFs then answer a topology change too
    BSPR.clear(); CEG.clear()
    if var.get("bspread"): BSPR.update({"A4_SCE": 0.0, "A2_BAD": 1.0, "A8_PTS": 2.0, "A3_CAC": 3.0}); var = dict(var, bshift=var.get("bshift", -0.3))
    # S34 sec 2 (claude-main): new defaults xd 0.25 (EMF behind the transient reactance in the fast slip) and RES as P / Q control
    # (resp 1, rescap 2): 9 / 9 PSCAD verdicts (fns_validate.sh), the old xd 0.6 / constant-current RES failed every in-step record.
    # legacy=1 restores the old model (RUNLOG S31 sec 118-124, S32, S33 numbers).
    if not var.get("legacy"): var = dict({"xd": 0.25, "resp": 1.0, "rescap": 2.0, "poff": 0.02, "vtx": 1.0, "D": 3.0, **({"loss": 3.0} if A.x0 <= 77.0 else {})}, **var)   # S34 sec 4 + 7: poff, vtx, D 3;
    # loss 3 (record-mean start offsets) only for windows that start in the steady pre-cascade state (r <= 77): from r 79.6 it doubled the V error
    if var.get("xdu"): var = dict(var, _xdu={i: x[int(var["xdu"]) - 1] for i, x in XDU.items()})   # S34 sec 4: per-unit X'd (1) / X''d (2)
    var = dict(var, mz=1.0, lf2=1.0); S.k = k0; S.A.xd = var.get("xd", 0.6); Bc = S.build(var); Bo = None
    if kma is not None: S.k = kma; Bo = S.build(var); S.k = k0
    Bs = Bso = None                                              # sec 28: France ties open (slip_centre_op.build reads _fropen; the
    if var.get("frmod") is not None or var.get("frsep") or var.get("cl"):         # record BRKFR test there is only seen at build time, so frsep never
        Bs = S.build(dict(var, _fropen=1.0))                     # switched in fullnet before: both now switch B here)
        if kma is not None: S.k = kma; Bso = S.build(dict(var, _fropen=1.0)); S.k = k0
    Z = lines(Bc[0]); th, w, H, sb = {}, {}, {}, {}; E0 = {}; vmod = None; out = []; wb, ab = {}, {}   # wb / ab: local bus speed / angle
    avref = {}
    EXM = {}; EXD = {}; EXST = var.get("_exstore")              # S34c sec 77: exciter deviation models / their dE'q
    EXB = var.get("_exbus"); RPRE = {}
    def rdelta(b_, kk_):                                         # S34c sec 99: relay / aggregate voltage delta model - reference at full rate
        if var.get("_exref"): return 0.0                         # (the 10 ms RELAY_BASE dump left +-4 mV of interpolation noise that reset
        if EXBR is not None and (kk_ - 1) in EXBR and b_ in EXBR[kk_ - 1]:   # knife-edge timers: v38 R2 Badajoz4a, margin 0.1 mV, never tripped)
            d_ = abs(vmod[b_]) - EXBR[kk_ - 1][b_]
            if var.get("rpre"):                                  # rpre=1: thresholds re-fitted to the variant's own pre-event state, as
                d0_ = RPRE.setdefault(b_, d_ if S.r[kk_] < S.r[k0] + 0.02 else 0.0)   # replay_settings sets them (model pre + report rise):
                d_ -= d0_                                        # the operating-point shift at the window start is taken out
            return d_
        return None
    if EXREF is not None:
        EXM = {i: XC.DevUnit(EXCP[i], EXCS[i], S.r + S.A.t0, k0, var, var.get("exct0", S.r[k0]) + S.A.t0) for i in EXCP}
    RP = relay_params(int(var.get("rs", 0))) if var.get("relay") else {}; rst = {k: {"vmf": None, "tm": 0.0, "trip": None} for k in RP}
    AP = agg_params(int(var.get("as", 0))) if var.get("aggcl") else {}; ast_ = {k: {"vmf": None, "tm": [0.0] * 3, "tr": [None] * 3, "iu": None} for k in AP}
    ATRIP.clear()
    for ri_, rnm_, rb_, rS_ in (S.resmap() if ast_ else ()):     # S33 sec 6: aggregate filter / timers from the record's own history
        if rnm_ not in ast_ or (ri_ + ":VDF") not in S.c: continue   # (start r 78: W1's stage 3 crossed at 77.61, a zero timer tripped 0.4 s late)
        P_ = AP[rnm_]; st_ = ast_[rnm_]; ka_ = max(0, int(np.searchsorted(S.r, S.r[k0] - 10.0))); vd_ = S.c[ri_ + ":VDF"]; vm_ = float(vd_[ka_])
        for k_ in range(ka_ + 1, k0 + 1):
            d_ = S.r[k_] - S.r[k_ - 1]; vm_ += (vd_[k_] - vm_) * min(1.0, d_ / max(P_["Trel"], d_))
            for q_, x_ in enumerate((vm_, vd_[k_], vd_[k_])):
                if st_["tr"][q_] is None:
                    st_["tm"][q_] = st_["tm"][q_] + d_ if x_ > P_["Vt"][q_] else 0.0
                    if st_["tm"][q_] >= P_["Tt"][q_] - 1e-9: st_["tr"][q_] = float(S.r[k_])
        st_["vmf"] = vm_
    for k_, st_ in rst.items():                                  # S33 sec 6: a relay the record has tripped before the start stays tripped
        if RTREC.get(k_) is not None and RTREC[k_] <= S.r[k0]: st_["trip"] = RTREC[k_]   # (else the model re-tripped it later)
        if var.get("rt." + k_) is not None: st_["trip"] = var["rt." + k_]   # S34c sec 91: named relay forced at this time (diagnostic)
        if var.get("rfix") and st_["trip"] is None and k_ in RP:   # S34c sec 99: filter / timer from the record's own history (record start
            ri_ = next((a_ for a_, n_, _, _ in S.resmap() if n_ == k_), None)   # .. window start), as the aggregates; a 0.1 mV margin
            if ri_ is not None and (ri_ + ":VDF") in S.c:           # (v38 R2 Badajoz4a) flipped with the filter's start state
                P_ = RP[k_]; vd_ = S.c[ri_ + ":VDF"]; vm_ = float(vd_[0]); tm_ = 0.0
                for kq_ in range(1, k0 + 1):
                    d_ = S.r[kq_] - S.r[kq_ - 1]; vm_ += (vd_[kq_] - vm_) * min(1.0, d_ / max(P_["Trel"], d_)); tm_ = tm_ + d_ if vm_ > P_["Vt1"] else 0.0
                st_["vmf"] = vm_; st_["tm"] = tm_
        if var.get("rfix") and RTREC.get(k_) is not None and st_["trip"] is None and RLOG.get(k_, np.inf) - RTREC[k_] > var.get("rfixtol", 0.05):
            st_["trip"] = RTREC[k_]                              # S34c sec 86: a relay whose recorded trip comes earlier than its own logic on
            # the recorded VDF gives (a forced / report-timed trip, e.g. R2 Badajoz4a 76.44 vs logic 76.89, R6 Sevilla 77.78 vs 78.97 on
            # v36gu10c) keeps its recorded time; without this the closed loop never tripped R2 and the whole cascade stalled (RUNLOG S34c sec 86)
    GFMS = {}; GFMN = []                                         # P11 / P1 (RUNLOG P1): gfm=1 every RES plant grid forming, vqc=K voltage control
    RFG = {}                                                     # S34c sec 105: RfG fast reactive current state per RES plant
    LOSS3.clear(); last, pmh = {}, {}; dE = {}; dpm = {}; vc = {}; off = set(); ot = {}; ut = {}; utrip = set()   # ut / utrip: RES undervoltage timers / tripped plants;                      # off / ot: tripped embedded units / over-frequency timers; vc: valve state of the Catalan nuclear units; pmfix: start residual Pe(model) - POUT per unit, added to Pm
    # S32 sec 28 (claude-mac): lfsh 1 = LFDD follows the MODEL frequency: M_ES / M_PT taken at the record time where the record's
    # running-minimum Iberian median frequency first reaches the model's (load shedding is frequency-triggered, so a variant that
    # falls faster sheds earlier); frmod s = France ties open s after the model's own CE slip (CEW vs G1 +180 deg), as the record's
    # DRS / BRKFR lag behind its slip (U4: 82.59 - 81.88 = 0.71 s), instead of never (default) or at the recorded BRKFR (frsep).
    IBU_ = [i for i, b in UB.items() if b not in CATB + ("CEW", "CEE", "Morocco term") and not b.startswith("PS-") and (i + ":Wspd") in S.c]
    if var.get("lfsh"):
        frec = np.nanmedian(np.vstack([S.c[i + ":Wspd"] for i in IBU_]), axis=0) / W0 * 50; fmin = np.minimum.accumulate(frec[k0:])
    SEP.clear(); ac0 = None
    CL.clear()
    if var.get("cl"):                                            # S34 sec 7 (claude-main): closed-loop protections (build_v2 ufstage logic)
        f0_ = float(np.nanmedian([S.c[i + ":Wspd"][k0] / W0 * 50 for i in IBU_]))
        CL.update(fb={b: f0_ for b in CLB}, ab={}, tm={}, pump={}, last={}, ufs={}, ma=None, drs=0, drt=0.0, fr=None, ev={})
    for kk in range(k0, k1):
        if var.get("lfsh") and w:
            fm_ = np.nanmedian([w[i] * 50 for i in IBU_ if i in w]); j_ = np.flatnonzero(fmin <= fm_)
            kr = k0 + (int(j_[0]) if len(j_) else len(fmin) - 1); kr = max(kr, k0)
            var["_mes"] = S.ch("M_ES", kr) if "M_ES" in S.c else 1.0; var["_mpt"] = S.ch("M_PT", kr) if "M_PT" in S.c else 1.0
        sep_ = Bs is not None and ((var.get("frmod") is not None and SEP.get("open") is not None and S.r[kk] >= SEP["open"])
                                   or (var.get("frsep") and var.get("frmod") is None and "BRKFR" in S.c and S.c["BRKFR"][kk] > 0.5))
        kmx = int(np.searchsorted(S.r, var["tma"])) if var.get("tma") else kma   # option tma: Morocco tie opening time (r)
        if var.get("cl"):                                        # S34 sec 7: Morocco tie / France ties / LFDD from the model's own meters
            kmx = CL["ma"] if CL["ma"] is not None else 10 ** 9
            sep_ = Bs is not None and CL["fr"] is not None and kk >= CL["fr"]
            for c_, lst in (("ES", LFES), ("PT", LFPT)):
                var["_mes" if c_ == "ES" else "_mpt"] = max(0.05, 1.0 - sum(fr_ for j_, (thr_, fr_) in enumerate(lst) if CL["ufs"].get((c_, j_))))
        B = Bo if (Bo is not None and kk >= kmx) else Bc
        if sep_: B = Bso if (Bso is not None and kk >= kmx) else Bs
        net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, rsrc = S.state(dict(var, poff=0.0) if var.get("cl") else var, B, kk, vload=vmod); ids = list(S.state.ids)
        inj = np.zeros(len(Ya), complex); ys = {}
        if var.get("cl"):                                        # S34 sec 7: pumps run until THEIR model meter trips them
            for n_, ((b_, E_, y_), i_) in enumerate(zip(src, ids)):
                if not i_.startswith("PumpUnit"): continue
                if CL["pump"].get(i_) is not None: off.add(i_); continue
                sb_ = UH[i_][1]
                if abs(S.ch(i_ + ":POUT", kk) + 1j * S.ch(i_ + ":QOUT", kk)) > 0.02: CL["last"][i_] = (E_, S.ch(i_ + ":TMECH", kk)); pmh.pop(i_, None)
                elif i_ in CL["last"]: src[n_] = (b_, CL["last"][i_][0], y_); pmh[i_] = CL["last"][i_][1]
        for n_, ((b_, E_, y_), i_) in enumerate(zip(src, ids)):     # option pkeep: Ebro / Duero pumps held online until r pkeep
            if b_ not in PK: continue
            if abs(S.ch(i_ + ":POUT", kk)) > 0.02 and i_ not in pmh: last[i_] = (E_, S.ch(i_ + ":TMECH", kk))
            elif var.get("pkeep") and S.r[kk] < var["pkeep"] and i_ in last:
                src[n_] = (b_, last[i_][0], y_); pmh[i_] = last[i_][1]
            else: pmh.pop(i_, None)
        for (b, E, y), i in zip(src, ids):
            if i not in th:                                      # start state (or a unit coming back): recorded angle / speed
                th[i] = np.angle(E); w[i] = S.c[i + ":Wspd"][kk] / W0; E0[i] = abs(E)
                h, s_ = UH[i]; H[i] = h * (var.get("hc", 1.0) if b in CATB else var.get("hib", 1.0) if b not in ("CEW", "CEE") else var.get("hce", 1.0)); sb[i] = s_
                if b == "CEW" and var.get("hw"): H[i] = var["hw"]    # S34 sec 5: CE inertia per machine [s on its own 50 GVA base]
                if b == "CEE" and var.get("he"): H[i] = var["he"]
                if b == "Morocco term" and var.get("hma"): H[i] = var["hma"]   # S36 sec 29: Moroccan equivalent inertia [s on its own base, built 4.0]
                if b in CATB: E0[i] *= var.get("ec", 1.0)
            if i in off: Ya[idx(b), idx(b)] -= y; continue        # tripped embedded unit (interface protection): out of the network
            if ((var.get("pinma") and b == "Morocco term") or (var.get("pince") and b in ("CEW", "CEE"))
                    or (var.get("pinpump") and i.startswith("PumpUnit")) or (var.get("pine3") and b == "CAT")):   # S34 sec 4 diagnostic: unit pinned to its recorded EMF angle
                th[i] = np.angle(E); w[i] = S.c[i + ":Wspd"][kk] / W0 if (i + ":Wspd") in S.c else w[i]   # and speed (no own swing)
            mag = E0[i] if var.get("efix") else abs(E) * (var.get("ec", 1.0) if b in CATB else 1.0)
            if var.get("g3e") and b == "G3 Cat nuclear B term":   # G3 EMF magnitude as G2's (x g3e): G3 without its VREF run-down
                mag = abs(next(E_ for (b_, E_, y_) in src if b_ == "G2 Cat nuclear A term")) * var["g3e"]
            if vmod and ((var.get("eavr") and UP[i] in EMB and (b in ("CAT", "VAL") or var.get("eall"))) or (var.get("fx") and b in NUC)):
                g_ = var.get("eavr", 0.0) if UP[i] in EMB else var["fx"]   # field forcing: dE/dt = min(fmax, g (1 - V)), pu/s
                dE[i] = dE.get(i, 0.0) + (S.r[kk + 1] - S.r[kk]) * min(var.get("fmax", 0.3), g_ * max(0.0, 1.0 - abs(vmod[b])))
            # S32 (claude-mac): pure AVR on chosen units on top of the replayed excitation. Keys avrg<n> = 1 for G1..G8 (P0 660, 1045,
            # 1692, 570, 290, 320, 330, 600), avrk (pu EMF per s per pu V, default 5), avrf (field rate limit pu/s, default 0.5),
            # avrq (|dQ| cap, pu of Sbase, default 0.3): dE/dt = clip(avrk (V_term(start) - V_term), +-avrf), frozen at the Q cap.
            if vmod and var.get(AVRK.get(UP[i], "_")):
                vr = avref.setdefault(i, abs(vmod[b])); qrec = (E * np.conj(y * (E - vmod[b]))).imag
                Eh = (mag + dE.get(i, 0.0)) * np.exp(1j * th[i]); qh = (Eh * np.conj(y * (Eh - vmod[b]))).imag
                step = (S.r[kk + 1] - S.r[kk]) * float(np.clip(var.get("avrk", 5.0) * (vr - abs(vmod[b])), -var.get("avrf", 0.5), var.get("avrf", 0.5)))
                if abs(qh - qrec) * SB / sb[i] < var.get("avrq", 0.3) or np.sign(step) != np.sign(qh - qrec): dE[i] = dE.get(i, 0.0) + step
            mag += dE.get(i, 0.0) + EXD.get(i, 0.0)              # EXD: S34c sec 77 exc=1 (empty otherwise)
            ys[i] = (b, y, mag * np.exp(1j * th[i])); inj[idx(b)] += y * ys[i][2]
        rp_ = 0.0; rr_ = 0.0                                     # S32 sec 23: model / recorded RES P [MW] (dump mod_resP / mod_recResP)
        for (ri, rnm, rb, rS), (b, I) in zip(S.resmap(), rsrc):  # RES: current angle held against the model's local bus
            sh_ = SHIFT.get(rnm, 0.0) * var.get("rshift", 0.0) + (var.get("bshift", 0.0) * BSPR.get(rnm, 1.0) + var.get("boff", 0.0) if rnm in BURST else 0.0)
            if rnm in rst and RTREC.get(rnm) is not None:            # sec 18: closed-loop named relay
                st_ = rst[rnm]; tr_ = RTREC[rnm]; t_ = S.r[kk]
                if st_["trip"] is None: sh_ = 0.0 if t_ < tr_ - 0.03 else (tr_ - 0.03 - t_)
                else: sh_ = tr_ - st_["trip"]
                if sh_ == 0.0: sh_ = 1e-9
                if vmod and st_["trip"] is None:
                    kh = min(max(int(np.searchsorted(S.r, t_ + sh_)), 0), len(S.r) - 1)
                    dl_ = rdelta(b, kk) if var.get("rfix") else None
                    if dl_ is not None: vdf = S.c[ri + ":VDF"][kk] + dl_     # sec 99: the record's own VDF at t (not held 30 ms before the
                    # recorded trip: the held value + the record's later bus change reset a timer 20 ms short of tripping, v38 R2) + model - reference
                    elif RBASE is not None and ("mod_" + b) in RBASE.files:   # counterfactual delta on the record (model bias cancels)
                        vdf = (abs(S.ph(S.NB.get(b, b.replace("-", "_")), t_)) + abs(vmod[b]) - np.interp(t_, RBASE["t"], RBASE["mod_" + b]) / VB
                               + (S.c[ri + ":VDF"][kh] if var.get("rfix") else S.ch(ri + ":VDF", kh)) - abs(S.ph(S.NB.get(b, b.replace("-", "_")), S.r[kh])))
                    else: vdf = abs(vmod[b]) + (S.c[ri + ":VDF"][kh] if var.get("rfix") else S.ch(ri + ":VDF", kh)) - abs(S.ph(S.NB.get(b, b.replace("-", "_")), S.r[kh]))
                    # S34c sec 86: rfix uses the raw 1 ms VDF as the PSCAD relay does (the 20-sample mean cost R11 Cuenca's 0.1 mV margin)
                    dtr = S.r[kk + 1] - S.r[kk]; P_ = RP[rnm]
                    if os.environ.get("RELAY_DEBUG") and (kk - k0) in (1, 2, 50, 99):
                        print(f"  dbg {t_:.3f} {rnm:14s} bus {b:10s} |Vmod| {abs(vmod[b]):.4f} |Vrec| {abs(S.ph(S.NB.get(b, b.replace('-', '_')), S.r[kh])):.4f} "
                              f"VDFrec {S.ch(ri + ':VDF', kh):.4f} VMFrec {S.ch(ri + ':VMF', kh) if (ri + ':VMF') in S.c else float('nan'):.4f} Vt1 {P_['Vt1']:.4f}")
                    st_["vmf"] = vdf if st_["vmf"] is None else st_["vmf"] + (vdf - st_["vmf"]) * dtr / max(P_["Trel"], dtr)
                    st_["tm"] = st_["tm"] + dtr if st_["vmf"] > P_["Vt1"] else 0.0
                    if os.environ.get("RELAY_DEBUG2") == rnm and (kk - k0) % 20 == 0:   # S34c sec 86: one plant's closed-loop relay trace
                        print(f"  rdbg {t_:.3f} {rnm} sh {sh_:+.3f} kh-r {S.r[kh]:.3f} vdf {vdf:.4f} VDFrec(kh) {S.ch(ri + ':VDF', kh):.4f} "
                              f"Vmod {abs(vmod[b]):.4f} vmf {st_['vmf']:.4f} tm {st_['tm']:.3f} Vt1 {P_['Vt1']:.4f}")
                    if st_["tm"] >= P_["Tt1"] - 1e-9: st_["trip"] = t_
            if var.get("bfrz") and rnm in BURST and S.r[kk] > var["bfrz"]: sh_ = var["bfrz"] - S.r[kk]   # burst plants frozen at r bfrz
            rr_ += (Vm[b] * np.conj(I)).real * SB
            Irec = I * (np.exp(1j * (np.angle(vmod[b]) - np.angle(Vm[b]))) if vmod else 1.0)
            if sh_:                                              # retimed plant: its recorded output from r + shift (> 0 = earlier)
                k2 = min(max(int(np.searchsorted(S.r, S.r[kk] + sh_)), 0), len(S.r) - 1); V2 = S.ph(S.NB.get(b, b.replace("-", "_")), S.r[k2])
                VD, VQ, ID, IQ = (S.ch(ri + f":{q_}", k2) for q_ in ("VD", "VQ", "ID", "IQ"))
                s2 = ((VD * ID + VQ * IQ) - 1j * (VQ * ID - VD * IQ)) * rS / SB
                I = np.conj(s2 / V2) * (np.exp(1j * (np.angle(vmod[b]) - np.angle(V2))) if vmod else np.exp(1j * (np.angle(Vm[b]) - np.angle(V2))))
                if var.get("bfrac") is not None and var.get("bfrz") and rnm in BURST and S.r[kk] > var["bfrz"]:
                    I = I + var["bfrac"] * (Irec - I)            # bfrac: share of the burst step kept
            else: I = Irec
            if var.get("rforce") and rnm in REPT and RTREC.get(rnm) is None and S.r[kk] >= REPT[rnm] + var.get("rfoff", 0.0):
                I = 0j                                               # S33 sec 7: named relay untripped in the record (held), forced at Table 3-3 + rfoff
            if rnm in ast_ and vmod:                                 # S33 sec 6: closed-loop zone aggregate
                st_ = ast_[rnm]; P_ = AP[rnm]; t_ = S.r[kk]; dtr = S.r[kk + 1] - S.r[kk]; bn_ = S.NB.get(b, b.replace("-", "_"))
                dl_ = rdelta(b, kk) if var.get("rfix") else None
                if dl_ is not None: vdf = S.c[ri + ":VDF"][kk] + dl_
                elif RBASE is not None and ("mod_" + b) in RBASE.files:
                    vdf = abs(vmod[b]) - np.interp(t_, RBASE["t"], RBASE["mod_" + b]) / VB + (S.c[ri + ":VDF"][kk] if var.get("rfix") else S.ch(ri + ":VDF", kk))
                else: vdf = abs(vmod[b]) + (S.c[ri + ":VDF"][kk] if var.get("rfix") else S.ch(ri + ":VDF", kk)) - abs(S.ph(bn_, t_))   # sec 87: raw VDF under rfix (the
                # 20-sample mean hid the 1 ms dips that reset the PSCAD stage timers: A3_CAC stage 3 at 77.17 instead of the recorded 78.30)
                st_["vmf"] = vdf if st_["vmf"] is None else st_["vmf"] + (vdf - st_["vmf"]) * dtr / max(P_["Trel"], dtr)
                if os.environ.get("AGG_DEBUG") == rnm and (kk - k0) % 50 == 0:   # S34c sec 87: one aggregate's closed-loop trace
                    print(f"  adbg {t_:.3f} {rnm} vdf {vdf:.4f} VDFrec {S.ch(ri + ':VDF', kk):.4f} Vmod {abs(vmod[b]):.4f} Vrec {abs(S.ph(bn_, t_)):.4f} "
                          f"Vbase {np.interp(t_, RBASE['t'], RBASE['mod_' + b]) / VB if RBASE is not None else float('nan'):.4f} tm {st_['tm']} Vt {P_['Vt']}")
                for q_, x_ in enumerate((st_["vmf"], vdf, vdf)):
                    if st_["tr"][q_] is None:
                        fq_ = var.get(f"at{q_ + 1}.{rnm}")              # S34c sec 91: stage q forced at this time (diagnostic: trips set to
                        if fq_ is not None:                              # another record's times, e.g. PSCAD screen B's)
                            if t_ >= fq_: st_["tr"][q_] = fq_
                            continue
                        st_["tm"][q_] = st_["tm"][q_] + dtr if x_ > P_["Vt"][q_] else 0.0
                        if st_["tm"][q_] >= P_["Tt"][q_] - 1e-9: st_["tr"][q_] = t_
                smod = sum(sh * (1.0 if tr is None else var.get(f"ah{q__ + 1}.{rnm}", 0.0)) for q__, (sh, tr) in enumerate(zip(P_["sh"], st_["tr"])))   # sec 191: ah<q>.<agg> = share of stage q that stays online after its trip
                srec = S.ch(ri + ":STGSH", kk) if (ri + ":STGSH") in S.c else 1.0
                rot = np.exp(1j * np.angle(vmod[b]))
                if srec > 0.05: st_["iu"] = I / srec / rot
                I = (st_["iu"] if st_["iu"] is not None else 0.0) * smod * rot
                ATRIP[rnm] = list(st_["tr"])
            if var.get("resp") and vmod and abs(vmod[b]) > 1e-3:  # sec 29: RES as P / Q control (PSCAD RES_Plant): the recorded S at the
                vr_ = abs(V2) if sh_ else abs(Vm[b])            # model voltage, current scaled by V(record) / V(model), capped at
                I = I * min(vr_ / abs(vmod[b]), var.get("rescap", 1.2))   # rescap x its recorded value (default 1.2)
            if var.get("rres") is not None and S.ch(ri + ":TRIP", k2 if sh_ else kk) > 0.5:   # S32 sec 15: residual (capacitive)
                I = I * var["rres"]                              # current of a tripped plant scaled (0: no residue on the grid)
            if var.get("rtr") and S.r[kk] >= var["rtr"] and rb in RTB.get(int(var.get("rset", 1)), ()): I = 0.0 * I   # option: NE RES trip at r rtr
            if var.get("uvt") and vmod:                          # option: RES undervoltage trip (below the FRT curve), latched
                if abs(vmod[b]) < var["uvt"]: ut[ri] = ut.get(ri, S.r[kk])
                elif ri not in utrip: ut.pop(ri, None)
                if ri in ut and S.r[kk] - ut[ri] >= var.get("uvd", 0.15): utrip.add(ri)
                if ri in utrip: I = 0.0 * I
            if var.get("frt") and vmod:                          # option: grid-code dip support, Iq = frt (0.9 - V) pu, |I| <= 1.1
                v_ = abs(vmod[b]); iq = var["frt"] * max(0.0, 0.9 - v_)
                if iq > 0 and S.ch(ri + ":TRIP", kk) < 0.5:
                    ip = abs(I) * SB / rS; iq = min(iq, np.sqrt(max(0.0, 1.1 ** 2 - ip ** 2)))
                    I = I - 1j * iq * rS / SB * np.exp(1j * np.angle(vmod[b]))   # S34c sec 68: capacitive injection = current LAGGING V by 90 deg (S = V conj(I), Q > 0); was +1j (inductive)
            if var.get("rfg") and vmod and S.ch(ri + ":TRIP", kk) < 0.5 and (not var.get("rfgn") or b in ("ARA", "CYL", "VAL", "CAT", "CAT-S", "N", "NW")):
                # S34c sec 105: fast fault-current injection, Orden TED/749/2020 Annex I 2.3.1 (BOE 1-8-2020 p.62423-62426; SOURCES.md):
                # active when U < Vmin 0.85 pu or an abrupt change > 0.1 pu vs the pre-disturbance mean (50 cycles ~ 1 s); dI1 = K1 (U1i - U1)
                # (K1 2-6, default 3.5; no deadband) added to the pre-disturbance reactive current; total I1 within +-0.9 pu (I1_limU / limL);
                # reactive priority, active current up to the nominal current; active >= 5 s and until U back in range. ti 20 ms, ti + tr 50 ms:
                # instantaneous here (1 ms steps). rfg = K1, rfgdv (activation step), rfgmax (I1 limit), rfgn 1: northern RES only.
                st_ = RFG.setdefault(ri, {"vavg": None, "on": None}); v_ = abs(vmod[b]); dtr = S.r[kk + 1] - S.r[kk]
                rot_ = np.exp(1j * np.angle(vmod[b])); In_ = I / rot_ * SB / rS          # plant current, own base, V-aligned
                if st_["vavg"] is None: st_["vavg"] = v_
                if st_["on"] is None:
                    if v_ < var.get("rfgvmin", 0.85) or abs(v_ - st_["vavg"]) > var.get("rfgdv", 0.1):
                        st_.update(on=S.r[kk], upre=st_["vavg"], iq0=-In_.imag)
                    else: st_["vavg"] += (v_ - st_["vavg"]) * min(1.0, dtr / 1.0)
                if st_["on"] is not None:
                    if S.r[kk] - st_["on"] >= 5.0 and var.get("rfgvmin", 0.85) <= v_ <= 1.1: st_["on"] = None; st_["vavg"] = v_
                    else:
                        lim_ = var.get("rfgmax", 0.9); iq_ = min(lim_, max(-lim_, st_["iq0"] + var["rfg"] * (st_["upre"] - v_)))
                        ip_ = In_.real; ipm_ = np.sqrt(max(0.0, 1.0 - iq_ ** 2)); ip_ = max(-ipm_, min(ipm_, ip_))
                        I = (ip_ - 1j * iq_) * rS / SB * rot_                                # S = V conj(I): Q = V iq (supplied)
            if (var.get("gfm") or var.get("vqc")) and not var.get("_exref") and rnm not in GFMX(var):   # share still connected: named relay (model) or record; aggregates by stage share
                on_ = (1.0 if rst[rnm]["trip"] is None or S.r[kk] < rst[rnm]["trip"] else 0.0) if rnm in rst else (smod if rnm in ast_ and vmod else
                       (S.ch(ri + ":STGSH", kk) if (ri + ":STGSH") in S.c else 1.0) * (0.0 if S.ch(ri + ":TRIP", kk) > 0.5 else 1.0))
                vg_ = vmod[b] if vmod else Vm[b]
                if ri not in GFMS and on_ > 0.02:
                    i0_ = I * SB / rS / on_
                    GFMS[ri] = (Gfm(complex(vg_), complex(i0_), (vg_ * np.conj(i0_)).real, **{k_[4:]: v_ for k_, v_ in var.items() if k_.startswith("gfm_") and k_ != "gfm_x"}), abs(vg_), complex(i0_ / vg_ * abs(vg_)))
                if ri in GFMS:
                    g_, v0_, i0_ = GFMS[ri]
                    if var.get("gfm"):
                        J_, Y_ = g_.src(); f_ = on_ * rS / SB; Ya[idx(b), idx(b)] += Y_ * f_; I = J_ * f_; GFMN.append((ri, b, f_))
                    else:                                        # active power held, reactive current K (V0 - V) added, |I| <= gfm_Imax, whole vector scaled
                        g_.vf = getattr(g_, "vf", v0_); g_.vf += (abs(vg_) - g_.vf) * min(1.0, (S.r[kk + 1] - S.r[kk]) / var.get("vqt", 0.02)); iv_ = complex(g_.pav / max(abs(vg_), 0.5), i0_.imag + var["vqc"] * (g_.vf - v0_)); iv_ *= min(1.0, g_.Imax / max(abs(iv_), 1e-9))
                        I = on_ * iv_ * rS / SB * np.exp(1j * np.angle(vg_))
            inj[idx(b)] += I
            if not (var.get("gfm") and GFMN and GFMN[-1][0] == ri): rp_ += ((vmod[b] if vmod else Vm[b]) * np.conj(I)).real * SB
        for vb_, key_ in (("FR", "vfr"), ("N", "vn"), ("CAT", "vcat")):   # sec 29 diagnostic: reactive current that holds |V| at the record
            if var.get(key_) and vmod:                           # (gain key_ pu current per pu V error): is the border voltage the cause?
                vr_ = abs(S.ph(S.NB.get(vb_, vb_.replace("-", "_")) if vb_ != "FR" else "FR", S.r[kk]))
                inj[idx(vb_)] += 1j * var[key_] * (vr_ - abs(vmod[vb_])) * np.exp(1j * np.angle(vmod[vb_]))
        if var.get("hvq") and vmod:                              # HVDC AC voltage support at Santa Llogaia (CAT), 405 kV set-point:
            v_ = abs(vmod["CAT"]); iq = var["hvq"] / SB * min(1.0, max(0.0, (405.0 / 400.0 - v_) / 0.05))   # current, full 5 % below
            inj[idx("CAT")] += 1j * iq * np.exp(1j * np.angle(vmod["CAT"]))
        for hk_, hv_ in var.items():                               # S34 sec 163: hold.<BUS>=kV ideal reactive source (diagnostic): reactive current
            if hk_.startswith("hold.") and vmod and S.r[kk] >= var.get("holdr", -1e9):   # holdk x (target - |V|) pu, clip +-holdmax Mvar; the Q it needs is dumped
                b_ = hk_[5:]; v_ = abs(vmod[b_]); iq = var.get("holdk", 10.0) * (hv_ / 400.0 - v_)
                iq = max(-var.get("holdmax", 5000.0) / SB, min(var.get("holdmax", 5000.0) / SB, iq)); inj[idx(b_)] += 1j * iq * np.exp(1j * np.angle(vmod[b_]))
                HOLDQ[b_] = iq * v_ * SB
        if var.get("hvqa") and vmod:                             # S34 sec 158: HVDC Spanish terminal in AC voltage control, absorbing side ([FR] p.102:
            v_ = abs(vmod["CAT"]); vs_ = var.get("hvqv", 405.0) / 400.0   # up to 1,200 Mvar with both links); full absorption 5 % above the set-point [inf]
            iq = -var["hvqa"] / SB * min(1.0, max(0.0, (v_ - vs_) / 0.05)); inj[idx("CAT")] += 1j * iq * np.exp(1j * np.angle(vmod["CAT"]))
        if kk == k0 and var.get("init", 0.0):                   # consistent start: EMF angles so that Pe = recorded POUT (the
            for it in range(40):                                 # PMU / 20 ms means lag a moving system by 1-3 deg, sec 118)
                V = np.linalg.solve(Ya, inj); dmax = 0.0
                for i, (b, y, E) in ys.items():
                    Pe = (E * np.conj(y * (E - V[idx(b)]))).real * SB / sb[i]
                    d = 0.7 * (S.ch(i + ":POUT", kk) - Pe) * sb[i] / SB / max(abs(E) * abs(V[idx(b)]) * abs(y), 1e-6)
                    th[i] += d; dmax = max(dmax, abs(d)); inj[idx(b)] += y * E * (np.exp(1j * d) - 1); ys[i] = (b, y, E * np.exp(1j * d))
                if dmax < 1e-5: break
            print(f"  start: EMF angles adjusted ({it + 1} iterations, last step {np.degrees(dmax):.4f} deg); shifts vs record [deg]: "
                  + " ".join(f"{UB[i][:8]} {np.degrees(th[i] - np.angle(E_)):+.1f}" for (b_, E_, y_), i in zip(src, ids)))
        V = np.linalg.solve(Ya, inj); Vb = lambda nm: V[idx(nm)]
        vmod = {nm: V[idx(nm)] for nm in BI}
        for ri_, b_, f_ in GFMN:
            ig_ = GFMS[ri_][0].step(complex(vmod[b_]), S.r[kk + 1] - S.r[kk]); rp_ += (vmod[b_] * np.conj(ig_)).real * f_ * SB
        GFMN.clear()
        if EXST is not None or EXM:                              # S34c sec 77: exc=1 -- terminal V, current (own base), speed per unit
            st_ = {i_: (V[idx(b_)], y_ * (E_ - V[idx(b_)]) * SB / sb[i_], w[i_], E_) for i_, (b_, y_, E_) in ys.items() if i_ in EXCP}
            if EXST is not None: EXST[kk] = st_
            if EXB is not None: EXB[kk] = {nm_: abs(v_) for nm_, v_ in vmod.items()}
            ref_ = EXREF.get(kk, {}) if EXM else {}
            idE_ = lambda I_, E_: (I_ * 1j * np.conj(E_) / abs(E_)).real   # S34c sec 93: d-axis current against the model's own EMF
            for i_, (vt_, it_, w_, ev_) in st_.items():                # (the Xq geometry of eq_ifd swung with P and gave dId of the
                if i_ not in ref_ or i_ not in EXM: continue            # wrong sign: dQ +0.15 with dId -0.13, a positive flux feedback)
                vr_, ir_, wr_, er_ = ref_[i_]; P_ = EXCP[i_]; sv_ = vt_ * np.conj(it_); sr_ = vr_ * np.conj(ir_)
                EXD[i_] = EXM[i_].step(kk, S.r[kk + 1] - S.r[kk], abs(vt_) - abs(vr_),
                                       XC.vc_of(P_, abs(vt_), sv_.real, sv_.imag) - XC.vc_of(P_, abs(vr_), sr_.real, sr_.imag),
                                       sv_.imag - sr_.imag, w_ - wr_, idE_(it_, ev_) - idE_(ir_, er_), None)
            if DUMP is not None and EXM and (kk - k0) % 10 == 0:
                for i_ in EXM:
                    nm_ = XC.NAME.get(EXCP[i_]["P0"], "u").replace("/", "") + "_" + i_[9:-1]
                    DUMP.setdefault("xdE_" + nm_, []).append(EXD.get(i_, 0.0)); DUMP.setdefault("xdref_" + nm_, []).append(EXM[i_].log.get("dref", 0.0))
        if var.get("cl"):
            dtc = S.r[kk + 1] - S.r[kk]
            for b_ in CLB:                                       # bus frequency meters: d(angle)/dt, 20 ms lag (PSCAD freq meter)
                a_ = np.angle(vmod[b_])
                if b_ in CL["ab"]:
                    fr_ = 50.0 + np.angle(np.exp(1j * (a_ - CL["ab"][b_]))) / (2 * np.pi * dtc)
                    CL["fb"][b_] += (fr_ - CL["fb"][b_]) * min(1.0, dtc / 0.02)
                CL["ab"][b_] = a_
            def uf(key, f_, thr_, dly_):                         # latched: below thr for dly s
                if CL["ev"].get(key) is not None: return True
                CL["tm"][key] = CL["tm"].get(key, 0.0) + dtc if f_ < thr_ else 0.0
                if CL["tm"][key] >= dly_ - 1e-9: CL["ev"][key] = float(S.r[kk]); return True
                return False
            for i_ in w:
                if i_.startswith("PumpUnit") and CL["pump"].get(i_) is None and round(abs(UP[i_])) in PUMPTHR:
                    if uf(("pump", i_), CL["fb"][UB[i_]], PUMPTHR[round(abs(UP[i_]))], 0.15): CL["pump"][i_] = kk + 1
            for c_, lst, fb_ in (("ES", LFES, "MAD"), ("PT", LFPT, "PT-N")):
                for j_, (thr_, fr_) in enumerate(lst):
                    if uf((c_, j_), CL["fb"][fb_], thr_, 0.15): CL["ufs"][(c_, j_)] = True
            if CL["ma"] is None and kma is not None and uf("MA", CL["fb"]["MA"], 49.4, 0.05): CL["ma"] = kk + 1
            am_ = abs(np.degrees(np.angle(vmod["MAD"] / Vb("CEW"))))   # DRS two-beat counter (patch_drs.py: 170 / 90 deg, 2 beats)
            want_ = am_ > 170.0 if CL["drs"] in (0, 2) else am_ < 90.0
            CL["drt"] = CL["drt"] + dtc if want_ else 0.0
            if CL["drs"] < 4 and CL["drt"] >= (0.05 if CL["drs"] == 3 else 0.01):
                CL["drs"] += 1; CL["drt"] = 0.0; CL["ev"][("DRS", CL["drs"])] = float(S.r[kk])
                if CL["drs"] == 4 and CL["fr"] is None: CL["fr"] = kk + 1
        if var.get("vff"):                                       # S34 sec 4: load / HVDC laws see a filtered |V| as in PSCAD (bus meter
            vfl = var.setdefault("_vf", {})                      # 20 ms + realpole 20 ms ~ one 40 ms lag, vff = time constant [s])
            for nm_, v_ in vmod.items(): vfl[nm_] = abs(v_) if nm_ not in vfl else vfl[nm_] + (abs(v_) - vfl[nm_]) * min(1.0, (S.r[kk + 1] - S.r[kk]) / var["vff"])
        dt = S.r[kk + 1] - S.r[kk]
        for i, (b, y, E) in ys.items():
            Pe = (E * np.conj(y * (E - V[idx(b)]))).real * SB / sb[i]; PEU[i] = Pe
            if i not in dpm:                                     # sec 29: loss=1: PSCAD's SyncUnit carries a constant loss TMECH w - POUT
                dpm[i] = (Pe - S.ch(i + ":POUT", kk)) if var.get("pmfix", 1.0) else 0.0   # (U4 fit: CEW / CEE 0.0030, Iberian 0.0045-0.0056
                if var.get("loss") and (i + ":TMECH") in S.c:    # pu, D ~ 0, rms 3e-5 pu); without it the model reads it as accelerating torque
                    if var["loss"] >= 3:                         # loss from the steady pre-event window r 76.1-76.4 (a later start is
                        LW0 = S.r[0] + 0.1 if os.environ.get("SCO_EARLY") == "1" else 76.1   # S36 sec 18: B2 records: loss window at the record start
                        ka_ = int(np.searchsorted(S.r, LW0)); sl_ = slice(ka_, int(np.searchsorted(S.r, LW0 + 0.3)))   # not in equilibrium)
                        LOSS3[i] = [0.0, 0, -float(np.mean(S.c[i + ":TMECH"][sl_] * S.c[i + ":Wspd"][sl_] / W0 - S.c[i + ":POUT"][sl_]))]
                        dpm[i] += LOSS3[i][2]
                    elif var["loss"] >= 2:                         # loss 2: Pm = TMECH w - (record mean of TMECH w - POUT over r 76.1-76.4),
                        LW0 = S.r[0] + 0.1 if os.environ.get("SCO_EARLY") == "1" else 76.1; sl_ = slice(int(np.searchsorted(S.r, LW0)), int(np.searchsorted(S.r, LW0 + 0.3)))   # no single-sample model Pe offset
                        dpm[i] = -float(np.mean(S.c[i + ":TMECH"][sl_] * S.c[i + ":Wspd"][sl_] / W0 - S.c[i + ":POUT"][sl_]))
                    else: dpm[i] -= S.ch(i + ":TMECH", kk) * S.c[i + ":Wspd"][kk] / W0 - S.ch(i + ":POUT", kk)
            if var.get("loss", 0) >= 3 and i in LOSS3:       # loss 3: record-mean loss + the model's own Pe - POUT offset averaged over
                if S.r[kk] < S.r[k0] + 0.3: LOSS3[i][0] += Pe - S.ch(i + ":POUT", kk); LOSS3[i][1] += 1   # the first 0.3 s (one
                elif LOSS3[i][1]: dpm[i] = LOSS3[i][0] / LOSS3[i][1] + LOSS3[i][2]; LOSS3[i][1] = 0    # sample is +-100 MW noisy)
            Pm = (pmh[i] if i in pmh else S.ch(i + ":TMECH", kk)) * w[i] + dpm[i]
            if var.get("cefb") and b in ("CEW", "CEE") and (i + ":Wspd") in S.c:   # S33 sec 6: CE speed held to the record
                Pm += var["cefb"] * (S.c[i + ":Wspd"][kk] / W0 - w[i])   # (pu P per pu speed; 2H / cefb = tracking time constant; a 1-sample
                                                                          # loss offset of +-0.003 pu x 50 GVA drifted CE +36 mHz by r 78)
            if b in NUC and var.get("tvc") and S.r[kk] >= var["tvc"]: Pm = 0.0   # PSCAD Ttrip / Ptrip = -P0 / Sbase at r tvc
            if b == "CAT" and var.get("tve") and S.r[kk] >= var["tve"]: Pm = 0.0  # same for E3-CAT (embedded, P0 535)
            if var.get("cegov") is not None and b in ("CEW", "CEE"):   # S34 sec 5: CE primary response instead of the replayed TMECH:
                st_ = CEG.setdefault(i, {"p0": S.ch(i + ":TMECH", k0) * S.c[i + ":Wspd"][k0] / W0 + dpm[i], "w0": w[i], "g": 0.0})
                kes_ = {UB[j]: H[j] * sb[j] for j in H if UB[j] in ("CEW", "CEE")}; sh_ = H[i] * sb[i] / sum(kes_.values())
                R_ = (var["cegov"] + var.get("cedl", 0.0)) * sh_ * 1000.0 / sb[i]   # pu of own base per Hz (FCR + load self-regulation)
                df_ = (w[i] - st_["w0"]) * 50.0                     # Hz since the window start; first-order lag cetg (default 8 s) for FCR,
                st_["g"] += dt * (-(var["cegov"] * sh_ * 1000.0 / sb[i]) * df_ - st_["g"]) / var.get("cetg", 8.0)   # load term instantaneous
                Pm = st_["p0"] + st_["g"] - var.get("cedl", 0.0) * sh_ * 1000.0 / sb[i] * df_
            if var.get("cerep") and b in ("CEW", "CEE"):         # S34 sec 2 (claude-main): CE speed pulled to the REPORT's CE frequency
                Pm += var["cerep"] * (float(np.interp(S.r[kk], *FCE_REP)) / 50.0 - w[i])   # (Fig 1-10 f_CE): what Iberia does if CE
                                                                                            # behaves as measured (diagnostic, not a lever)
            if b in NUC and (var.get("plu") or var.get("opc")):  # steam-valve closing of the Catalan nuclear turbines (sec 118)
                st = vc.setdefault(i, {"m": 1.0, "t": None})
                if st["t"] is None and ((var.get("plu") and Pm - Pe > var["plu"]) or (var.get("opc") and w[i] > var["opc"])):
                    st["t"] = S.r[kk]                            # trigger: power-load unbalance or over-speed
                closed = st["t"] is not None and (S.r[kk] - st["t"] < var.get("vct", 1.0) or (var.get("opc") and w[i] > var["opc"]))
                st["m"] += dt * ((0.0 - st["m"]) / var.get("vtc", 0.15) if closed else (1.0 - st["m"]) / var.get("vto", 5.0))
                Pm *= st["m"]
            a_ = np.angle(V[idx(b)])                             # damper torque against the local bus frequency (option D, pu)
            if i in ab: wb[i] += (1 + np.angle(np.exp(1j * (a_ - ab[i]))) / (W0 * dt) - wb[i]) * dt / 0.02
            else: wb[i] = w[i]
            Dk = var.get("dce", var.get("D", 0.0)) if b in ("CEW", "CEE") else var.get("D", 0.0)   # S32 (claude-mac): dce = D of the CE units
            ab[i] = a_; Pd = Dk * (w[i] - wb[i]); PDU[i] = Pd
            w[i] += dt * (Pm - Pe - Pd) / (2 * H[i]); th[i] += W0 * (w[i] - 1) * dt
            if var.get("emof") and UP[i] in EMB and w[i] * 50 > var["emof"]:   # embedded over-frequency interface trip (delay emd)
                ot[i] = ot.get(i, S.r[kk])
                if S.r[kk] - ot[i] >= var.get("emd", 0.2): off.add(i)
            else: ot.pop(i, None)
            if var.get("e3out") and b == "CAT" and S.r[kk] >= var["e3out"]: off.add(i)   # S34 sec 3: E3-CAT out of the network at r e3out
            if var.get("emuv") and UP[i] in EMB and vmod and abs(vmod[b]) < var["emuv"]:   # S34 sec 3: embedded under-voltage interface
                ut_ = ot.setdefault(("uv", i), S.r[kk])                                    # trip: V below emuv pu for emud s (default 0.15)
                if S.r[kk] - ut_ >= var.get("emud", 0.15): off.add(i)
            elif var.get("emuv"): ot.pop(("uv", i), None)
        if CEW in th and G1 in th:                               # sec 28: model CE slip time (CEW vs G1 +180 deg) and frmod opening
            ac_ = np.degrees(th[CEW] - th[G1]); ac0 = ac_ if ac0 is None else ac0
            if SEP.get("slip") is None and ac_ - ac0 > 180:
                SEP["slip"] = S.r[kk]
                if var.get("frmod") is not None: SEP["open"] = S.r[kk] + var["frmod"]
        out.append((S.r[kk], {i: w[i] * 50 for i in ys}, {nm: abs(Vb(nm)) * VB for nm in ("CAT", "CAT-S", "FR", "N", "ARA", "MAD")},
                    np.angle(Vb("MAD")), tie(Z, Vb), {i: th[i] for i in ys}))
        if DUMP is not None and (kk - k0) % 10 == 0:              # S32 (claude-mac): every 400 kV bus |V| (kV) every 10 ms
            DUMP.setdefault("_t", []).append(S.r[kk])
            for nm in DBUS: DUMP.setdefault(nm, []).append(abs(Vb(nm)) * VB)
            DUMP.setdefault("resP", []).append(rp_)
            for b_ in [k_[5:] for k_ in var if k_.startswith("hold.")]: DUMP.setdefault("holdQ_" + b_, []).append(HOLDQ.get(b_, 0.0))   # Mvar, + = produced
            DUMP.setdefault("tieAC", []).append(0.0 if sep_ else sum(tie(Z, Vb).values()))   # S34 sec 2: AC export Spain -> France [MW] (0 once the ties are open)
            DUMP.setdefault("fIb", []).append(np.nanmedian([w[i_] * 50 for i_ in w if UB[i_] not in CATB + ("CEW", "CEE", "Morocco term")
                                                            and not UB[i_].startswith("PS-")]))   # Iberian median speed [Hz]
            DUMP.setdefault("fCE", []).append(np.nanmean([w[i_] * 50 for i_ in w if UB[i_] in ("CEW", "CEE")]))
            DUMP.setdefault("recFIb", []).append(np.nanmedian([S.c[i_ + ":Wspd"][kk] / W0 * 50 for i_ in w if UB[i_] not in CATB + ("CEW", "CEE", "Morocco term")
                                                               and not UB[i_].startswith("PS-") and (i_ + ":Wspd") in S.c]))
            DUMP.setdefault("recFCE", []).append(np.nanmean([S.c[i_ + ":Wspd"][kk] / W0 * 50 for i_ in w if UB[i_] in ("CEW", "CEE") and (i_ + ":Wspd") in S.c]))
            for (b_, E_, y_), i_ in zip(src, ids):                # S34 sec 4: per-unit EMF angle error replay - record, both
                if i_ in ys:                                      # relative to their own MAD voltage [deg]
                    k_ = "ae_" + i_.replace("(", "").replace(")", "") + "_" + b_.replace(" ", "_")
                    DUMP.setdefault(k_, []).append(np.degrees(np.angle((ys[i_][2] / Vb("MAD")) / (E_ / Vm["MAD"]))))
                    DUMP.setdefault("we" + k_[2:], []).append((w[i_] - S.c[i_ + ":Wspd"][kk] / W0) * 50.0 if (i_ + ":Wspd") in S.c else np.nan)   # speed err Hz
                    DUMP.setdefault("pe" + k_[2:], []).append((PEU.get(i_, np.nan) - S.ch(i_ + ":POUT", kk)) * sb[i_])   # Pe err MW
                    DUMP.setdefault("pm" + k_[2:], []).append(((pmh[i_] if i_ in pmh else S.ch(i_ + ":TMECH", kk)) * w[i_] + dpm.get(i_, 0.0)
                                                              - (S.ch(i_ + ":TMECH", kk) * S.c[i_ + ":Wspd"][kk] / W0 if (i_ + ":TMECH") in S.c else np.nan)) * sb[i_])
            DUMP.setdefault("amc", []).append(np.degrees(np.angle(Vb("MAD") / Vb("CEW"))))   # sec 30: border angle MAD - CEW
            DUMP.setdefault("recAmc", []).append(S.ch("AMC", kk) if "AMC" in S.c else np.nan)                 # (PSCAD OOS / DRS input, AMC)
            DUMP.setdefault("recPfr", []).append(S.ch("PFR", kk) if "PFR" in S.c else np.nan)
            DUMP.setdefault("recResP", []).append(rr_)
            ib_ = [i_ for i_ in ys if UB[i_] not in ("CEW", "CEE", "Morocco term")]   # sec 29: Iberian machine P, model / record [MW]
            DUMP.setdefault("sumPe", []).append(sum(PEU.get(i_, 0.0) * sb[i_] for i_ in ib_))
            DUMP.setdefault("recSumPe", []).append(sum(S.ch(i_ + ":POUT", kk) * sb[i_] for i_ in ib_))
            DUMP.setdefault("sumPm", []).append(sum(((pmh[i_] if i_ in pmh else S.ch(i_ + ":TMECH", kk)) * w[i_] + dpm.get(i_, 0.0)) * sb[i_] for i_ in ib_))
            for i_, b_ in UB.items():                            # sec 29: per-unit model / recorded speed [Hz] and P [pu own base]
                if b_ in ("CEW", "CEE") or b_ in NUC or b_ in ("G1 Almaraz II term", "CAT"):   # S34: + E3-CAT (bus CAT)
                    k_ = b_.split()[0]
                    DUMP.setdefault(f"uw_{k_}", []).append(w.get(i_, np.nan) * 50); DUMP.setdefault(f"upe_{k_}", []).append(PEU.get(i_, np.nan))
                    DUMP.setdefault(f"udp_{k_}", []).append(dpm.get(i_, np.nan)); DUMP.setdefault(f"upd_{k_}", []).append(PDU.get(i_, np.nan))
                    DUMP.setdefault(f"urw_{k_}", []).append(S.c[i_ + ":Wspd"][kk] / W0 * 50 if (i_ + ":Wspd") in S.c else np.nan)
                    DUMP.setdefault(f"urp_{k_}", []).append(S.ch(i_ + ":POUT", kk)); DUMP.setdefault(f"urq_{k_}", []).append(S.ch(i_ + ":QOUT", kk))
                    DUMP.setdefault(f"urt_{k_}", []).append(S.ch(i_ + ":TMECH", kk) if (i_ + ":TMECH") in S.c else np.nan)
    RTRIP.clear(); RTRIP.update({k: v["trip"] for k, v in rst.items()})
    return out, Z

def rec_speed(i, x): return np.interp(x, S.r, S.c[i + ":Wspd"]) / W0 * 50
def rec_V(b, x): q = S.Q[S.NB.get(b, b.replace("-", "_"))]; return np.interp(x, q["t"] - S.A.t0 - S.TSHIFT, q["V"])
def rec_tie(Z, x): return tie(Z, lambda nm: S.ph(S.NB.get(nm, nm.replace("-", "_")) if nm not in ("FR", "FRW") else "FR", x))  # S34 sec 153: split hub (frsplit): no FRW bus in the record
G2 = next(i for i, b in UB.items() if b == "G2 Cat nuclear A term"); G3 = next(i for i, b in UB.items() if b == "G3 Cat nuclear B term")
E3 = next(i for i, b in UB.items() if b == "CAT"); G1 = next(i for i, b in UB.items() if b == "G1 Almaraz II term")
G4 = next(i for i, b in UB.items() if b == "G4 N thermal term"); CEW = next(i for i, b in UB.items() if b == "CEW")
SHOW = [("G2", G2), ("G3", G3), ("E3cat", E3), ("G4 N", G4), ("G1 CAC", G1), ("CEW", CEW)]

def fmad(out):                                                   # model MAD bus frequency [Hz] from its voltage angle (20 ms)
    T = np.array([o[0] for o in out]); a = np.unwrap([o[3] for o in out]); f = 50 + np.gradient(a, T) / (2 * np.pi)
    return T, np.convolve(np.pad(f, (10, 9), mode="edge"), np.ones(20) / 20, mode="valid")

FIG = []; SEP = {}; PEU = {}; LOSS3 = {}; PDU = {}; CEG = {}; CL = {}
CLB = ("PS-CYL", "PS-ARA", "PS-PT", "MAD", "PT-N", "MA")         # S34 sec 7: buses with a frequency meter (build_v2 ufstage inputs)
PUMPTHR = {1049: 49.5, 1017: 49.5, 381: 49.8, 450: 49.7, 438: 49.6, 470: 49.5, 359: 49.3}   # pump P0 -> UF threshold (build_v2)
_LES, _LPT = 25240.0, 5865.0
LFES = [(49.0, 0.040), (48.8, 0.056), (48.6, 0.053), (48.4, 0.051), (48.2, 0.044), (48.0, 0.043), (49.3, 588.0 / _LES)]
LFPT = [(49.0, 315 / _LPT), (48.8, 293 / _LPT), (48.6, 315 / _LPT), (48.4, 323 / _LPT), (48.2, 282 / _LPT), (48.0, 427 / _LPT), (49.2, 218 / _LPT),
        (49.8, -321 / _LPT), (49.5, -575 / _LPT)]
import csv as _csv                                               # S34 sec 2: report CE frequency (Fig 1-10 f_CE) for key cerep
_rows = list(_csv.DictReader(open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "targets_fig1-10.csv"), encoding="utf-8")))
FCE_REP = tuple(np.array(v) for v in zip(*[(float(r_["t_sim_s"]), float(r_["f_CE_Hz"])) for r_ in _rows if r_["f_CE_Hz"] and r_["t_sim_s"]]))
HOLDQ = {}; DUMP = None; DBUS = ["WAN", "WAN-TS", "BAD", "BAD-TS", "CAC", "SCE", "GRA", "MAD", "CYL", "NW", "N", "ARA", "CAT", "CAT-S", "VAL", "SE", "PT-N", "PT-S"]
def _keys_known():                                               # S34 sec 154: a key the model never reads must not pass silently
    import glob as _g, re as _re
    src = "".join(open(f, encoding="utf-8", errors="replace").read() for f in [__file__] + _g.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "*.py")) if os.path.basename(f) in ("fullnet_swing.py", "slip_centre_op.py", "exc_chain.py"))
    px = set(_re.findall(r"""startswith\(\(?['"]([\w-]+\.)['"]""", src)) | set(EXK)
    ks = set(_re.findall(r"""['"]([A-Za-z_][\w.-]*)['"]""", src))   # any quoted name in the model sources (keys are also read via tables / tuples)
    return ks | set(S.LINE), px                                    # LINE: line-scale keys (catfr, nfr, ..) read by table
_KS, _PX = _keys_known()
for v in A.var:
    _vn, _kv = v.split(":", 1); _k = [x.split("=")[0] for x in _kv.split(",") if x]
    _bad = [k for k in _k if k not in _KS and not k.startswith(tuple(_PX))]
    _nx = [k for k in _k if isexc(k) and k not in ("exc",) and "exc" not in _k]
    if _bad or _nx: sys.exit(f"fullnet_swing: variant {_vn}: " + (f"unknown keys {_bad}; " if _bad else "") + (f"exc keys without exc=1 (ignored by the model) {_nx}" if _nx else ""))
for nm, var in ((n_, v_) for n_, v_ in [("base", {})] + [(v.split(":")[0], {kk: float(s) for kk, s in (x.split("=") for x in v.split(":")[1].split(","))}) for v in A.var]):
    DUMP = {} if os.environ.get("FULLNET_DUMP") else None
    out, Z = sim(var); T, fm = fmad(out)
    if ATRIP: print(f"{nm}: aggregates model stage trips 1/2/3: " + "; ".join(f"{k} " + "/".join(("%.2f" % x) if x else "-" for x in v) for k, v in sorted(ATRIP.items())))
    if RTRIP: print(f"{nm}: named relays model / record / report: " + "; ".join(f"{k.split('_')[1]} {('%.2f' % v) if v else '-'}/{RTREC[k]:.2f}/{REPT[k]:.2f}" for k, v in sorted(RTRIP.items(), key=lambda kv: REPT[kv[0]])))
    if DUMP is not None:                                          # model and recorded |V| per bus -> <FULLNET_DUMP>_<variant>.npz
        tt = np.array(DUMP.pop("_t")); rec = {f"rec_{b}": np.array([rec_V(b, x) for x in tt]) for b in DBUS if S.NB.get(b, b.replace("-", "_")) in S.Q}
        np.savez(f"{os.environ['FULLNET_DUMP']}_{nm}.npz", t=tt, **{f"mod_{b}": np.array(v) for b, v in DUMP.items()}, **rec,
                 f_t=T, f_mad=fm, rec_f_t=S.fbus("MAD", A.x0, A.to)[0], rec_f=S.fbus("MAD", A.x0, A.to)[1], **{f"trip_{k}": (v if v else np.nan) for k, v in RTRIP.items()},
                 **{f"rectrip_{k}": (v if v else np.nan) for k, v in RTREC.items()},
                 **{f"atrip_{k}_{q + 1}": (x if x else np.nan) for k, v in ATRIP.items() for q, x in enumerate(v)})   # sec 18: frequency and relay trips
    IBU = [i for i, b in UB.items() if b not in CATB + ("CEW", "CEE", "Morocco term") and not b.startswith("PS-")]
    fib = np.array([np.nanmedian([o[1].get(i, np.nan) for i in IBU]) for o in out])   # median speed of the other Iberian units
    dg = np.array([o[1].get(G2, np.nan) for o in out]) - fib
    j1 = np.searchsorted(T, 80.4); j2 = np.searchsorted(T, 80.75)
    vic = max((o[4]["CAT-FR"] for o in out[j1:j2]), default=np.nan); hen = max((o[4]["FR-N"] for o in out[j1:j2]), default=np.nan)
    mx = np.nanmax(np.abs(dg[np.searchsorted(T, 80.2):])) if len(T) and T[-1] > 80.2 else np.nan
    ag = np.degrees(np.unwrap([o[5].get(G2, np.nan) - o[5].get(G1, np.nan) for o in out])); ag -= ag[0]   # rotor angle vs G1 (Almaraz)
    a3 = np.degrees(np.unwrap([o[5].get(G3, np.nan) - o[5].get(G1, np.nan) for o in out])); a3 -= a3[0]
    slip = max(np.nanmax(np.abs(ag)), np.nanmax(np.abs(a3)))
    ac = np.degrees(np.unwrap([o[5].get(CEW, np.nan) - o[5].get(G1, np.nan) for o in out])); ac -= ac[0]   # CE vs Iberia (G1)
    tce = next((T[j] for j in range(len(T)) if ac[j] > 180), None)
    print(f"\n{nm:10s}: G2 / G3 rotor angle vs G1: max {np.nanmax(np.abs(ag)):4.0f} / {np.nanmax(np.abs(a3)):4.0f} deg, end {ag[-1]:+5.0f} / {a3[-1]:+5.0f};"
          f" f(G2) - f(Iberian units) end {dg[-1]:+5.2f} Hz -> {'IN STEP' if slip < 180 else 'POLE SLIP'}; CE vs Iberia +180 deg at "
          f"{'r %.2f' % tce if tce else 'never (no CE slip: not the report)'}" + (f"; ties open (frmod) r {SEP['open']:.2f}" if SEP.get("open") else ""))
    print(f"{'':12s}max |f(G2) - f(Iberian units)| r 80.2-{A.to:g} {mx:5.2f} Hz; first back-swing "
          f"r 80.4-80.75 max export CAT-FR {vic:5.0f} / N-FR {hen:5.0f} MW (report Vic +2,180, Hernani + Arkale +2,600)")
    if var.get("cl"):                                            # S34 sec 7: model event times vs the record
        def rt_(ch_, thr_=0.5):
            if ch_ not in S.c: return None
            j_ = np.flatnonzero(S.c[ch_][k0:k1] > thr_); return float(S.r[k0 + j_[0]]) if len(j_) else None
        pe_ = []
        for i_ in sorted(i for i in UB if i.startswith("PumpUnit")):
            s_ = np.hypot(S.c[i_ + ":POUT"][k0:k1], S.c[i_ + ":QOUT"][k0:k1]); j_ = np.flatnonzero(s_ < 0.02)
            rec_ = float(S.r[k0 + j_[0]]) if len(j_) and s_[0] >= 0.02 else None
            mod_ = CL["ev"].get(("pump", i_))
            pe_.append(f"{UB[i_]}({abs(UP[i_]):.0f}) {('%.2f' % mod_) if mod_ else '-'}/{('%.2f' % rec_) if rec_ else ('on' if s_[0] >= 0.02 else 'off')}")
        lf_ = " ".join(f"{c_}{thr_:g} {CL['ev'][(c_, j_)]:.2f}" for c_, lst in (("ES", LFES), ("PT", LFPT)) for j_, (thr_, fr_) in enumerate(lst) if CL["ev"].get((c_, j_)))
        print(f"{'':12s}cl events model / record: pumps " + "; ".join(pe_))
        print(f"{'':12s}  Morocco tie {('%.2f' % CL['ev']['MA']) if CL['ev'].get('MA') else '-'} / {rt_('BRKMA')}; DRS beats "
              + " ".join(f"{CL['ev'][('DRS', q_)]:.2f}" for q_ in (1, 2, 3, 4) if CL["ev"].get(("DRS", q_))) + f" (record DS1 {rt_('DS1')} DR1 {rt_('DR1')} DS2 {rt_('DS2')} DR2 {rt_('DR2')});"
              + f" France ties {('%.2f' % S.r[CL['fr']]) if CL['fr'] is not None and CL['fr'] < len(S.r) else '-'} / {rt_('BRKFR')}; LFDD {lf_}")
    FIG.append((nm, T, np.array([o[1].get(G2, np.nan) for o in out]), fib, np.array([o[2]["CAT"] for o in out]), max(np.nanmax(np.abs(ag)), np.nanmax(np.abs(a3)))))
    if A.quiet and nm != "base": continue
    print("   r    | f model/PSCAD: " + " ".join(f"{s:>12s}" for s, _ in SHOW) + " |  fMAD | V kV model/PSCAD: CAT  CAT-S  FR  N  ARA  MAD | CAT-FR  N-FR MW model/PSCAD")
    for x in np.arange(A.x0 + A.dt, A.to - 1e-9, A.dt):
        j = min(int(np.searchsorted(T, x)), len(out) - 1); o = out[j]; rt = rec_tie(Z, x)
        f_ = " ".join(f"{o[1].get(i, np.nan):5.2f}/{rec_speed(i, x):5.2f}" for _, i in SHOW)
        v_ = " ".join(f"{o[2][b]:3.0f}/{rec_V(b, x):3.0f}" for b in ("CAT", "CAT-S", "FR", "N", "ARA", "MAD"))
        t_ = " ".join(f"{o[4][b]:5.0f}/{rt[b]:5.0f}" for b in ("CAT-FR", "FR-N"))
        print(f"  {x:6.2f} | {f_} | {fm[j]:5.2f} | {v_} | {t_}")

if A.fig:                                                        # sec 118: one panel per quantity, PSCAD record = black dashed
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(10, 7.5), sharex=True); T0 = FIG[0][1]
    ibr = np.array([np.nanmedian([rec_speed(i, x) for i in UB if UB[i] not in CATB + ("CEW", "CEE", "Morocco term") and not UB[i].startswith("PS-")]) for x in T0])
    ax[0].plot(T0, [rec_speed(G2, x) for x in T0], "k--", lw=1.6, label="PSCAD r1a: G2 (Catalan nuclear)")
    ax[0].plot(T0, ibr, color="0.55", ls="--", lw=1.4, label="PSCAD r1a: other Iberian units (median)")
    ax[1].plot(T0, [rec_V("CAT", x) for x in T0], "k--", lw=1.6, label="PSCAD r1a")
    for nm, T, g2, fb, vc, sl in FIG:
        lab = f"offline {nm} ({'in step' if sl < 180 else 'pole slip'}, max {sl:.0f} deg)"
        l, = ax[0].plot(T, g2, lw=1.2, label=lab); ax[1].plot(T, vc, lw=1.2, color=l.get_color(), label=lab)
    ax[0].set_ylabel("speed [Hz]"); ax[0].set_ylim(47.5, 53.5); ax[0].legend(fontsize=7.5, loc="upper left")
    ax[1].set_ylabel("CAT 400 kV [kV]"); ax[1].set_ylim(0, 450); ax[1].legend(fontsize=7.5, loc="lower left")
    for x in ax: x.grid(alpha=0.3)
    ax[1].set_xlabel("report time [s after 12:32:00]"); ax[0].set_title(f"Whole-network swing model vs PSCAD ({A.run}) and levers")
    fig.tight_layout(); fig.savefig(A.fig, dpi=110); print(A.fig)
