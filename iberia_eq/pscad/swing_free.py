"""Free-running phasor model of the France swing (RUNLOG sec 49, agent claude-paper). Only the start state (r 76.3) and the clock-driven inputs come from
a PSCAD record; tie flow, machines, exciters, renewable output, load response and (option relays=1) the plant relays are computed.
It replaces fullnet_swing.py for questions that change the tie or the losses: that model replays renewable P / Q and mechanical power from the record.
usage: python iberia_eq/pscad/swing_free.py <run> [--var "name:key=val,..." ...] [--to 81.4] [--par 3] [--out <dir>]      env PSCAD_RUNS, PSCAD_CASES
keys (new start load flow with the same unit powers for any network change):
  cat / nfr / cew [ohm]  CAT-FR, FR-N, L_CEW reactance (default as built)          lx.<line>=s  scale of any line
  split=x,frl=y [ohm]    two French buses: each tie end x to CEW, y between them     res=f   scale of every plant's order (1.0385 = design 0.9 pu)
  p.<unit label>=pu      unit power at the start (pu of Sbase); p.scale=MW spread over the Iberian units (negative = less)
  ff=0/1  filter of tripped plants off / on (default on as built)      bq=<exp> load Q exponent (6)   ap=<exp> load P exponent (0.8)  kf=<%/Hz> load frequency dependence
  ms=s     transient strength (1/X', 1/X'') of the Iberian units, diagnostic only
  nl=MW    net load increase in Spain, spread over the loads (rooftop PV that disconnects), ramp r nla (77.5) to nlb (79.0); nlq=1 raises the Q load with it (as PVF_* does in PSCAD)
  sched=f                plant losses at the measured times (Fig 3-7b), f = scale; sdt=s shift; xl=MW extra loss built up over r 77.3-78.6
  dt.<plant or zone>=s   shift of that plant's recorded trips          relays=1  plant relays from the model voltage (thresholds of the build)
  marec=1  Morocco tie opens when it did in the PSCAD record (reference run for swing_free_pred.py)
  es=s  reactance scale of all Iberian corridors
  kae=v  exciter gain of the ten equivalent units (2 as built)     xc=s  scale of the reactive droop (XCc) of the ten equivalent units
  ma1=Hz,ma2=Hz  two Moroccan circuits as in the report, 50 ms delay (mat=1: at the reported times)
  cab=s  the cable charging fades over this time BEFORE the Morocco tie opens (fault of patch_macable.py, RUNLOG sec 81; 0 = correct)
  pslo=pu lower PSS limit of the Moroccan unit (0.03 as built)      columns PMA / QMA: Spain to Morocco at the Spanish shore, charging included
  fro=r  France tie opens (record of the run)   nuc=1  nuclear under-frequency trips as built, tn.<RT_1|RT_2|RT_3>=r fixed times, wf.<label>=Hz other threshold, disc=1 with the generator breaker   knee=v  core knee (1.17)
  bend=<x> load P exponent 0.8 below x times the starting voltage and ap above it, one fixed law
  ap.BUS=<exp> load P exponent of one bus, e.g. ap.CAT=1
  xp=MW, xq=Mvar  test only: extra Iberian demand from r xr (83.2) over 0.2 s, to separate the effect of MW and Mvar on frequency and voltage
  pb=MW  voltage band of patch_pv2.py from the model voltage (v0 per bus in env PV2_V0 as json; pbo=kV shift, pbw=kV width); needs a record with PV2s_* channels
  pbt=s    the band's loss at a bus follows its pick-up at no more than all of it in this time (spread of relay delays; 0 = at once)
  ptdg=MW  timed loss of Portuguese embedded generation at r 81.0 (1,073 as built; 0 = only the frequency relays, 896 MW)
  late=f timed losses after r 79.98 times f, late2=f those after r lcut (80.9)   uf=Hz,ufd=s  every other Iberian unit leaves the grid at under-frequency (diagnostic), ufs=1 staggered, ufm=MVA only units of this size or larger, ud.<label>=1 only the named units (nuclear: breaker opens with their trip)
  ma=Hz  threshold of the Moroccan under-frequency relay (49.4)      kiq=s  slow reactive control of the units (0 = frozen)      core=s  saturation scale
  h.ce=s  inertia scale of the French equivalent       ka.<label>=v exciter gain       noclock=1  no clock-driven steps after the start"""
import argparse, copy, math, os, re, sys, warnings, xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
warnings.filterwarnings("ignore"); H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
SB, WB = 100.0, 2 * np.pi * 50; ZB = 400.0 ** 2 / SB
UBUS = {"RT_4": "G4 N thermal term", "RT_5": "G5 N hydro term", "RT_1": "G1 Almaraz II term", "RT_2": "G2 Cat nuclear A term", "RT_3": "G3 Cat nuclear B term", "RT_6": "G6 SW CCGT term", "RT_7": "G7 E CCGT term",
        "RT_8": "G8 PT conventional term", "RT_9": "Morocco term", "RT_10": "NW", "RT_11": "N", "RT_12": "CYL", "BRKE3": "CAT", "RT_16": "VAL", "RT_14": "BAD", "RT_13": "SCE", "RT_15": "WAN", "RT_17": "CEW", "RT_18": "CEE"}
V97 = {"BRKG4": "RT_4", "BRKE1NW": "RT_10", "BRKG8": "RT_8", "RT_4": "RT_5", "RT_5": "RT_6", "RT_6": "RT_7", "RT_7": "RT_9", "RT_8": "RT_11", "RT_9": "RT_12", "RT_10": "RT_13", "RT_11": "RT_14", "RT_12": "RT_15", "RT_13": "RT_16", "RT_14": "RT_17", "RT_15": "RT_18"}
def v80lab(calls):
    """v97 (unit breakers, patch_v97.py) renumbers the unit labels: give every call its v80 label, so that all tables here keep their keys. Other builds: unchanged."""
    return [[V97.get(x[0], x[0])] + list(x[1:]) for x in calls] if any(x[0] == "BRKG4" for x in calls) else calls
PBUS = {"R9_Cadiz": "WAN-TS", "R6_Sevilla": "WAN-TS"}            # completed from the build log map below
PB = {"CAT_S": "CAT-S", "PS_ARA": "PS-ARA", "PS_CYL": "PS-CYL", "PS_PT": "PS-PT", "PT_N": "PT-N", "PT_S": "PT-S", "MA_B": "MA-B", "BAD_TS": "BAD-TS", "WAN_TS": "WAN-TS", "Morocco_term": "Morocco term"}
HDR = "Sbase Vbase VbaseLN Ibase H P0 Q0 V0 Ph0 Vctl Tstart Pmec Kgov Tgov GovLim KA KF TF Ttrip Ptrip XCc Kdrp Kiq XmD XmD1 XmD2 XmQ XmQ1 XmQ2 XmP PSSK PSSTw PSST1 PSST2 PSST3 PSST4 ExTA MTq01 ExTB ExTC Krt1 Trt IRmp Uelq Kuel Wuf Tuf Wof Tof".split()
PHDR = "Sbase Vbase VbaseLN Ibase H P0 Q0 V0 Ph0 Vctl Tstart Pmec Kgov Tgov GovLim KA KF TF Ttrip Ptrip PSSK PSSTw PSST1 PSST2 PSST3 PSST4 ExTA ExTB ExTC Uelq Kuel".split()
RHDR = "Pref Force Trip Sbase Kv Ki Lf Cf Rf Kmod Kpf CarrPh Imax RampLim Vt1 Tt1 Vt2 Tt2 Vt3 Tt3 Nsub Share1 Share2 Share3 MeasSide Qmode Vset Tforce Trel".split()
def fl(x):
    try: return float(x)
    except ValueError: return x
def case_of(run):
    l = [x for x in open(os.path.join(os.environ["PSCAD_RUNS"], run, "run.log"), encoding="utf-8", errors="replace") if "work:" in x][-1]
    return re.split(r"[\\/]", l.split("work:")[1].split()[0])[-1]
def prep(run, r0=76.2):
    """Start state and clock-driven inputs of a record; cached next to nothing (returned)."""
    import pandapower as pp; from legacy_out import load; from pmu import pmu
    case = os.path.join(os.environ["PSCAD_CASES"], case_of(run)); B = case + "/v2.gf81_x86/"
    s = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); mp = open(B + "v2.map", encoding="latin-1").read()
    cl = lambda n: [[v.strip() for v in x.split(",")] for x in re.findall(rf"CALL {n}\((.*?)\)\s*\n", s, flags=re.S)]
    ci = {}                                                      # instance numbers differ between builds: the channel index follows the order of the CALLs (RUNLOG sec 64)
    for q_ in re.finditer(r'name="[^"]*?((?:SyncUnit|PumpUnit|RES_Plant)\(\d+\))[^"]*"[^>]*?index="(\d+)"', open(os.path.join(os.environ["PSCAD_RUNS"], run, "v2.infx"), encoding="latin-1").read()): ci[q_[1]] = min(int(q_[2]), ci.get(q_[1], 10 ** 9))
    od = lambda d: sorted((u_ for u_ in ci if u_.startswith(d + "(")), key=ci.get)
    X = {}
    for u in ET.parse(case + "/v2.pscx").getroot().iter("User"):
        if (u.get("defn") or "").endswith("pi_section"): p = {q.get("name"): q.get("value") for q in u.iter("param")}; X[p["Name"]] = WB * float(p["Lp1"].split()[0])
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; dt = t[1] - t[0]; k0 = int(np.searchsorted(r, r0)); w = slice(k0 - 10, k0 + 10); m = lambda n: float(np.mean(c[n][w]))
    V0 = {}
    for b in sorted({n[2:-3] for n in c if n.startswith("V_") and n.endswith("[1]")}):
        z = slice(k0 - 100, k0 + 101); q = pmu(t[z], *(c[f"V_{b}[{i}]"][z] for i in (1, 2, 3)), cycles=3, rate=1 / dt); tc = q["t"] - 12 - (0.06 - dt) / 2; ok = np.isfinite(q["V"]) & np.isfinite(q["ang"])
        V0[PB.get(b, b)] = np.interp(r0, tc[ok], q["V"][ok]) / 400 * np.exp(1j * np.interp(r0, tc[ok], np.unwrap(q["ang"][ok])))
    U = []
    for u, a in list(zip(od("SyncUnit"), v80lab(cl("SyncUnitDyn")))) + list(zip(od("PumpUnit"), cl("PumpUnitDyn"))):
        pump = u.startswith("P"); d = {k: fl(v) for k, v in zip(PHDR if pump else HDR, a[1:])}
        if pump:
            d.update(XCc=0.0, Kdrp=0.0, Kiq=0.0, XmD=1.79, XmD1=0.169, XmD2=0.135, XmQ=1.71, XmQ1=0.228, XmQ2=0.2, MTq01=0.85, Krt1=0.0, Trt=0.0, IRmp=1.0, Wof=1e9, Tof=1.0, Wuf=0.0, Tuf=1.0)
            bus = {-1049.0: "PS-CYL", -1017.0: "PS-ARA"}.get(d["P0"], "PS-PT")
        else: bus = UBUS[a[0]]
        P = np.asarray(c[u + ":POUT"], float); zz = (np.abs(P) < 1e-3) & (np.abs(np.asarray(c[u + ":QOUT"], float)) < 1e-3) & (r > r0 + 0.1) & (d["Sbase"] < 4e4); off = np.flatnonzero(zz & (np.convolve(zz, np.ones(100), "full")[99:] > 99)); w1 = np.asarray(c[u + ":Wspd"], float) / WB
        U.append(dict(d, lab=(a[0] if not pump else f"PU{len(U)}"), pump=pump, bus=bus, P=m(u + ":POUT"), Q=m(u + ":QOUT"), Tm=float(np.mean(c[u + ":TMECH"][k0 + 40:k0 + 60] - c[u + ":DPGOV"][k0 + 40:k0 + 60])) + m(u + ":DPGOV"), DPG=m(u + ":DPGOV"), w=m(u + ":Wspd") / WB, DVR=0.0 if pump else m(u + ":DVR"),
                      QERR=m(u + ":QERR") if u + ":QERR" in c else 0.0, toff=float(r[off[0]]) if len(off) else 1e9))
    blog = {}
    import glob
    for f in glob.glob(os.path.join(H_, "build_*.out")) + glob.glob(os.path.join(os.environ["PSCAD_CASES"], "w36/iberia_eq/pscad", "build_v71F6c.out")):
        for g in re.finditer(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)", open(f, encoding="utf-8", errors="replace").read()): blog[g.group(1)] = g.group(2)
    g1 = np.arange(r0, r[-1], 0.002); ix = np.clip(np.searchsorted(r, g1), 0, len(r) - 1); R = []
    drv = lambda n: np.asarray(c[n], float)[ix] if n in c else np.ones(len(g1))
    for u, a in zip(od("RES_Plant"), cl("RES_PlantDyn")):
        d = {k: fl(v) for k, v in zip(RHDR, a)}; nm = a[2][2:]; bus = blog[nm]; sh = drv(u + ":STGSH") * (drv(u + ":TRIP") < 0.5)
        rf = drv("RF_N") if bus in ("CYL", "ARA") else drv("RF_S") if bus in ("BAD", "BAD-TS", "WAN", "WAN-TS", "GRA", "CAC", "SCE", "SE") else np.ones(len(g1))
        p = float(np.mean(c[u + ":VD"][w] * c[u + ":ID"][w] + c[u + ":VQ"][w] * c[u + ":IQ"][w])); q = float(np.mean(c[u + ":VD"][w] * c[u + ":IQ"][w] - c[u + ":VQ"][w] * c[u + ":ID"][w]))
        sg = np.asarray(c[u + ":STGSH"], float); live = sg[k0] > 0.01 and c[u + ":TRIP"][k0] < 0.5
        if live: q = d["Kpf"] * p                                 # 20 ms mean of Q carries switching ripple; the control holds Kpf x P
        z_ = np.flatnonzero((c[u + ":TRIP"] > 0.5) & (r > r0)); z_ = z_[(z_ > z_[0] + 300)] if len(z_) else z_
        bl = float(np.mean((c[u + ":VD"][z_] * c[u + ":IQ"][z_] - c[u + ":VQ"][z_] * c[u + ":ID"][z_])) / np.mean(c[u + ":VD"][z_] ** 2 + c[u + ":VQ"][z_] ** 2)) if len(z_) > 50 else 0.07
        R.append(dict(d, name=nm, bl=bl, bus=bus, p=p, q=q, sh=sh, rf=rf / rf[0], trip0=float(c[u + ":TRIP"][k0]) > 0.5))
    net = pp.from_pickle(os.path.join(H_, "catsplit_net_ls25.p"))
    # French machines: 50 GVA base, so POUT / QOUT are too coarse; the recorded border flow at FR gives V_CEW, the machine powers follow (RUNLOG sec 49)
    sf_ = (m("PFR") + 1j * m("QFR")) / SB; vf_ = V0["FR"]; zw_, ze_ = (X[k_] * (0.01 + 1j) / ZB for k_ in ("L_CEW", "L_CEE")); if_ = np.conj(sf_ / vf_); vw_ = vf_ - zw_ * if_; V0["CEW"] = vw_
    ce = {u["lab"]: u for u in U if u["lab"] in ("RT_17", "RT_18")}; pe_ = ce["RT_18"]["P"] * ce["RT_18"]["Sbase"] / SB; V0["CEE"] = vw_ * np.exp(1j * np.arcsin(pe_ * abs(ze_) / abs(vw_) ** 2)); ie_ = (V0["CEE"] - vw_) / ze_
    for l_, v_, i_ in (("RT_18", V0["CEE"], ie_), ("RT_17", vw_, -(if_ + ie_))):
        s_ = v_ * np.conj(i_) * SB / ce[l_]["Sbase"]; ce[l_]["Tm"] += s_.real - ce[l_]["P"]; ce[l_]["P"], ce[l_]["Q"] = s_.real, s_.imag
    V0.pop("MA-B", None)                                         # behind 1.8 ohm: its recorded phasor is too coarse for a branch flow, so it is solved
    core = {}                                                    # transformer saturation (patch_core.py): rating per bus, MVA
    for b_, m_ in re.findall(r"F_(\w+)\)\)\*([\d.]+)\*TCI", s): core[PB.get(b_, b_)] = core.get(PB.get(b_, b_), 0.0) + float(m_)
    rec = {b: None for b in ("CAR", "WAN", "MAD", "CAT", "N", "FR", "SE")}
    for b in rec:
        z = np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float) ** 2 for i in (1, 2, 3))); rec[b] = np.convolve(z, np.ones(20) / 20, "same")[ix]
    sync = [u for u in od("SyncUnit")]; mw = [i for i, u in enumerate(U) if not u["pump"] and u["lab"] not in ("RT_17", "RT_18", "RT_9") and u["bus"] not in ("G8 PT conventional term",)]
    fr = np.sum([np.asarray(c[sync[i] + ":Wspd"], float)[ix] * U[i]["H"] * U[i]["Sbase"] for i in mw], 0) / sum(U[i]["H"] * U[i]["Sbase"] for i in mw) / WB * 50
    pf = np.convolve(np.asarray(c["PFR"], float), np.ones(20) / 20, "same")[ix]
    ma = np.flatnonzero((np.asarray(c["BRKMA"]) > 0.5) & (r > r0)) if "BRKMA" in c else []
    return dict(run=run, r0=r0, core=core, g=g1, X=X, V0=V0, U=U, R=R, net=net, rec=rec, f=fr, pf=pf, PB={PB.get(b_, b_): (drv("PVF_" + b_), drv("PV2s_" + b_)) for b_ in "ARA BAD CAC CAT CYL GRA MAD N NW SCE SE VAL WAN".split()} if "PV2s_MAD" in c else {}, PVM=drv("PVF_MAD"), PVC=drv("PVF_CAT"), MHV=drv("MHV"), tma=float(r[ma[0]]) if len(ma) else 1e9)
# frequency relays exactly as build_v2.py: (signal, meter bus, threshold Hz, delay s, share of country load shed, minus = extra load)
LES, LPT = 25240.0, 5865.0
FREL = [("P0", "PS-CYL", 49.5, .15, 0), ("P1", "PS-ARA", 49.5, .15, 0)] + [(f"P{j}", "PS-PT", h, .15, 0) for j, h in ((2, 49.8), (3, 49.7), (4, 49.6), (5, 49.5), (6, 49.3))] \
     + [("ES", "MAD", h, .15, q) for h, q in ((49.0, .040), (48.8, .056), (48.6, .053), (48.4, .051), (48.2, .044), (48.0, .043), (49.3, 588 / LES))] \
     + [("PT", "PT-N", h, .15, q / LPT) for h, q in ((49.0, 315), (48.8, 293), (48.6, 315), (48.4, 323), (48.2, 282), (48.0, 427), (49.2, 218), (49.8, -321), (49.5, -575))] + [("MA", "MA", 49.4, .05, 0)]
SEr = math.sqrt(0.10 * 4.18 / (0.03 * 3.14)); SEA = (4.18 - SEr * 3.14) / (1 - SEr); SEb = 0.10 * 4.18 / (4.18 - SEA) ** 2
SE = lambda v: np.where(v > SEA, SEb * (v - SEA) ** 2 / np.maximum(v, 1e-6), 0.0)
def FEX(i): return np.where(i <= 0, 1.0, np.where(i <= .433, 1 - .577 * i, np.where(i <= .75, np.sqrt(np.maximum(.75 - i * i, 0)), np.where(i <= 1, 1.732 * (1 - i), 0.0))))
def ybus(D, var, order):
    net = D["net"]; n = len(order); ix = {b: i for i, b in enumerate(order)}; nm = net.bus.name; Y = np.zeros((n, n), complex); T = {}; T["_br"] = []
    def br(a, b, z, ysh=0j): y = 1 / z; i, j = ix[a], ix[b]; T["_br"].append((i, j, z.real, z.imag, ysh.imag)); Y[i, i] += y + ysh; Y[j, j] += y + ysh; Y[i, j] -= y; Y[j, i] -= y
    for _, l in net.line.iterrows():
        a, b = nm[l.from_bus], nm[l.to_bus]; z = (l.r_ohm_per_km + 1j * l.x_ohm_per_km) * l.length_km / l.parallel
        f = var.get("lx." + l["name"], 1.0)
        if not ({a, b} & {"MA", "MA-B", "BAD-TS", "WAN-TS", "FR"}): f *= var.get("es", 1.0)      # all Iberian corridors
        if l["name"] == "CAT-FR": f = var.get("cat", D["X"]["L11"]) / z.imag
        if l["name"] == "FR-N":
            f = var.get("nfr", D["X"]["L17"]) / z.imag
            if "split" in var: a, b = ("FRW" if a == "FR" else a), ("FRW" if b == "FR" else b)
        ysh = 1j * WB * l.c_nf_per_km * 1e-9 * l.length_km * l.parallel * ZB / 2; br(a, b, z * f / ZB, ysh); T[l["name"]] = (ix[a], ix[b], ZB / (z * f), ysh)
    for _, tr in net.trafo.iterrows():
        zk = tr.vk_percent / 100 * SB / tr.sn_mva; rk = tr.vkr_percent / 100 * SB / tr.sn_mva; br(nm[tr.hv_bus], nm[tr.lv_bus], (rk + 1j * math.sqrt(zk * zk - rk * rk)) / tr.parallel)
    zw = var.get("cew", D["X"]["L_CEW"]) * (0.01 + 1j) / ZB; ze = D["X"]["L_CEE"] * (0.01 + 1j) / ZB
    if "split" in var:
        zs = var["split"] * (0.01 + 1j) / ZB; br("FR", "CEW", zs); br("FRW", "CEW", zs)
        if var.get("frl"): br("FR", "FRW", var["frl"] * (0.01 + 1j) / ZB)
    else: br("FR", "CEW", zw)
    br("CEW", "CEE", ze); return Y, T
def simulate(D, var, r1=81.4, dt=0.002):
    U, R, g = D["U"], D["R"], D["g"]; net = D["net"]; order = list(net.bus.name) + ["CEW", "CEE"] + (["FRW"] if "split" in var else []); ix = {b: i for i, b in enumerate(order)}; n = len(order)
    base = [b for b in order if b != "FRW"]; ub = np.array([ix[u["bus"]] for u in U]); kb = np.array([u["Sbase"] for u in U]) / SB; a = lambda k: np.array([float(u[k]) for u in U])
    rb = np.array([ix[x["bus"]] for x in R]); rS = np.array([x["Sbase"] for x in R]) / SB
    # --- recorded start state on the network as built -> loads per bus
    Yb, _ = ybus(D, {}, base); nb = len(base); V = np.zeros(nb, complex); known = [i for i, b in enumerate(base) if b in D["V0"]]; unk = [i for i in range(nb) if i not in known]
    for i in known: V[i] = D["V0"][base[i]]
    for i in unk: V[i] = V[ix["FR"]]
    I = lambda Vx: sum_at(ub, np.conj((a("P") + 1j * a("Q")) * kb / Vx[ub]), nb)
    for _ in range(60): V[unk] = np.linalg.solve(Yb[np.ix_(unk, unk)], (I(V) - Yb[:, known] @ V[known])[unk])
    Ires = sum_at(rb, np.conj(np.array([(x["p"] + 1j * x["q"]) for x in R]) * rS / V[rb]), nb); SL = V * np.conj(I(V) + Ires - Yb @ V)      # load drawn at each bus, pu
    Vs = np.abs(V); L = net.load; nm = net.bus.name; hv = np.zeros(n); hv[ix["CAT"]] = 1000.0 / SB; ld = np.zeros(n, complex); ld[:nb] = SL; ld -= hv
    ql = np.zeros(n)
    for _, l in L.iterrows():
        if l["name"].startswith("Load "): ql[ix[nm[l.bus]]] += l.q_mvar / SB * min(1.6, (Vs[l.bus] / net.res_bus.vm_pu[l.bus]) ** 6)
    ql = np.where(np.abs(ld.real) > 1e-2, ql, 0); qz = ld.imag - ql; vs = np.ones(n); vs[:nb] = Vs; cty = np.array([2 if b.startswith("PT") else 3 if b in ("MA", "MA-B", "Morocco term") else 1 if b in ("CAT", "CAT-S") else 0 for b in order])
    # --- new start load flow for this variant (unit powers kept, terminal voltages kept, CEW takes the balance)
    P = a("P").copy(); lab = [u["lab"] for u in U]; ib = np.array([not u["pump"] and u["lab"] not in ("RT_17", "RT_18", "RT_9") for u in U])
    for k, v in var.items():
        if k.startswith("p.") and k[2:] in lab: P[lab.index(k[2:])] = v
    if "p.scale" in var: P[ib] += var["p.scale"] * (P * kb)[ib] / (P * kb)[ib].sum() / SB / kb[ib]
    fr_ = var.get("res", 1.0); pr = np.array([x["p"] for x in R]) * fr_; qr = np.array([x["q"] for x in R]) * np.where([x["trip0"] for x in R], var.get("ff", 1.0), fr_); alive = np.array([not x["trip0"] for x in R]); pr = np.where(alive, pr, 0)
    Y, T = ybus(D, var, order); V2 = np.ones(n, complex); V2[:nb] = V; V2[ix["FRW"] if "split" in var else 0] = V[ix["FR"]] if "split" in var else V2[0]
    ap, bq, kf = var.get("ap", 0.8), var.get("bq", 6.0), var.get("kf", 0.0) / 100
    if any(k.startswith("ap.") for k in var):
        ap = np.full(len(ld), float(ap))
        for k in var:
            if k.startswith("ap."): ap[ix[k[3:]]] = var[k]
    fql = [1.0]
    bend = var.get("bend", 0.0)                    # fixed load law: exponent 0.8 up to bend x starting voltage, ap above it (continuous at the bend)
    def pfac(f_): return f_ ** (ap - 2) if not bend else np.where(f_ > bend, bend ** (.8 - ap) * f_ ** (ap - 2), f_ ** (-1.2))
    def sload(v, vf): vf = np.clip(vf, .5, 1.5); r_ = v / vs; f_ = vf / vs; return ld.real * r_ ** 2 * pfac(f_) + 1j * (ql / fql[0] * r_ ** 2 * f_ ** (bq - 2) + qz * r_ ** 2), hv * np.minimum(1, (v / 0.5) ** 2)
    changed = any(k in ("cat", "nfr", "cew", "split", "frl", "res") or k[:2] in ("p.", "lx") or k == "es" for k in var) or "ff" in var; Q = a("Q").copy()
    if changed:
        gb = sorted(set(ub)); sl = ix["CEW"]; Vg = np.abs(V2)
        def spec(Vx): s1, s2 = sload(np.abs(Vx), np.abs(Vx)); return sum_at(ub, P * kb, n) + sum_at(rb, (pr + 1j * qr) * rS, n) - s1 - s2
        for _ in range(400):                       # Gauss-Newton free: fast Z-bus iteration with PV correction by angle (P) and |V| fixed
            Sg = V2 * np.conj(Y @ V2); mis = spec(V2) - Sg; pv = [b for b in gb if b != sl]; pq = [i for i in range(n) if i not in gb]
            J1 = np.diag(V2) @ np.conj(Y @ np.diag(1j * V2)) * -1 + np.diag(1j * V2 * np.conj(Y @ V2)); J1 = 1j * np.diag(V2) @ np.conj(np.diag(Y @ V2) - Y @ np.diag(V2)); e = V2 / np.abs(V2); J2 = np.diag(V2) @ np.conj(Y @ np.diag(e)) + np.diag(e * np.conj(Y @ V2))
            pa = pv + pq; A = np.block([[J1.real[np.ix_(pa, pa)], J2.real[np.ix_(pa, pq)]], [J1.imag[np.ix_(pq, pa)], J2.imag[np.ix_(pq, pq)]]]); h = 1e-5
            s1, s2 = sload(np.abs(V2) + h, np.abs(V2) + h); s3, s4 = sload(np.abs(V2), np.abs(V2)); dl_ = (s1 + s2 - s3 - s4) / h; na = len(pa); 
            for j_, i_ in enumerate(pq): A[pa.index(i_), na + j_] += dl_.real[i_]; A[na + j_, na + j_] += dl_.imag[i_]
            dx = np.linalg.solve(A, np.r_[mis.real[pa], mis.imag[pq]]); dx *= min(1, 0.3 / np.abs(dx).max()); th = np.angle(V2); vm = np.abs(V2); th[pa] += dx[:na]; vm[pq] += dx[na:]; V2 = vm * np.exp(1j * th)
            if np.abs(dx).max() < 1e-9: break
        else: return dict(err="start load flow did not converge")
        Sg = V2 * np.conj(Y @ V2) - (spec(V2) - sum_at(ub, P * kb, n))
        for b in gb:
            m_ = ub == b; Q[m_] = Sg.imag[b] / kb[m_].sum()  if m_.sum() == 1 else Q[m_] + (Sg.imag[b] - (Q * kb)[m_].sum()) / kb[m_].sum()
            if b == sl: P[m_] = Sg.real[b] / kb[m_].sum()
    V = V2; dP = P - a("P")
    # --- machines
    Xd, Xd1, Xd2, Xq, Xq1, Xq2 = (a(k) for k in ("XmD", "XmD1", "XmD2", "XmQ", "XmQ1", "XmQ2")); ms_ = np.where(ib, 1 / var.get("ms", 1.0), 1.0); Xd1, Xd2, Xq1, Xq2 = (q * ms_ for q in (Xd1, Xd2, Xq1, Xq2)); Ra = .002; Td01, Td02, Tq01, Tq02 = 4.3, .032, a("MTq01"), .05
    H = a("H") * np.where(ib, var.get("h", 1.0), 1.0) * np.array([var.get("h.ce", 1.0) if l in ("RT_17", "RT_18") else 1.0 for l in lab]); KA, KF, TF, XC, Kd = a("KA"), a("KF"), a("TF"), a("XCc"), a("Kdrp")
    XC = XC * np.where(np.array([l.startswith("RT_1") and l not in ("RT_1", "RT_17", "RT_18") or l == "BRKE3" for l in lab]), var.get("xc", 1.0), 1.0)
    if "kae" in var: KA = np.where((KA == 2.0) & ~np.array([u["pump"] for u in U]), var["kae"], KA)
    for k, v in var.items():
        if k.startswith("ka."): KA[lab.index(k[3:])] = v
    TA, TB, TC = np.maximum(a("ExTA"), .004), a("ExTB"), a("ExTC"); TBm = np.maximum(TB, 1e-3); K, Tw, T1, T2, T3, T4 = (a(k) for k in ("PSSK", "PSSTw", "PSST1", "PSST2", "PSST3", "PSST4"))
    Vt = V[ub]; It = np.conj((P + 1j * Q) / Vt); d = np.angle(Vt + (Ra + 1j * Xq) * It); rot = np.exp(-1j * (d - np.pi / 2)); vd, vq = (Vt * rot).real, (Vt * rot).imag; idd, iq = (It * rot).real, (It * rot).imag
    x = dict(d=d, w=a("w"), Edpp=vd + Ra * idd - Xq2 * iq, Eqpp=vq + Ra * iq + Xd2 * idd, Edp=(Xq - Xq1) * iq); x["Eqp"] = x["Eqpp"] + (Xd1 - Xd2) * idd; Ef = np.maximum(x["Eqp"] + (Xd - Xd1) * idd, .05); VE = Ef.copy()
    for _ in range(50): VE = Ef / np.maximum(FEX(.2 * Ef / VE), .1)
    VFE = VE * (1 + SE(VE)) + .38 * Ef; VREF = np.abs(Vt + 1j * XC * It) + VFE / KA + np.array([z.get('dVref', 0.0) for z in U]); Q0, V00 = Q.copy(), np.abs(Vt); wl = x["w"] - 1; z0 = np.zeros(len(U))
    x.update(VA=VFE.copy(), VE=VE, XF=VFE.copy(), LL=VFE / KA, PW=wl.copy(), P1=z0.copy(), P2=z0.copy(), DV=z0.copy(), DPG=a("DPG"), VF=np.abs(V), ID=pr / np.abs(V[rb]), VDF=np.abs(V[rb]), TH=np.angle(V) - (D["f"][0] - 50) * 2 * np.pi * .02, WF=np.full(n, (D["f"][0] - 50)))
    PM = a("Tm") - a("DPG") + dP; Kg, Tg, GL = a("Kgov"), np.maximum(a("Tgov"), .01), a("GovLim"); Kiq = lambda r: var.get("kiq", 1.0) * a("Kiq") * (1 + a("Krt1") * np.clip(a("IRmp") * (r + 12 - a("Trt")), 0, 1))
    Uq, Ku = a("Uelq"), a("Kuel"); u0 = Ku * np.clip(Uq - Q0, 0, 10); DVR0 = a("DVR"); on = np.ones(len(U), bool); Wof = a("Wof") / WB; tov = np.zeros(len(U)); ymac = kb / (Ra + 1j * Xd2)
    Kpf = np.where(np.abs(pr) > 1e-3, qr / np.where(np.abs(pr) > 1e-3, pr, 1), 0.0); im = np.array([x_["Imax"] for x_ in R]); share = np.ones(len(R)); rfn = np.ones(len(R)); ffk = var.get("ff", 1.0)
    dly = np.zeros(len(R)); bl = np.array([z["bl"] for z in R])
    for k, v in var.items():
        if k.startswith("dt."):
            for i, z in enumerate(R):
                if k[3:] in z["name"]: dly[i] = v
    PLO = np.where(K > 50, -var.get("pslo", .03), -.1)          # patch_psslim.py: lower PSS limit of the Moroccan unit, 0.03 as built since v68
    rel = bool(var.get("relays")); vm = np.abs(V[rb]).copy(); tt = np.zeros((3, len(R))); lat = np.zeros((3, len(R)), bool); vth = np.array([[z[f"Vt{j}"] for z in R] for j in (1, 2, 3)]); tdl = np.array([[z[f"Tt{j}"] for z in R] for j in (1, 2, 3)])
    shr = np.array([[z[f"Share{j}"] for z in R] for j in (1, 2, 3)]); ns = np.array([z["Nsub"] for z in R]); vth[:, ~alive] = 99; sh0 = np.array([max(z["sh"][0], 1e-3) for z in R]); shr = np.where(np.isfinite(shr), shr, 0)
    for i_ in range(len(R)):
        cs_ = np.cumsum(shr[:, i_]); lat[:, i_] = cs_ <= 1 - sh0[i_] + 1e-3; lat[shr[:, i_] == 0, i_] = False
    STEP = None
    if var.get("sched"):                                          # plant losses at the measured times: [FR] Fig 3-7b cumulative imbalance (loss + net load increase) after the start
        import csv
        Rw = [w for w in csv.DictReader(open(os.path.join(H_, "..", "..", "data", "targets_fig3-7b.csv"), encoding="utf-8")) if w["cum_imbalance_MW"]]; tm_ = np.array([float(w["t_sim_s"]) for w in Rw]); lm_ = np.maximum.accumulate([float(w["cum_imbalance_MW"]) for w in Rw])
        lm_ = (lm_ - np.interp(D["r0"], tm_, lm_)) * var["sched"]; ev = []
        for i, z in enumerate(R):
            q_ = z["sh"] / max(z["sh"][0], 1e-6)
            for k_ in np.flatnonzero(np.diff(q_) < -.01): ev.append((g[k_], i, max(0.0, q_[k_ + 1]), (q_[k_] - q_[k_ + 1]) * pr[i] * rS[i] * SB))
            if alive[i] and not (np.diff(q_) < -.01).any(): ev.append((99 + i, i, 0.0, pr[i] * rS[i] * SB))
        lm_ = lm_ + var.get("xl", 0.0) * np.clip((tm_ - 77.3) / 1.3, 0, 1)      # extra loss [MW] that builds up over r 77.3-78.6
        STEP, cum = [], 0.0
        for _, i, q_, mw in sorted(ev):
            t2 = np.interp(cum + mw / 2, lm_, tm_, right=999.0); cum += mw; STEP.append((float(t2) + var.get("sdt", 0.0), i, q_))
    if D.get("STEP"): STEP = [(t2, [z["name"] for z in R].index(n_), q_) for t2, n_, q_ in D["STEP"]]      # trip times given by the caller (relay_precal.py)
    off3 = {}; mes = np.ones(n); hvm = 1.0; tr_ = np.zeros(len(FREL)); fl_ = np.zeros(len(FREL), bool); fb_ = np.array([ix[q[1]] for q in FREL]); fh_ = np.array([q[2] for q in FREL]); fd_ = np.array([q[3] for q in FREL]); fh_[-1] = var.get("ma", 49.4); fs_ = np.array([q[4] for q in FREL]); fe_ = np.array([q[0] == "ES" for q in FREL]); fp_ = np.array([q[0] == "PT" for q in FREL])
    pmp = {("P0"): [i for i, u in enumerate(U) if u["bus"] == "PS-CYL"], "P1": [i for i, u in enumerate(U) if u["bus"] == "PS-ARA"]}; pt_ = [i for i, u in enumerate(U) if u["bus"] == "PS-PT"]; pmp.update({f"P{j + 2}": [i] for j, i in enumerate(pt_)})
    t_ = D["r0"]; ma = False; Yl = Y.copy(); y0 = np.zeros(n, complex)
    if any(k.startswith("T.") for k in var):                       # "T.<key>": change made suddenly in the running state (snapshot transplant), not in the start load flow
        Y, T = ybus(D, {**var, **{k[2:]: v for k, v in var.items() if k.startswith("T.")}}, order); Yl = Y.copy()
        for k, v in var.items():
            if k.startswith("T.p."): PM[lab.index(k[4:])] += v - P[lab.index(k[4:])]
            if k == "T.h": H = np.where(ib, H * v, H)
    BR = [np.array(q) for q in zip(*T["_br"])]; bon = np.ones(len(BR[0]), bool); shx = np.zeros(n)
    for _, h_ in net.shunt.iterrows(): shx[ix[nm[h_.bus]]] += abs(h_.q_mvar * h_.step) / SB      # capacitors fall and reactors rise when the frequency falls
    ce_ = [ix[b] for b in ("FR", "FRW", "CEW", "CEE") if b in ix]; fnt = var.get("fnet", 1.0)
    def yfreq(f):
        i, j, r_, x_, b_ = BR; i, j = i.astype(int), j.astype(int); fx = np.where(np.isin(i, ce_) | np.isin(j, ce_), 1.0, f); y = bon / (r_ + 1j * x_ * fx); sh = 1j * b_ * fx * bon; Yf = np.zeros((n, n), complex)
        np.add.at(Yf, (i, i), y + sh); np.add.at(Yf, (j, j), y + sh); np.add.at(Yf, (i, j), -y); np.add.at(Yf, (j, i), -y); return Yf + np.diag(1j * shx * (f - 1))
    RFV = []                                                      # late=f: timed losses after r 79.98 times f; late2=f after r lcut (default 80.9)
    for z in R:
        q_ = np.asarray(z["rf"], float); d_ = np.diff(q_, prepend=q_[0]); f_ = np.where(g > var.get("lcut", 80.9), var.get("late2", var.get("late", 1.0)), np.where(g > 79.98, var.get("late", 1.0), 1.0)); RFV.append(np.maximum(q_[0] + np.cumsum(d_ * f_), 0))
    kn_ = var.get('knee', 1.17); fro = False; tuf = np.zeros(len(U)); Wuf = np.array([float(u['Wuf']) if not u['pump'] and isinstance(u['Wuf'], float) else 0.0 for u in U]) / WB; Tuf = np.maximum(np.array([float(u['Tuf']) for u in U]), .001); nuc = {'RT_1', 'RT_2', 'RT_3'}; ntr = [False] * len(U)
    fnow = 1.0; mt_, mo_, mc_ = [0.0, 0.0], [1e9, 1e9], [False, False]; bon = bon.astype(float); bma0 = [BR[4][q_] for q_ in range(len(BR[0])) if {int(BR[0][q_]), int(BR[1][q_])} == {ix["MA-B"], ix["WAN"]}][0]
    def inv():
        Yx = (yfreq(fnow) if fnt else Yl) + np.diag(y0); np.add.at(Yx, (ub[on], ub[on]), ymac[on]); return np.linalg.inv(Yx)
    s1, s2 = sload(np.abs(V), np.abs(V)); y0 = np.conj(s1 + s2) / np.abs(V) ** 2; Z = inv(); out = []; uo = []; ro = []; vo = []; log = []; shp = share.copy(); nst = int(round((r1 - D["r0"]) / dt)); IFl = Ef.copy()
    CS = np.array([D["core"].get(b, 0.0) for b in order]) / SB * var.get("core", 1.0); ncore = CS.any()
    nlo = 0.0
    def net_solve(x, V):
        if ncore:
            fx = np.clip(x["VF"], .5, 1.5) * 50 / np.clip(50 + x["WF"], 45, 55); aa = np.arcsin(np.minimum(kn_ / np.maximum(fx, kn_), 1.0)); cor = 2 * fx / (np.pi * .2) * (np.pi / 2 - aa - np.sin(2 * aa) / 2)
        rot = np.exp(-1j * (x["d"] - np.pi / 2)); det = Ra ** 2 + Xd2 * Xq2; tht = x["ID"]
        for it in range(25):
            vdq = V[ub] * rot; ed, eq = x["Edpp"] - vdq.real, x["Eqpp"] - vdq.imag; idd = (Ra * ed + Xq2 * eq) / det; iq = (-Xd2 * ed + Ra * eq) / det; Im = (idd + 1j * iq) / rot
            I = np.zeros(n, complex); np.add.at(I, ub[on], (Im * kb + ymac * V[ub])[on]); va = np.abs(V); e = V / np.maximum(va, 1e-6)
            s1, s2 = sload(va, x["VF"]); fb = 1 + kf * x["WF"]; s = s1 * mes * fb + s2 * hvm + nlo
            if ncore: s = s + 1j * CS * cor * (va ** 2 / np.maximum(x["VF"], .1))
            I -= np.conj(s / np.where(va > 1e-3, V, 1e-3)) - y0 * V
            ip = tht + 1j * -Kpf * tht; ip = np.where(np.abs(ip) > im, ip * im / np.maximum(np.abs(ip), 1e-9), ip); np.add.at(I, rb, ip * e[rb] * rS)
            blk = (share <= 0) & alive | ~alive; np.add.at(I, rb[blk], -1j * bl[blk] * ffk * V[rb[blk]] * rS[blk])
            Vn = Z @ I; er = np.abs(Vn - V).max(); V = Vn if it < 12 else .5 * (V + Vn)
            if er < 1e-6: break
        return V, Im, idd, iq
    def deriv(x, V, Im, idd, iq, r):
        S = V[ub] * np.conj(Im); Pe, Qe = S.real, S.imag; Te = x["Edpp"] * idd + x["Eqpp"] * iq + (Xq2 - Xd2) * idd * iq; IFD = np.maximum(x["Eqp"] + (Xd - Xd1) * idd, 0); dx = {}; av = np.abs(V[ub])
        EFD = x["VE"] * FEX(.2 * IFD / np.maximum(x["VE"], 1e-6)); dx["Eqp"] = (EFD - x["Eqp"] - (Xd - Xd1) * idd) / Td01; dx["Edp"] = (-x["Edp"] + (Xq - Xq1) * iq) / Tq01
        dx["Eqpp"] = (x["Eqp"] - x["Eqpp"] - (Xd1 - Xd2) * idd) / Td02; dx["Edpp"] = (x["Edp"] - x["Edpp"] + (Xq1 - Xq2) * iq) / Tq02
        VFE = x["VE"] * (1 + SE(x["VE"])) + .38 * IFD; VFb = KF / TF * (VFE - x["XF"]); dx["XF"] = (VFE - x["XF"]) / TF; uw = x["w"] - 1; yw = uw - x["PW"]; dx["PW"] = yw / np.maximum(Tw, .1)
        y1 = x["P1"] + T1 / T2 * (yw - x["P1"]); dx["P1"] = (yw - x["P1"]) / T2; y2 = x["P2"] + T3 / T4 * (y1 - x["P2"]); dx["P2"] = (y1 - x["P2"]) / T4; pss = np.clip(K * y2, PLO, .1)
        dv = np.clip(DVR0 + x["DV"], -.15, .15) - DVR0; er = VREF + dv + pss + Ku * np.clip(Uq - Qe, 0, 10) - u0 - np.abs(V[ub] + 1j * XC * Im) - VFb
        y = np.where(TB > 0, x["LL"] + TC / TBm * (er - x["LL"]), er); dx["LL"] = np.where(TB > 0, (er - x["LL"]) / TBm, 0); dx["VA"] = (KA * y - x["VA"]) / TA; dx["VA"] = np.where((x["VA"] > 14.5) & (dx["VA"] > 0) | (x["VA"] < -14.5) & (dx["VA"] < 0), 0, dx["VA"])
        dx["VE"] = (np.clip(x["VA"], -5.43, 6.03) - VFE) / .8; dx["DV"] = Kiq(r) * (a("QERR") - (Qe - Q0) - Kd * (av - V00)); dx["DPG"] = (np.clip(Kg * (1 - x["w"]), -.3, GL) - x["DPG"]) / Tg
        dx["w"] = np.where(on, (PM + x["DPG"] - Te / x["w"]) / (2 * H), 0); dx["d"] = WB * (x["w"] - 1); dx["VF"] = (np.abs(V) - x["VF"]) / .02; vr = np.abs(V[rb]); dx["VDF"] = (vr - x["VDF"]) / .008
        dx["ID"] = (np.minimum(pr * share * rfn / np.maximum(x["VDF"], .2), im) - x["ID"]) / .02; da = np.angle(np.exp(1j * (np.angle(V) - x["TH"]))); dx["TH"] = da / .02; dx["WF"] = (da / .02 / (2 * np.pi) - x["WF"]) / .02; return dx
    a_ = {k: a(k) for k in ("Kiq", "Krt1", "IRmp", "Trt", "QERR")}; a = lambda k: a_[k]; mi = [i for i, u in enumerate(U) if not u["pump"] and lab[i] not in ("RT_17", "RT_18", "RT_9", "RT_8")]; Hm = (H * kb)[mi]
    tie = [T["CAT-FR"], T["FR-N"]]; pin = np.array([base.index(z["bus"]) for z in U])
    def exch(V):
        s_ = 0
        for (i, j, y, ysh) in tie: f = ix["FRW"] if ("split" in var and (i == ix["FRW"] or j == ix["FRW"])) else ix["FR"]; o = j if i == f else i; s_ += (V[f] * np.conj((V[o] - V[f]) * y)).real
        return s_ * SB
    kma = [q_ for q_ in range(len(BR[0])) if {int(BR[0][q_]), int(BR[1][q_])} == {ix["MA-B"], ix["WAN"]}][0]
    def shore(V): w_, m_ = ix["WAN"], ix["MA-B"]; s_ = V[w_] * np.conj((V[w_] - V[m_]) / (BR[2][kma] + 1j * BR[3][kma]) + 1j * BR[4][kma] * V[w_]) * SB; return [float(s_.real), float(s_.imag)]      # Spain to Morocco at the Spanish shore, cable charging included
    stp = np.zeros(len(U), bool); nlw = np.where((cty <= 1) & (ld.real > .01), ld.real, 0); nlw0 = nlw / nlw.sum(); nlw = nlw / nlw.sum() * var.get("nl", 0.0) / SB; nlo = 0.0; nq = np.where(np.abs(ld.real) > .01, ql / np.where(np.abs(ld.real) > .01, ld.real, 1), 0) * var.get("nlq", 0.0); nla, nlb = var.get("nla", 77.5), var.get("nlb", 79.0)
    log_pb = []; PBWT = np.array([1174.3, 255.1, 172.1, 4182.4, 1076.9, 1024.4, 1393.6, 2765.7, 2486.1, 1047.8, 1237.4, 1965.8, 1074.6]) * (var.get("pb") or 0) / 19856.1; pbm = var.get("pb"); pbo, pbw = var.get("pbo", 0.0), var.get("pbw", 3.0); pbh = []; pbs = np.zeros(13); pbg = np.zeros(13); pbb = np.array([ix[b_] for b_ in D["PB"]], int) if pbm is not None else None   # voltage band of patch_pv2.py
    if pbm is not None: import json; pbv = json.loads(os.environ["PV2_V0"]); pbv = np.array([pbv[b_] for b_ in D["PB"]]) + pbo; pb1 = np.array([q_[0] - 0.20886981 * q_[1] for q_ in D["PB"].values()]); pbh = [np.abs(V)[pbb] * 400] * 501
    for k in range(nst):
        r = D["r0"] + k * dt; nlo = nlw * min(max((r - nla) / (nlb - nla), 0), 1) * (1 + 1j * nq) + (nlw0 * (var.get('xp', 0.0) + 1j * var.get('xq', 0.0)) / SB * min(max((r - var.get('xr', 83.2)) / 0.2, 0), 1) if 'xp' in var or 'xq' in var else 0); V, *m1 = net_solve(x, V); fi = float((x["w"][mi] * Hm).sum() / Hm.sum() * 50)
        j = min(k, len(g) - 1); fbus = 50 + x["WF"][fb_]; tr_ = np.where(fbus < fh_, tr_ + dt / fd_, tr_) if var.get("lfdd", 1) else tr_; new = (tr_ >= .999) & ~fl_; fl_ |= new
        me = 1 - (fs_ * fl_ * fe_).sum(); mp_ = 1 - (fs_ * fl_ * fp_).sum() + (var.get("ptdg", 1073.0) / LPT if r >= 81.0 else 0.0)
        mes = np.array([me * D["PVM"][j] / D["PVM"][0], me * D["PVC"][j] / D["PVC"][0], mp_, 1.0])[cty]; hvm = D["MHV"][j]; ch = False
        if pbm is not None:
            pbh.append(x["VF"][pbb] * 400); hd_ = np.min([pbh[-1 - q_] for q_ in (0, 125, 250, 375, 500)], axis=0); pbg = np.maximum(pbg, np.clip((hd_ - pbv) / pbw, 0, 1)); pbs = np.minimum(pbg, pbs + (dt / var["pbt"] if var.get("pbt") else 1.0)); mes[pbb] = me * (pb1[:, j] + pbm / (200.0 / 0.00939374) * pbs) / pb1[:, 0]; log_pb.append((r, float((pbs * PBWT).sum())))
        for i, z in enumerate(R): rfn[i] = 1.0 if var.get("noclock") else RFV[i][j]
        if STEP is not None:
            for t2, i, q_ in STEP:
                if r >= t2 and share[i] > q_: share[i] = q_
        elif rel:
            vr = np.abs(V[rb]); 
            for q in range(3): 
                up = x["VDF"] > vth[q]; tt[q] = np.where(up, tt[q] + dt, 0); lat[q] |= tt[q] >= tdl[q]
            for i, z in enumerate(R):
                if alive[i]:
                    tf_ = z["Tforce"] - 12 if isinstance(z["Tforce"], float) else 1e9; sh_ = max(0.0, 1 - (lat[:, i] * shr[:, i]).sum()) / sh0[i]
                    share[i] = 0.0 if r >= tf_ + dly[i] and tf_ > 0 else min(1.0, sh_) if sh_ > 1e-3 else 0.0
        else:
            for i, z in enumerate(R):
                if alive[i]: jj = int(np.clip(k - round(dly[i] / dt), 0, len(g) - 1)); share[i] = max(0.0, z["sh"][jj] / max(z["sh"][0], 1e-6))
        for i, u in enumerate(U):
            if on[i]:
                tov[i] = tov[i] + dt if x["w"][i] > Wof[i] else 0
                if lab[i] == "BRKE3" and tov[i] > .15: on[i] = False; ch = True
                elif tov[i] > .15 and u["Ptrip"] < 0 and Wof[i] < 5: PM[i] = 0.0
                if D["r0"] + 0.05 < u["Ttrip"] - 12 <= r and not stp[i]: stp[i] = True; PM[i] += u["Ptrip"]
        for i, u in enumerate(U):                                 # under-frequency trip of the nuclear units (sec 112): nuc=1 relay as built, tn.<label>=r fixed time; disc=1 opens the generator breaker too
            if lab[i] in nuc and on[i] and not ntr[i]:
                tuf[i] = tuf[i] + dt if x["w"][i] < var.get("wf." + lab[i], Wuf[i] * 50) / 50 else 0
                if (r >= var["tn." + lab[i]]) if "tn." + lab[i] in var else (var.get("nuc") and tuf[i] >= Tuf[i]):
                    ntr[i] = True; PM[i] = 0.0; log.append((round(r, 3), lab[i], "turbine off"))
                    if var.get("disc") or var.get("ud." + lab[i]): on[i] = False; ch = True
        if "uf" in var:                                           # every other Iberian unit leaves the grid below uf Hz after ufd s (turbine and breaker)
            for i, u in enumerate(U):
                if ib[i] and on[i] and lab[i] not in nuc and (var.get("ud." + lab[i]) if any(q[:3] == "ud." for q in var) else kb[i] * SB >= var.get("ufm", 0)):
                    tuf[i] = tuf[i] + dt if x["w"][i] < var["uf"] / 50 else 0
                    if tuf[i] >= var.get("ufd", .3) + .1 * (i % 5) * var.get("ufs", 0): on[i] = False; PM[i] = 0.0; ch = True; log.append((round(r, 3), lab[i], "unit off"))
        if not fro and r >= var.get("fro", 1e9):                    # France tie opens: every AC branch of the French hub towards CEW
            fro = True; ch = True; bon *= np.array([{int(i), int(j)} != {ix["FR"], ix["CEW"]} for i, j in zip(BR[0], BR[1])]); log.append((round(r, 3), "FR", 0))
        for q_ in np.flatnonzero(new):
            log.append((round(r, 3), FREL[q_][0], FREL[q_][2]))
            for i in pmp.get(FREL[q_][0], []): on[i] = False; ch = True
        if var.get("cab") and not ma and "ma1" not in var and D["tma"] - var["cab"] <= r < D["tma"] and k % 5 == 0: BR[4][kma] = bma0 * (1 - (r - D["tma"] + var["cab"]) / var["cab"]); ch = True      # fault of patch_macable.py: the charging leaves with the relay timer
        if "ma1" in var:                                          # two circuits, [FR] p.180-181: Moroccan end opens (16a, 16b), the Spanish end follows by transfer trip (161 / 91 ms) and takes the cable with it
            fm_ = 50 + x["WF"][ix["MA"]]
            for q_, (h_, dl_) in enumerate(((var["ma1"], .161), (var["ma2"], .091))):
                if var.get("mat"): hit = r >= (80.229, 80.473)[q_]
                else: mt_[q_] = mt_[q_] + dt if fm_ < h_ else mt_[q_]; hit = mt_[q_] >= .05
                if hit and mo_[q_] > 1e8: mo_[q_] = r; ch = True; log.append((round(r, 3), "MA", h_))
                if r >= mo_[q_] + dl_ and not mc_[q_]: mc_[q_] = True; ch = True
            if ch:
                k1 = sum(m_ < 1e8 for m_ in mo_); kc = sum(mc_); e_ = {ix["MA-B"], ix["MA"]}; e2 = {ix["MA-B"], ix["WAN"]}
                for q_ in range(len(BR[0])):
                    p_ = {int(BR[0][q_]), int(BR[1][q_])}
                    if p_ == e_: bon[q_] = max(1 - k1 / 2, 0)
                    if p_ == e2: BR[4][q_] = bma0 * (1 - kc / 2)
        elif not ma and (r >= D["tma"] if var.get("marec") else fl_[-1]):
            ma = True; ch = True; e_ = {ix["MA-B"], ix["MA"]}; bon *= np.array([{int(i), int(j)} != e_ for i, j in zip(BR[0], BR[1])]); BR[4] = np.where([{int(i), int(j)} == {ix["MA-B"], ix["WAN"]} for i, j in zip(BR[0], BR[1])], 0.0, BR[4])      # patch_macable.py: the cable charging leaves with the tie
        if fnt and abs(fi / 50 - fnow) > 2e-4: fnow = fi / 50; ch = True; fql[0] = fnow
        if ch: Z = inv(); V, *m1 = net_solve(x, V)
        for i in np.flatnonzero(np.abs(share - shp) > .01): log.append((round(r, 3), R[i]["name"], round(float(share[i]), 2)))
        shp = share.copy()
        if k % 5 == 0:
            av = np.abs(V) * 400; out.append([r, exch(V), fi] + [av[ix[b]] for b in ("WAN", "MAD", "CAT", "N", "FR", "SE", "SCE", "BAD", "CAC")] + [float((pr * share * rfn * rS)[alive].sum() * SB)] + [float(x["w"][lab.index("RT_11")] * 50), float(x["w"][lab.index("BRKE3")] * 50)] + shore(V) + [av[ix["CAR"]] if "CAR" in ix else float("nan")])
        d1 = deriv(x, V, *m1, r)
        if k % 5 == 0: vo.append(x["VDF"].copy())
        if k % 5 == 0: Su = V[ub] * np.conj(m1[0]) * on; uo.append(np.c_[Su.real, Su.imag, PM + x["DPG"]]); bk = (share <= 0) & alive | ~alive; vb = np.abs(V[rb]); ro.append((np.minimum(np.hypot(1, Kpf) * np.abs(x["ID"]), im) / np.hypot(1, Kpf) * Kpf * vb + bk * bl * ffk * vb ** 2) * rS * SB)
        xe = {q: x[q] + dt * d1[q] for q in x}; V2_, *m2 = net_solve(xe, V); d2 = deriv(xe, V2_, *m2, r + dt); x = {q: x[q] + dt / 2 * (d1[q] + d2[q]) for q in x}; x["VE"] = np.maximum(x["VE"], 0)
        if not np.isfinite(V).all(): return dict(err=f"diverged at r {r:.2f}", o=np.array(out))
    return dict(o=np.array(out), P=dict(zip(lab, P)), U=np.array(uo), RQ=np.array(ro), VD=np.array(vo), log=log, pb=np.array(log_pb))
def sum_at(i, v, n): o = np.zeros(n, complex); np.add.at(o, i, v); return o
COL = ["r", "PFR", "f", "WAN", "MAD", "CAT", "N", "FR", "SE", "SCE", "BAD", "CAC", "RES", "fN", "fE3", "PMA", "QMA", "CAR"]
def marks(r, p, V):
    """AC import peak, zero crossing, lowest voltages in the first slip."""
    z = np.flatnonzero((r[1:] > 78.3) & (p[:-1] < -500 * 0) & (p[1:] >= 0) & (r[1:] < 81.9)); zc = r[z[0] + 1] if len(z) else np.nan; e = zc if zc == zc else r[-1]; w = (r > 78) & (r <= e); i = np.flatnonzero(w)[np.argmin(p[w])]; s = (r > e - .4) & (r < e + .55)
    return -p[i], r[i], zc, {b: v[s].min() for b, v in V.items()}
def line(nm, m, f, r): return f"{nm:26s} import {m[0]:5.0f} @{m[1]:6.2f} zero {m[2]:6.2f} | min " + " ".join(f"{b} {v:3.0f}" for b, v in m[3].items()) + " | f " + " ".join(f"{np.interp(q, r, f):.2f}" for q in (79, 80, 80.5, 81))
_D = None
def _init(run): global _D; _D = prep(run)
def _job(a):
    nm, var, r1 = a
    try: q = simulate(_D, var, r1)
    except Exception as e: q = dict(err=repr(e)[:160])
    return nm, q
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--var", nargs="*", default=[]); ap.add_argument("--to", type=float, default=81.4); ap.add_argument("--par", type=int, default=3); ap.add_argument("--out"); A = ap.parse_args()
    J = [("base", {})] + [(v.split(":", 1)[0], {k: float(q) for k, q in (z.split("=") for z in v.split(":", 1)[1].split(",") if z)}) for v in A.var]; _init(A.run); g = _D["g"]; w = g <= A.to
    rm = marks(g[w], _D["pf"][w], {b: _D["rec"][b][w] for b in ("WAN", "CAR", "MAD", "CAT", "N", "FR")}); print(line(f"{A.run} PSCAD", rm, _D["f"], g))
    with ProcessPoolExecutor(min(A.par, len(J)), initializer=_init, initargs=(A.run,)) if len(J) > 1 else __import__("contextlib").nullcontext() as ex:
        for nm, q in (ex.map(_job, [(n_, v_, A.to) for n_, v_ in J]) if ex else map(_job, [(n_, v_, A.to) for n_, v_ in J])):
            if "o" in q and len(q["o"]) > 200: o = q["o"]; print(line(nm, marks(o[:, 0], o[:, 1], {b: o[:, COL.index(b)] for b in ("WAN", "MAD", "CAT", "N", "FR")}), o[:, 2], o[:, 0]), q.get("err", ""), flush=True)
            else: print(nm, q.get("err"), flush=True)
            if "log" in q: print("      Morocco tie opens", [x[0] for x in q["log"] if x[1] == "MA"], "| pumps", [x[0] for x in q["log"] if x[1] in ("P0", "P1")], "| shedding", [(x[0], x[2]) for x in q["log"] if x[1] == "ES"][:3], flush=True)
            if len(q.get("pb", [])): z_ = q["pb"]; print("      band loss [MW]", [(q_, round(float(np.interp(q_, z_[:, 0], z_[:, 1])))) for q_ in (77.5, 78, 78.5, 79, 79.5, 80, 81)], flush=True)
            if A.out and "o" in q: os.makedirs(A.out, exist_ok=True); np.save(os.path.join(A.out, f"{A.run}_{nm}.npy"), q["o"])
