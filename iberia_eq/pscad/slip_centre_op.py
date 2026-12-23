r"""Static slip centre at a PSCAD run's own operating point (S31 sec 114): where does the voltage collapse when the CE EMFs
turn against Iberia, starting from the recorded state just before the first slip, and which network term moves it.

usage: python iberia_eq\pscad\slip_centre_op.py <run> [--at 79.9] [--xd 0.3] [--var "name:key=scale,.."] [--t0 12]
       keys: catfr (L11 CAT-FR), ccs (CAT-CAT_S), aracs (ARA-CAT_S), csval (CAT_S-VAL), arac (ARA-CAT), nfr (FR-N),
             cew (L_CEW 16 ohm), qcat (extra capacitive Mvar at CAT, value in Mvar), ldz (loads as constant admittance: 1)
             frsep (France ties open after BRKFR: 1), dsoshed (Qdso x (1 - M) removed: 1), rres (tripped RES plants' current x value: 0)
Model (all from the run's own channels at r = --at, 3-cycle PMU phasors):
- network: the pandapower split net (slip_centre_lf.split_net: cal_s29/base_vk3_net.p + CAT_S), lines / trafos / shunts as Ybus;
  France as built in PSCAD: FR -(L_CEW 16 ohm)- CEW machine -(L_CEE 65 ohm)- CEE machine (the pandapower ext_grid is removed).
- synchronous units (SyncUnit / PumpUnit, incl. CEW / CEE): EMF E = V + j X I behind X = xd'' (+ the unit transformer for the
  units on a 'term' bus), I from the unit's POUT / QOUT (pu on Sbase) at its bus phasor. Instances are identified by the
  pre-event POUT = P0 / Sbase (r 76-76.5) and, for equal ratios (embedded units, 0.9 pu), by the bus whose PMU frequency the
  unit's speed follows best over r 79.5-80.6. CEW / CEE bus voltages from V_FR and the France tie PFR / QFR through L_CEW.
- RES_Plant: current injection I = conj(S / V) with S = (VD ID + VQ IQ) + j(VQ ID - VD IQ) on Sbase (sign checked by the
  pre-event Q), plant -> bus as report_overlay.py (TRIP signals, then VD vs bus V). Kept at the r --at magnitude and angle
  relative to the local bus when the CE EMFs turn (grid-following, current-limited).
- loads: admittance at the measured V (PSCAD law P ~ V^0.8, Q ~ V^6 around the pre-event state; the driver factor MZ is not
  recorded: pre-event value assumed). Breakers (BRKM*, BRKMA, BRKFR) taken open if their channel says so at r --at.
Check: bus voltages from the EMFs vs the recorded ones at r --at (must agree before the rotation means anything).
Then: CE EMFs advanced by d (0 .. 180 deg in steps) with every Iberian source fixed: 400 kV voltages per d and the lowest bus.
"""
import argparse, json, os, re, sys
import numpy as np, pandapower as pp
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE); sys.path.insert(0, HERE)
from legacy_out import load, WORK
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", type=float, default=79.9); ap.add_argument("--xd", type=float, default=0.3)
ap.add_argument("--var", nargs="*", default=[]); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--lf2", action="store_true", help="sec 118: built load law, RES Q sign, plant identity by CALL order, centred phasors"); ap.add_argument("--ref"); ap.add_argument("--attrib", type=float, help="r of the reference state for the source-group attribution"); ap.add_argument("--ref-work"); ap.add_argument("--work", help="PSCAD work folder (default C:\\PSCAD_work\\<run minus stage suffix>)")
A = ap.parse_args()
SB = 100.0; VB = 400.0; ZB = VB ** 2 / SB; W = 2 * np.pi * 50

# ---------------- recorded state
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - A.t0; k = int(np.searchsorted(r, A.at))
buses = sorted({n[2:-3] for n in c if n.startswith("V_") and n.endswith("[1]")})
Q = {}
for b in buses:                                                  # drop the PMU warm-up NaNs (np.unwrap would carry them on)
    q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); ok = np.isfinite(q["V"]) & np.isfinite(q["ang"]) & np.isfinite(q["f"])
    Q[b] = {kk: v[ok] for kk, v in q.items()}
TSHIFT = 0.0                                                     # sec 118: callers set the PMU window lag to centre the phasors
def centre_phasors(lo, hi):
    """sec 118: full-rate (1 kHz) 3-cycle phasors over r lo..hi, re-stamped at the window centre (pmu() stamps the window end:
    a 30 ms lag against the centred 20-sample POUT / QOUT means, 1-3 deg in a fast slip)."""
    global TSHIFT
    m = (r >= lo - 0.1) & (r <= hi + 0.1)
    for b in buses:
        q = pmu(t[m], c[f"V_{b}[1]"][m], c[f"V_{b}[2]"][m], c[f"V_{b}[3]"][m], cycles=3, rate=1.0 / (t[1] - t[0])); ok = np.isfinite(q["V"]) & np.isfinite(q["ang"]) & np.isfinite(q["f"])
        Q[b] = {kk: v[ok] for kk, v in q.items()}
    TSHIFT = (3 / 50.0 - (t[1] - t[0])) / 2
def ph(b, x=A.at):                                               # complex pu phasor (LL kV / 400) at r x
    q = Q[b]; tt = q["t"] - A.t0 - TSHIFT; return np.interp(x, tt, q["V"]) / VB * np.exp(1j * np.interp(x, tt, np.unwrap(q["ang"])))
def fbus(b, x0, x1):
    q = Q[b]; tt = q["t"] - A.t0; m = (tt >= x0) & (tt <= x1); return tt[m], q["f"][m]
def m20(x, n=20): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")

# ---------------- network (as slip_centre_lf.split_net, rebuilt here so this script stays import-free of argparse code)
X = {tuple(sorted((rw.split(",")[0], rw.split(",")[1]))): float(rw.split(",")[2]) for rw in open(os.path.join(IEQ, os.environ.get("SCO_X", "corridor_x_fit_open_cs.csv")), encoding="utf-8").read().splitlines()[1:]}
# S34c sec 99: env SCO_NET / SCO_X select the base net and corridor fit (v38 Granada node: cal_grats/base_grats_net.p +
# corridor_x_fit_open_cs_grats.csv; bus GRA-TS = PSCAD V_GRA_TS)
def split_net():
    net = pp.from_pickle(os.path.join(IEQ, os.environ.get("SCO_NET", os.path.join("cal_s29", "base_vk3_net.p")))); BI = {n: i for i, n in zip(net.bus.index, net.bus.name)}
    cs = pp.create_bus(net, vn_kv=400.0, name="CAT-S")
    for i, tr in net.trafo.iterrows():
        if tr["name"] in ("T G2 Cat nuclear A", "T G3 Cat nuclear B"): net.trafo.at[i, "hv_bus"] = cs
    def setx(i, x):
        ln = net.line.loc[i]; kk = x / (ln.x_ohm_per_km * ln.length_km / ln.parallel)
        net.line.at[i, "x_ohm_per_km"] *= kk; net.line.at[i, "r_ohm_per_km"] *= kk
    for i, ln in net.line.iterrows():
        fa, fb = net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]
        if {fa, fb} == {"ARA", "CAT"}: net.line.at[i, "to_bus" if fb == "CAT" else "from_bus"] = cs; setx(i, X[("ARA", "CAT-S")]); net.line.at[i, "name"] = "ARA-CAT-S"; ara = i
        elif {fa, fb} == {"CAT", "VAL"}: net.line.at[i, "from_bus" if fa == "CAT" else "to_bus"] = cs; setx(i, X[("CAT-S", "VAL")]); net.line.at[i, "name"] = "CAT-S-VAL"
        elif {fa, fb} == {"CAT", "FR"}: net.line.at[i, "name"] = "CAT-FR"
        elif {fa, fb} == {"FR", "N"}: net.line.at[i, "name"] = "FR-N"
    r_x = net.line.at[ara, "r_ohm_per_km"] / net.line.at[ara, "x_ohm_per_km"]
    for nm, fb, tb in (("CAT-CAT-S", BI["CAT"], cs), ("ARA-CAT", BI["ARA"], BI["CAT"])):
        x = X[tuple(sorted((net.bus.name[fb], net.bus.name[tb])))]
        pp.create_line_from_parameters(net, fb, tb, length_km=1.0, r_ohm_per_km=r_x * x, x_ohm_per_km=x, c_nf_per_km=0.0, max_i_ka=10.0, name=nm)
    return net
LINE = {"catfr": "CAT-FR", "nfr": "FR-N", "aracs": "ARA-CAT-S", "ccs": "CAT-CAT-S", "csval": "CAT-S-VAL", "arac": "ARA-CAT"}
PB = {"CAT_S": "CAT-S", "PS_ARA": "PS-ARA", "PS_CYL": "PS-CYL", "PS_PT": "PS-PT", "PT_N": "PT-N", "PT_S": "PT-S", "MA_B": "MA-B",
      "BAD_TS": "BAD-TS", "WAN_TS": "WAN-TS", "Morocco_term": "Morocco term", "GRA_TS": "GRA-TS"}                        # PSCAD channel -> pandapower bus
NB = {v: k for k, v in PB.items()}

# ---------------- unit identification: the build's .map lists the instances in Main.f CALL order (checked S31 sec 114 on
# v18g2c_e3cc1: every fixed-dispatch unit's pre-event POUT = P0 / Sbase). PSCAD renumbers per build, so the run must be the
# latest build of its work folder; pumps / CE / Morocco / G1-G8 are re-checked below.
def map_calls(work):
    bf = os.path.join(work, "v2.gf81_x86")
    mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main\(0\)\\((?:Sync|Pump)Unit\(\d+\))', mp):
        if x not in order: order.append(x)
    calls = []
    fsrc = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    for d, args in re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((.*?)\)\s*\n", fsrc, flags=re.S):
        v = [x.strip() for x in args.split(",")]; o = 0 if d == "SyncUnit" and re.match(r"[\d.+-]", v[0]) else 1   # S34 sec 197: v49 builds carry the OFB output first
        calls.append((d, float(v[o]), float(v[o + 5]), float(v[o + 8])))     # Sbase, P0, Ph0
    assert len(order) == len(calls), f"{len(order)} instances in the map, {len(calls)} calls"
    return order, calls
work = A.work or os.path.join(WORK, re.sub(r"(c|c1|c2)$", "", A.run))
order, calls = map_calls(work)
LF = json.load(open(os.path.join(HERE, os.environ.get("SCO_LF", "catsplit_lf.json")), encoding="utf-8"))   # S34c sec 91: env SCO_LF (v31 / v37 network: catsplit_lf_ls25.json)
GBUS = {660.0: "G1 Almaraz II term", 1045.0: "G2 Cat nuclear A term", 1692.0: "G3 Cat nuclear B term", 570.0: "G4 N thermal term",
        290.0: "G5 N hydro term", 320.0: "G6 SW CCGT term", 330.0: "G7 E CCGT term", 600.0: "G8 PT conventional term", 4033.4: "Morocco term"}
def ubus(d, p0, ph0):
    if p0 in GBUS: return GBUS[p0]
    if d == "SyncUnit" and p0 == -795.0: return "CEW"
    if d == "SyncUnit" and p0 == 0.0: return "CEE"
    if d == "PumpUnit": return {-1049.0: "PS-CYL", -1017.0: "PS-ARA"}.get(p0, "PS-PT")
    cand = [b for b, v in LF.items() if abs(np.radians(v["va"]) - ph0) < 2e-5 and " term" not in b]
    return cand[0] if len(cand) == 1 else None
late = r[0] > 77.0 or os.environ.get("SCO_EARLY") == "1"          # a c2 run (starts r 80): identity window = its first 50 ms; S36 sec 18: SCO_EARLY=1 for B2 records (r 55-76)
pre = (r <= r[0] + 0.05) if late else (r >= 75.5) & (r <= 76.0)
if not late and not pre.any(): pre = (r <= r[0] + 0.05)          # S34c sec 72: stage-C records start at r 76.0, so r 75.5-76 was empty (NaN check passed silently)
TP = r[0] + 0.025 if late else 76.25; units = []   # S32 sec 23: identity window r 75.5-76 (was 76-76.5: report-timed relays, 4a at 76.34, move pumps inside it)
for i, (d, sb, p0, ph0) in zip(order, calls):
    b = ubus(d, p0, ph0); units.append((i, d, p0, sb, b))
    if not late and p0 not in (1520.0, 760.0, 1035.0, 621.0, 414.0, 535.0, 660.0, 330.0, 320.0, 290.0, -795.0) \
            and sb < 10000 and abs(c[i + ":POUT"][pre].mean() - p0 / sb) > float(os.environ.get("SCO_P0TOL", "0.03")):   # S34c sec 87: env SCO_P0TOL (v37: G2 0.804 vs 0.855)   # S34c sec 73: CE machines (50 GVA) follow their governor
        sys.exit(f"{i}: pre-event POUT {c[i + ':POUT'][pre].mean():.3f} vs P0/Sbase {p0 / sb:.3f}: run is not the latest build of {work}")
if late:                                                         # c2 run: every unit's POUT at the restart must equal the same
    if not A.ref: sys.exit("a run starting after r 76 needs --ref <its c1 run> (identity cross-check at the restart)")
    rw = A.ref_work or os.path.join(WORK, re.sub(r"(c|c1|c2)$", "", A.ref))
    tr_, cr = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.ref), "v2"); rr = tr_ - A.t0
    ro, rc = map_calls(rw); RU = {(d, p0, ubus(d, p0, ph0)): i for i, (d, sb, p0, ph0) in zip(ro, rc)}
    w0, w1 = r[0] + 0.005, min(r[0] + 0.04, rr[-1])              # overlap with the c1 run (c1 runs to its snapshot + 0.05 s)
    for i, d, p0, sb, b in units:
        j = RU[(d, p0, b)]; a_ = c[i + ":POUT"][(r >= w0) & (r <= w1)].mean(); b_ = cr[j + ":POUT"][(rr >= w0) & (rr <= w1)].mean()
        if abs(a_ - b_) > 0.02: sys.exit(f"{i} ({b} {p0:g}) POUT {a_:.3f} vs {j} in {A.ref} {b_:.3f} at the restart: identity wrong")
    print(f"identity cross-checked against {A.ref} at r {w0:.3f}-{w1:.3f}")
print(f"{len(units)} synchronous units:", ", ".join(f"{b or '?'}({p0:g})" for _, _, p0, _, b in units))

def build(var):
    net = split_net()
    for kk, s in var.items():
        nm_ = LINE.get(kk) or (kk[3:] if kk.startswith("lx.") else None)   # S34c sec 58: lx.<line name>=scale for any line (e.g. lx.CYL-MAD=1.3)
        if nm_:
            ix = net.line.index[net.line.name == nm_]
            if not len(ix): raise SystemExit(f"no line named {nm_}: {sorted(net.line.name)}")
            i = ix[0]; net.line.at[i, "x_ohm_per_km"] *= s; net.line.at[i, "r_ohm_per_km"] *= s
    if var.get("frsplit"):                                       # sec 122: French hub split: Baixas (FR, Vic tie) / Argia (FRW, N ties)
        frw = pp.create_bus(net, vn_kv=400.0, name="FRW")
        i = net.line.index[net.line.name == "FR-N"][0]; ln = net.line.loc[i]
        net.line.at[i, "from_bus" if net.bus.name[ln.from_bus] == "FR" else "to_bus"] = frw
    if var.get("vic"):                                           # sec 122: Vic border node on CAT-FR at fraction vic from CAT; HVDC there
        f_ = var["vic"]; vic = pp.create_bus(net, vn_kv=400.0, name="VIC")
        i = net.line.index[net.line.name == "CAT-FR"][0]; ln = net.line.loc[i]; cat_end = "from_bus" if net.bus.name[ln.from_bus] == "CAT" else "to_bus"
        xl, rl_ = ln.x_ohm_per_km * ln.length_km / ln.parallel, ln.r_ohm_per_km * ln.length_km / ln.parallel
        net.line.at[i, cat_end] = vic; net.line.at[i, "x_ohm_per_km"] *= (1 - f_); net.line.at[i, "r_ohm_per_km"] *= (1 - f_)
        pp.create_line_from_parameters(net, net.bus.index[net.bus.name == "CAT"][0], vic, length_km=1.0, r_ohm_per_km=rl_ * f_, x_ohm_per_km=xl * f_,
                                       c_nf_per_km=0.0, max_i_ka=10.0, name="CAT-VIC")
        net.load.at[net.load.index[net.load.name == "HVDC to FR"][0], "bus"] = vic
    pp.runpp(net)                                                # base load flow: Ybus (all branches) and the loads' base V
    BI = {n: i for i, n in zip(net.bus.index, net.bus.name)}; L = net._pd2ppc_lookups["bus"]
    Y = net._ppc["internal"]["Ybus"].toarray(); n0 = len(Y)
    if "BRKMA" in c and c["BRKMA"][k] > 0.5:                     # Morocco tie open (breaker at the Spanish end): take its series /
        for i, ln in net.line.iterrows():                        # shunt admittance out of Ybus; the island keeps its own sources
            ends = {net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]}
            if ends == {"MA", "MA-B"}:
                zb = net.bus.vn_kv[ln.from_bus] ** 2 / SB; z = (ln.r_ohm_per_km + 1j * ln.x_ohm_per_km) * ln.length_km / ln.parallel / zb
                ys = 1 / z; ysh = 1j * W * ln.c_nf_per_km * 1e-9 * ln.length_km * ln.parallel * zb / 2
                a_, b_ = L[ln.from_bus], L[ln.to_bus]
                Y[a_, a_] -= ys + ysh; Y[b_, b_] -= ys + ysh; Y[a_, b_] += ys; Y[b_, a_] += ys
    if (var.get("frsep") and "BRKFR" in c and c["BRKFR"][k] > 0.5) or var.get("_fropen"):   # S32 (claude-mac, opt-in frsep=1): France ties open after separation; _fropen: model-timed (fullnet frmod, sec 28)
        for i, ln in net.line.iterrows():
            if ln["name"] in ("CAT-FR", "FR-N", "CAT-VIC"):
                zb = net.bus.vn_kv[ln.from_bus] ** 2 / SB; z = (ln.r_ohm_per_km + 1j * ln.x_ohm_per_km) * ln.length_km / ln.parallel / zb
                ys = 1 / z; ysh = 1j * W * ln.c_nf_per_km * 1e-9 * ln.length_km * ln.parallel * zb / 2
                a_, b_ = L[ln.from_bus], L[ln.to_bus]
                Y[a_, a_] -= ys + ysh; Y[b_, b_] -= ys + ysh; Y[a_, b_] += ys; Y[b_, a_] += ys
    # France as built: FR - L_CEW - CEW - L_CEE - CEE (ext_grid removed: its admittance is not in Ybus)
    Ya = np.zeros((n0 + 2, n0 + 2), complex); Ya[:n0, :n0] = Y; iw, ie = n0, n0 + 1; ifr = L[BI["FR"]]
    zw = (0.16 + 1j * 16.0 * var.get("cew", 1.0)) / ZB; ze = (0.01 + 1j) * var["xew"] / ZB if var.get("xew") else (0.65 + 1j * 65.0) / ZB   # S34 sec 5: xew [ohm]
    br = ((ifr, iw, zw), (iw, ie, ze))
    if var.get("frsplit"):                                       # each hub half to CE through frsplit x 16 ohm (parallel = 16 at 2)
        ifw = L[BI["FRW"]]; br = ((ifr, iw, zw * var["frsplit"]), (ifw, iw, zw * var["frsplit"]), (iw, ie, ze))
        if var.get("frl"): br += ((ifr, ifw, (0.01 + 1j) * var["frl"] / ZB),)   # optional French Baixas - Argia path [ohm]
    for a_, b_, z in br: y = 1 / z; Ya[a_, a_] += y; Ya[b_, b_] += y; Ya[a_, b_] -= y; Ya[b_, a_] -= y
    idx = lambda b: iw if b == "CEW" else ie if b == "CEE" else L[BI[b]]
    return net, BI, Ya, idx, iw, ie, zw

_RES = None
RESMAP_CALLS = False                                             # sec 118: callers set True for the exact identity below
def resmap():
    """RES_Plant instance -> (plant, bus, Sbase): plant buses from the build log, by VD against the bus V at the run start.
    RESMAP_CALLS (sec 118): by the build itself instead: v2.map instance order = Main.f CALL order, and each CALL RES_PlantDyn
    carries the plant's trip label T_<name> (3rd argument) and Sbase (4th). The VD match swaps plants on one bus (A3_CAC <->
    R8_Caceres, A2_BAD <-> a Badajoz relay plant): wrong MW once the small plants trip."""
    global _RES
    if _RES is not None: return _RES
    if RESMAP_CALLS:
        bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
        for x in re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp):
            if x not in order: order.append(x)
        fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
        cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
        assert len(cl) == len(order), f"{len(order)} RES_Plant instances in the map, {len(cl)} calls"
        blog = open(os.path.join(HERE, f"build_{A.run}.out"), encoding="utf-8", errors="replace").read()
        PL = {m.group(1): (m.group(2), float(m.group(4))) for m in re.finditer(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)", blog)}
        _RES = []
        for i, v in zip(order, cl):
            nm = v[2][2:]; bus, S_ = PL[nm]
            assert abs(S_ - float(v[3])) < 0.1, f"{i} {nm}: Sbase {v[3]} vs build log {S_}"
            _RES.append((i, nm, bus, S_))
        return _RES
    blog = open(os.path.join(HERE, f"build_{A.run}.out"), encoding="utf-8", errors="replace").read() if os.path.exists(os.path.join(HERE, f"build_{A.run}.out")) else ""
    PL = {m.group(1): (m.group(2), float(m.group(4))) for m in re.finditer(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)", blog)}
    _RES, used = [], set()
    for i in sorted({kk.split(":")[0] for kk in c if kk.startswith("RES_Plant(")}):
        vd = c[i + ":VD"][pre].mean(); best = None
        for nm, (bus, S) in PL.items():
            if nm in used: continue
            bb = NB.get(bus, bus.replace("-", "_"))
            if bb not in Q: continue
            dd = abs(np.interp(TP, Q[bb]["t"] - A.t0, Q[bb]["V"]) / VB - vd)
            if best is None or dd < best[0]: best = (dd, nm, bus, S)
        if best: used.add(best[1]); _RES.append((i, best[1], best[2], best[3]))
    return _RES
M20 = {}
def ch(name, kk):                                                # 20-sample mean of a channel at index kk (cached)
    if name not in M20: M20[name] = m20(c[name])
    return M20[name][kk]

def state(var, B=None, kk=None, skip=(), vload=None):
    """Network matrix and injections at index kk (default --at). B = build(var) to reuse; skip = unit buses left out (the
    caller models them). Returns net, BI, Ya, idx, inj_ce, inj_ib, ires, Vm, src, nres, rsrc."""
    kk = k if kk is None else kk; x = r[kk]
    net, BI, Ya0, idx, iw, ie, zw = B or build(var); Ya = Ya0.copy(); n = len(Ya)
    if var.get("fnet"):                                          # S34 sec 154: shunt / line-charging susceptance at the island frequency
        if not hasattr(state, "_fb") or state._fb[0] is not net:  # (PSCAD is EMT: wC and 1/(wL) follow f; this model is at 50 Hz).
            bc, br = {}, {}                                      # per-bus capacitive (lines B/2 + Cint + Qdso) / reactor susceptance, pu
            for _, ln in net.line.iterrows():
                zb_ = net.bus.vn_kv[ln.from_bus] ** 2 / SB; h = W * ln.c_nf_per_km * 1e-9 * ln.length_km * ln.parallel * zb_ / 2
                for bb in (ln.from_bus, ln.to_bus): bc[net.bus.name[bb]] = bc.get(net.bus.name[bb], 0.0) + h
            for _, sh in net.shunt.iterrows():
                bs = -sh.q_mvar * sh.step / SB; d_ = bc if bs > 0 else br; d_[net.bus.name[sh.bus]] = d_.get(net.bus.name[sh.bus], 0.0) + bs
            ks_ = [k_ for k_ in c if k_.startswith("SyncUnit(") and k_.endswith(":Wspd")]
            ce_ = sorted(ks_, key=lambda k_: abs(c[k_][-1] / (2 * np.pi * 50) - 1.0))[:2]   # the two CE equivalents stay near 50 Hz
            state._fb = (net, bc, br, [k_ for k_ in ks_ if k_ not in ce_])
        _, bc, br, ks_ = state._fb; kf = float(np.mean([c[k_][kk] for k_ in ks_])) / (2 * np.pi * 50)
        for bb, v_ in bc.items():
            if bb in BI: Ya[idx(bb), idx(bb)] += 1j * (kf - 1.0) * v_ * var["fnet"]
        for bb, v_ in br.items():
            if bb in BI: Ya[idx(bb), idx(bb)] += 1j * (1.0 / kf - 1.0) * v_ * var["fnet"]
    Vm = {}                                                      # measured phasors per pandapower bus
    for b in buses: Vm[PB.get(b, b)] = ph(b, x)
    if "VIC" in BI: f_ = var.get("vic", 0.5); Vm["VIC"] = Vm["CAT"] * (1 - f_) + Vm["FR"] * f_   # sec 122: unrecorded new buses
    if "FRW" in BI: Vm["FRW"] = Vm["FR"]
    pf, qf = ch("PFR", kk), ch("QFR", kk)                        # P > 0 = export from Spain at FR
    Ifr = np.conj((pf + 1j * qf) / SB / Vm["FR"])               # FR -> CEW
    if var.get("tieadj") and not (var.get("_fropen") or ("BRKFR" in c and c["BRKFR"][kk] > 0.5)):
        # S34 sec 196: catfr / nfr / cew move reactance between the Spanish side of the French hub and the French side. The recorded border
        # current is kept: the hub voltage the record would have had with the scaled ties follows from KCL at the hub (both ties), so the CE
        # voltage behind the scaled X_IW (and the replayed CE EMF) stays as recorded when the total reactance is unchanged.
        num = den = 0.0
        for nm_, b_, k_ in (("CAT-FR", "CAT", "catfr"), ("FR-N", "N", "nfr")):
            ln = net.line.loc[net.line.index[net.line.name == nm_][0]]; z1 = (ln.r_ohm_per_km + 1j * ln.x_ohm_per_km) * ln.length_km / ln.parallel / ZB
            y1 = 1 / z1; y0 = y1 * var.get(k_, 1.0)              # line data already carry the scale; y0 = as built (recorded state)
            num += Vm[b_] * y1 - (Vm[b_] - Vm["FR"]) * y0; den += y1
        Vm["FR"] = num / den
    Vm["CEW"] = Vm["FR"] - zw * Ifr
    # loads: constant admittance at the measured V, PSCAD exponents around the base load flow
    if var.get("lf2") and not hasattr(state, "net_res"):        # sec 118: RES / DSP of zones without a RES_Plant are netted into
        pz = {bus for _, _, bus, _ in resmap()} | {"BAD", "WAN"}   # the load in PSCAD (build_v2.py NET, PLANT_ZONES)
        state.net_res = {}
        for _, s_ in net.sgen.iterrows():
            if s_["name"].startswith(("RES ", "DSP ")) and (z := s_["name"].split()[-1]) not in pz:
                p0_, q0_ = state.net_res.get(z, (0.0, 0.0)); state.net_res[z] = (p0_ + s_.p_mw, q0_ + s_.q_mvar)
        print("lf2: RES netted into loads", {z: round(v_[0]) for z, v_ in state.net_res.items()})
    for i, ld in net.load.iterrows():
        b = net.bus.name[ld.bus]; v = abs((vload or {}).get(b, Vm[b])); v0 = net.res_bus.vm_pu[ld.bus]   # vload: caller's model V
        vf = min(1.5, max(0.5, v))                                # PSCAD: VF = REALPOLE(VPU, 0.02 s) limited to 0.5 .. 1.5 pu
        if var.get("_vf") is not None and b in var["_vf"]: vf = min(1.5, max(0.5, var["_vf"][b]))   # S34 sec 4: caller's filtered V (meter + pole)
        if var.get("lf2"):                                       # sec 118: loads exactly as Main.f of the v18 builds
            nm_ = ld["name"]
            if nm_.startswith("Load "):                          # net load (RES netted), P ~ V^2 VF^-1.2, Q ~ V^2 VF^4, x MZ
                np_, nq_ = state.net_res.get(nm_.split()[-1], (0.0, 0.0)); p, q = (ld.p_mw - np_) * (v / v0) ** 2 * (vf / v0) ** -1.2, (ld.q_mvar - nq_) * (v / v0) ** 2 * (vf / v0) ** (var.get("qexp", 6.0) - 2.0)   # qexp: load Q exponent (built 6; [FR] Table 4-23: 2.9-6.0; S34 sec 165)
                if var.get("pa") is not None and (not var.get("lcat") or b in ("CAT", "CAT-S")) and not b.startswith(("PT", "MA")):
                    vf2 = min(1.5, max(var.get("vfmin", 0.5), v))   # sec 118 option: P ~ V^2 VF^(pa - 2), clamp vfmin (Spanish loads)
                    p = (ld.p_mw - np_) * (v / v0) ** 2 * (vf2 / v0) ** (var["pa"] - 2.0)
                if var.get("mz"):
                    ctry = "MA" if b in ("MA", "MA-B") else "PT" if b.startswith("PT") else "ES"
                    mpt = var["_mpt"] if "_mpt" in var else ch("M_PT", kk); mes = var["_mes"] if "_mes" in var else ch("M_ES", kk)   # sec 121: model LFDD
                    p, q = (s_ * (1.0 if ctry == "MA" else mpt if ctry == "PT" else mes * ch("PVF_CAT" if b == "CAT" else "PVF_MAD", kk)) for s_ in (p, q))
                for key_, t_key, dflt_, pt_ in (("ptdg", "ptdgt", 81.0, True), ("ccl", "cct", 80.1, False)):   # S34 sec 7 (claude-main):
                    if var.get(key_) and kk is not None and r[kk] >= var.get(t_key, dflt_) and b.startswith("PT") == pt_ and not b.startswith("MA"):
                        if not hasattr(state, "lsum_" + key_):    # [FR] Table 3-1 ev 25: PT distributed generation 1,073 MW at 12:33:21.000
                            setattr(state, "lsum_" + key_, sum(l_.p_mw for _, l_ in net.load.iterrows() if l_["name"].startswith("Load ")   # (est.);
                                    and net.bus.name[l_.bus].startswith("PT") == pt_ and not net.bus.name[l_.bus].startswith("MA")))   # ev 12b:
                        p += var[key_] * ld.p_mw / getattr(state, "lsum_" + key_) * (v / v0) ** 2 * (vf / v0) ** -2   # CCGT 165 MW at 20.100:
                                                                                                         # step, constant P, pro rata
                if var.get("nli") and not b.startswith(("PT", "MA")) and kk is not None:   # S32 sec 23: net load increase (embedded
                    if not hasattr(state, "nlsum"):              # generation tripping, [FR] Fig 3-7a "generation loss + net load
                        state.nlsum = sum(l_.p_mw - state.net_res.get(l_["name"].split()[-1], (0.0, 0.0))[0] for _, l_ in net.load.iterrows()
                                          if l_["name"].startswith("Load ") and not net.bus.name[l_.bus].startswith(("PT", "MA")))
                    x_ = min(1.0, max(0.0, (r[kk] - var.get("nl0", 77.0)) / max(var.get("nl1", 79.6) - var.get("nl0", 77.0), 1e-3)))
                    p += var["nli"] * x_ * (ld.p_mw - np_) / state.nlsum * (v / v0) ** 2 * (vf / v0) ** -2   # constant P (embedded gen)
            elif nm_ == "HVDC to FR":                            # R = 160 ohm x VF^2 / MHV: constant P down to VF 0.5
                p, q = ld.p_mw * (ch("MHV", kk) if "MHV" in c else 1.0) * v ** 2 / vf ** 2, 0.0
                if var.get("hvdc"): p = ld.p_mw * (ch("MHV", kk) if "MHV" in c else 1.0) * min(1.0, var["hvdc"] * v)   # VSC current limit: hvdc = Imax x rating / P (2 x 1000 MW at 1,000 MW: 2.2)
            else: p, q = ld.p_mw * v ** 2, ld.q_mvar * v ** 2     # pumps: constant R (shunt_rl)
            if var.get("catls") and b == "CAT" and nm_.startswith("Load "):   # S34 sec 8 (claude-main): share catls of the Catalan zone load
                f_ = var["catls"]; y_ = (p - 1j * q) / SB / v ** 2              # sits behind CAT-S (closer to the Spanish core) instead of at the
                Ya[idx("CAT"), idx("CAT")] += (1 - f_) * y_; Ya[idx("CAT-S"), idx("CAT-S")] += f_ * y_; continue   # border bus (offline test)
            Ya[idx(b), idx(b)] += (p - 1j * q) / SB / v ** 2; continue
        if var.get("ldz"): p, q = ld.p_mw * (v / v0) ** 2, ld.q_mvar * (v / v0) ** 2
        else: p, q = ld.p_mw * (v / v0) ** 2 * (vf / v0) ** -1.2, ld.q_mvar * (v / v0) ** 2 * (vf / v0) ** 4   # G ~ VF^-1.2, B ~ VF^4
        if ld["name"] == "HVDC to FR": p, q = ld.p_mw * (v / v0) ** 2, 0.0   # (old model; lf2 = the built law: constant P)
        Ya[idx(b), idx(b)] += (p - 1j * q) / SB / v ** 2
    if var.get("qcat"): Ya[idx("CAT"), idx("CAT")] += 1j * var["qcat"] / SB
    for k_, v_ in var.items():                                   # S34 sec 160: qsh.<BUS>=Mvar shunt (negative = absorbing, as qcat) from r qshr
        if k_.startswith("qsh.") and x >= var.get("qshr", -1e9) and k_[4:] in BI: Ya[idx(k_[4:]), idx(k_[4:])] += 1j * v_ / SB
    if var.get("tsat") and var.get("tsk"):                       # S34 sec 194: transformer cores as knee flux + air-core reactance. Replaces the
        # V^16 law below for new screens (that law used the unfiltered one-step-old V: numerical ringing, voltages went UP).
        # flux = Vf / (tsvr f), Vf = bus V behind a tstau lag; below the knee tsk no absorption; above it the fundamental of the
        # magnetising current of an ideal core, i(th) = (flux sin th - tsk) / tsx on own rating. tsat GVA spread by load P.
        if not hasattr(state, "_tsw"):
            ps = {}
            for _, ld_ in net.load.iterrows():
                bb = net.bus.name[ld_.bus]
                if ld_["name"].startswith("Load ") and not bb.startswith("MA"): ps[bb] = ps.get(bb, 0.0) + max(ld_.p_mw, 0.0)
            if var.get("tspt"):                                  # tspt: Portuguese rating [GVA], tsat then Spain only (as patch_core --es / --pt)
                tp = sum(w for bb, w in ps.items() if bb.startswith("PT")); te = sum(ps.values()) - tp
                state._tsw = {bb: (w / tp * var["tspt"] / var["tsat"] if bb.startswith("PT") else w / te) for bb, w in ps.items()}
            else: tot = sum(ps.values()); state._tsw = {bb: w / tot for bb, w in ps.items()}
        if not hasattr(state, "_tsf") or x < state._tsf[1] - 0.5: state._tsf = ({}, x)
        vf_, x0_ = state._tsf; dts = max(0.0, x - x0_); state._tsf = (vf_, max(x, x0_))
        fk_ = float(np.median([c[k_][kk] for k_ in state._fb[3]])) / (2 * np.pi * 50) if hasattr(state, "_fb") else 1.0   # median: E3-CAT runs away
        qts = 0.0
        for bb, w in state._tsw.items():
            v_ = abs((vload or {}).get(bb, Vm[bb])); vf_[bb] = vf_.get(bb, v_) + (v_ - vf_.get(bb, v_)) * min(1.0, dts / var.get("tstau", 0.04))
            fl_ = vf_[bb] / (var.get("tsvr", 1.0) * fk_)
            if fl_ <= var["tsk"]: continue
            th_ = np.arcsin(var["tsk"] / fl_); i1_ = 2.0 * fl_ / (np.pi * var.get("tsx", 0.3)) * (np.pi / 2 - th_ - np.sin(2 * th_) / 2)
            y_ = var["tsat"] * 1000.0 * w * i1_ / vf_[bb] / SB; Ya[idx(bb), idx(bb)] += -1j * y_; qts += y_ * SB * v_ ** 2
        state.qts = qts                                          # Mvar absorbed by the cores (all buses), for dumps / checks
    elif var.get("tsat") and x >= var.get("tsr", -1e9):            # tsr: acts from report time r (S34 sec 157: Q-budget probe with tsn=1, tsi=1: a plain reactor of tsat GVar)
    #  S34 sec 156 [hyp]: aggregate transformer magnetising absorption (core saturation),
        if not hasattr(state, "_tsw"):                         # tsat GVA of transformers spread over the Iberian load buses by load P;
            ps = {}                                            # Q = S i0 V^(n+1) (tsi i0 default 0.005 pu, tsn n default 15)
            for _, ld_ in net.load.iterrows():
                bb = net.bus.name[ld_.bus]
                if ld_["name"].startswith("Load ") and not bb.startswith("MA"): ps[bb] = ps.get(bb, 0.0) + max(ld_.p_mw, 0.0)
            tot = sum(ps.values()); state._tsw = {bb: w / tot for bb, w in ps.items()}
        i0, nn = var.get("tsi", 0.005), var.get("tsn", 15.0)
        for bb, w in state._tsw.items():
            v_ = abs((vload or {}).get(bb, Vm[bb]))
            fl_ = v_ / (float(np.mean([c[k_][kk] for k_ in state._fb[3]])) / (2 * np.pi * 50)) if var.get("tsvf") and hasattr(state, "_fb") else v_   # tsvf: flux ~ V/f (S34 sec 167)
            f0_ = state.__dict__.setdefault("_ts0", {}).setdefault(bb, fl_)   # only the rise above the first step (pre-event state unchanged)
            Ya[idx(bb), idx(bb)] += -1j * var["tsat"] * 1000.0 * w * i0 * max(0.0, fl_ ** (nn + 1.0) - f0_ ** (nn + 1.0)) / v_ ** 2 / SB
    if var.get("dsoshed"):                                       # S32 (claude-mac): the fitted distribution shunts (Qdso) leave with
        mes_ = var["_mes"] if "_mes" in var else ch("M_ES", kk); mpt_ = var["_mpt"] if "_mpt" in var else ch("M_PT", kk)   # sec 28: lfsh             # the shed load (LFDD): admittance x (1 - M) taken out of Ybus
        for i, sh in net.shunt.iterrows():
            if not sh["name"].startswith("Qdso"): continue
            b = net.bus.name[sh.bus]; m_ = mpt_ if b.startswith("PT") else mes_
            Ya[idx(b), idx(b)] -= var["dsoshed"] * (1 - m_) * (sh.p_mw - 1j * sh.q_mvar) / SB
    if var.get("dsoq") is not None or any(k_.startswith("dsoq.") for k_ in var):   # S34 sec 166: dsoq.<ZONE> per-zone override                             # S34 sec 164 [fit to FR Fig 4-84]: DSO net reactive (load Q + Qdso) of each Spanish zone
        if not hasattr(state, "_dsoq") or state._dsoq[0] is not net:   # set to dsoq x zone load P (Fig 4-84: ~ -0.15, DSOs inject); the difference to the
            dd = {}                                              # calibrated net goes into a TSO-side shunt that LFDD does not shed, so the
            for _, ld_ in net.load.iterrows():                   # pre-event state is unchanged; the shed share of each feeder then carries
                bb = net.bus.name[ld_.bus]                       # its true net Q (dsoz: comma list of zones, default all Spanish load zones)
                if ld_["name"].startswith("Load ") and not bb.startswith(("PT", "MA")): dd.setdefault(bb, [0.0, 0.0])[0] += ld_.p_mw; dd[bb][1] += ld_.q_mvar
            for _, sh_ in net.shunt.iterrows():
                bb = net.bus.name[sh_.bus]
                if sh_["name"].startswith("Qdso") and bb in dd: dd[bb][1] += sh_.q_mvar * sh_.step
            state._dsoq = (net, dd)
        zs_ = ["WAN", "SE", "SCE", "BAD", "GRA", "CAC"] if var.get("dsosw") else list(state._dsoq[1]); mes__ = var["_mes"] if "_mes" in var else ch("M_ES", kk)
        for bb in zs_:
            if bb not in state._dsoq[1] or bb not in BI: continue
            qp_ = var.get(f"dsoq.{bb}", var.get("dsoq"))
            if qp_ is None: continue
            p_, qn_ = state._dsoq[1][bb]; dq = qp_ * p_ - qn_          # change of the shed (DSO) part, Mvar at 1 pu (+ absorbing)
            vv = abs((vload or {}).get(bb, Vm[bb]))
            Ya[idx(bb), idx(bb)] += -1j * dq * (mes__ - 1.0) / SB             # = dq x M on the DSO side minus dq on the TSO side (unshed)
    if var.get("captrip"):                                       # S34 sec 167 [hyp; FR p.190: Portugal applies OV protection to shunt capacitors]:
        # sec 180: as patch_captrip in PSCAD: the latch survives network rebuilds (events), the timer is an integral of the time
        # above capv that never resets (master:integral of the compare output), on the model's bus voltage; new state only when a
        # new pass starts (time goes back)
        if not hasattr(state, "_cap") or x < state._cap[2] - 0.5: state._cap = ({}, {}, x)
        lat, tov, _ = state._cap; dtc = max(0.0, x - state._cap[2]); state._cap = (lat, tov, max(x, state._cap[2]))
        for _, sh_ in net.shunt.iterrows():
            bb = net.bus.name[sh_.bus]
            if not sh_["name"].startswith("Qdso") or sh_.q_mvar >= 0 or bb not in BI: continue
            vv = abs((vload or {}).get(bb, Vm[bb]))
            if vv > var.get("capv", 1.10):
                tov[bb] = tov.get(bb, 0.0) + dtc
            elif var.get("capreset"):
                tov[bb] = 0.0   # sec 185: definite-time timer resets when V falls below the setting
            if tov.get(bb, 0.0) >= var.get("capt", 0.2) and not lat.get(bb):
                lat[bb] = True; print(f"captrip: {bb} latched at r {x:.3f} (|V| {vv:.4f} pu)", flush=True)
            if lat.get(bb):
                m_ = (ch("M_PT", kk) if bb.startswith("PT") else ch("M_ES", kk)) if var.get("dsoshed") else 1.0
                Ya[idx(bb), idx(bb)] -= var["captrip"] * m_ * (-1j * sh_.q_mvar) / SB   # remove that share of the (unshed) capacitance
    inj_ce, inj_ib = np.zeros(n, complex), np.zeros(n, complex); src = []; state.ids = []   # sec 118: unit id per src entry
    xt = {net.bus.name[tr.lv_bus]: tr.vk_percent / 100 * SB / tr.sn_mva for _, tr in net.trafo.iterrows()}
    Iw = Ifr                                                     # KCL at CEW: from FR + CEW unit = to CEE
    for i, d, p0, sb, b in sorted(units, key=lambda u: u[4] == "CEE"):
        if b is None: continue
        if b in skip: continue
        s = (ch(i + ":POUT", kk) + 1j * ch(i + ":QOUT", kk)) * sb / SB
        if abs(s) < 1e-3: continue                               # off (breaker / trip)
        if var.get("poff") and i.startswith("PumpUnit") and abs(s) * SB / sb < var["poff"]: continue   # S34 sec 4 (claude-main): a
        # tripped pump motor records |S| ~ 0.003 pu of its own base (residual current at the open breaker): above 1e-3 on 100 MVA, so it
        # stayed in the network as a free-running EMF coasting down to 39-47 Hz; poff (own-base pu, e.g. 0.02) takes it out
        if b.endswith(" term"):                                  # unit transformer: terminal V from the HV bus
            hv = net.bus.name[net.trafo.hv_bus[net.trafo.lv_bus == BI[b]].iloc[0]]; Vh = Vm[hv]
            I = np.conj(s / Vh); Vt = Vh + 1j * xt[b] * I
            if var.get("vtx") and b in Vm and b != hv:           # S34 sec 4 (claude-main): S is the TERMINAL power: where the terminal is
                Vt = Vm[b]; I = np.conj(s / Vt)                  # recorded (Morocco term, 15 % transformer: the one-step conj(s / Vh) form
                # was ~10 % off, +341 MW static error) use it. Units behind 3 % transformers keep the one-step form (<= 20 MW): the exact
                # solve there made the replayed Catalan EMFs follow the recorded slip and broke the v18 lever check t803 (S34 sec 4)
        elif b == "CEE":
            Vt = Vm["CEW"] - (0.65 + 1j * 65.0) / ZB * Iw; I = np.conj(s / Vt); Vm["CEE"] = Vt
        else:
            Vt = Vm[b]; I = np.conj(s / Vt)
            if b == "CEW": Iw = Iw + I
        xd_ = var.get("xdce", A.xd) if b in ("CEW", "CEE") else A.xd   # sec 29: xdce = CE units' own xd
        if var.get("_xdu") and i in var["_xdu"] and not (b in ("CEW", "CEE") and "xdce" in var): xd_ = var["_xdu"][i]   # S34 sec 4: per-unit X'd / X''d
        y = 1 / (1j * xd_ * SB / sb); E = Vt + I / y
        if not np.isfinite(E): sys.exit(f"source {i} at {b}: EMF not finite (s {s}, Vt {Vt})")
        Ya[idx(b), idx(b)] += y; (inj_ce if b in ("CEW", "CEE") else inj_ib)[idx(b)] += y * E; src.append((b, E, y)); state.ids.append(i)
    # RES: current injections (rotate with the Iberian side)
    ires = np.zeros(n, complex); nres = 0; rsrc = []
    for i, nm, bus, S in resmap():
        VD, VQ, ID, IQ = (ch(i + f":{q_}", kk) for q_ in ("VD", "VQ", "ID", "IQ"))
        s = ((VD * ID + VQ * IQ) + 1j * (VQ * ID - VD * IQ) * (-1.0 if var.get("lf2") else 1.0)) * S / SB   # sec 118: Q sign (RES Kpf -0.15 absorbs)
        if var.get("rres") is not None and ch(i + ":TRIP", kk) > 0.5: s = s * var["rres"]   # S32 sec 22 (claude-mac): tripped plant's
        # terminal current (its filter Cf only) scaled; 0 = the inverter's filter leaves with the inverter (fix 2)
        if not np.isfinite(s / Vm[bus]): sys.exit(f"RES {i} ({nm} at {bus}): injection not finite (s {s}, V {Vm[bus]})")
        ires[idx(bus)] += np.conj(s / Vm[bus]); nres += 1; rsrc.append((bus, np.conj(s / Vm[bus])))
    return net, BI, Ya, idx, inj_ce, inj_ib, ires, Vm, src, nres, rsrc

def run(name, var):
    net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, _ = state(var); Z = np.linalg.inv(Ya)
    sel = ["FR", "CAT", "CAT-S", "N", "ARA", "VAL", "MAD", "CYL", "NW", "SCE"]
    if name == "base":
        V0 = Z @ (ice + iib + ires)
        print(f"check at r {A.at}: {len(src)} EMF sources, {nres} RES injections; kV model / PSCAD, angle rel. MAD model / PSCAD")
        am, ap_ = np.angle(V0[idx('MAD')]), np.angle(Vm["MAD"])
        print("  " + "  ".join(f"{b} {abs(V0[idx(b)]) * VB:.0f}/{abs(Vm[b]) * VB:.0f} {np.degrees(np.angle(V0[idx(b)]) - am):.0f}/{np.degrees(np.angle(Vm[b]) - ap_):.0f}" for b in sel))
    print(f"{name:22s} d(CE)  " + " ".join(f"{b:>6s}" for b in sel) + "   lowest")
    for d in (0, 60, 90, 120, 150, 180):
        rot = np.exp(1j * np.radians(d)); V = Z @ (ice * rot + iib + ires)
        vv = {b: abs(V[idx(b)]) * VB for b in sel}
        allv = {nm: abs(V[idx(nm)]) * VB for nm in BI if net.bus.vn_kv[BI[nm]] >= 300}
        lo = min(allv, key=allv.get)
        print(f"{'':22s} {d:5d}  " + " ".join(f"{vv[b]:6.0f}" for b in sel) + f"   {lo} {allv[lo]:.0f}")

CATU = ("G2 Cat nuclear A term", "G3 Cat nuclear B term", "CAT")
def attrib(x0):
    """Which source group's change since r x0 makes the state at r --at: each group in turn set back to its r x0 phasors
    (turned by the Iberian reference angle: the non-Catalan Iberian EMFs, |y E|-weighted), network / loads of r --at."""
    global k
    k1 = k; k = int(np.searchsorted(r, x0)); s0 = state({}); k = k1
    net, BI, Ya, idx, ice, iib, ires, Vm, src1, nres, rs1 = state({}); Z = np.linalg.inv(Ya); src0, rs0 = s0[8], s0[10]
    ib = lambda S: sum(y * E for b, E, y in S if b not in ("CEW", "CEE") and b not in CATU)
    th = np.exp(1j * np.angle(ib(src1) / ib(src0)))
    G = {"CE (CEW, CEE)": lambda b: b in ("CEW", "CEE"), "Catalan units (G2, G3, E3-CAT)": lambda b: b in CATU,
         "other Iberian units": lambda b: b not in ("CEW", "CEE") and b not in CATU}
    def inj(src_set, res_set):
        v = np.zeros(len(Ya), complex)
        for b, E, y in src_set: v[idx(b)] += y * E
        for b, I in res_set: v[idx(b)] += I
        return v
    d0 = {b: (E, y) for b, E, y in src0}
    sel = ["FR", "CAT", "CAT-S", "N", "ARA", "MAD", "WAN", "BAD-TS", "SCE"]   # S32 (claude-mac): + the southern buses (overvoltage)
    print(f"attribution at r {A.at} (group set back to r {x0}, turned {np.degrees(np.angle(th)):.0f} deg with Iberia): 400 kV kV")
    print(f"{'':34s} " + " ".join(f"{b:>6s}" for b in sel))
    def show(nm, v):
        V = Z @ v; print(f"  {nm:32s} " + " ".join(f"{abs(V[idx(b)]) * VB:6.0f}" for b in sel))
    show("as at r --at", inj(src1, rs1))
    for nm, f in G.items():
        sw = [(b, d0[b][0] * th, y) if f(b) and b in d0 else (b, E, y) for b, E, y in src1]
        show(f"{nm} as r {x0}", inj(sw, rs1))
    show(f"RES injections as r {x0}", inj(src1, [(b, I * th) for b, I in rs0]))
    show(f"all Iberian sources as r {x0}", inj([(b, d0[b][0] * th, y) if b not in ("CEW", "CEE") and b in d0 else (b, E, y) for b, E, y in src1], [(b, I * th) for b, I in rs0]))
    if os.environ.get("ATTRIB_UNITS") == "1":                    # S32 (claude-mac): per unit, its EMF magnitude set back to r x0
        E1 = {b: E for b, E, y in src1}
        for sb_ in [b for b, E, y in src1 if b not in ("CEW", "CEE") and b in d0]:
            sw_m = [(b, abs(d0[b][0]) * np.exp(1j * np.angle(E)) if b == sb_ else E, y) for b, E, y in src1]
            show(f"{sb_[:16]} |E| r{x0:g} ({abs(E1[sb_]) - abs(d0[sb_][0]):+.3f})", inj(sw_m, rs1))

if __name__ == "__main__":
    L2 = {"lf2": 1.0, "mz": 1.0} if A.lf2 else {}
    if A.lf2: RESMAP_CALLS = True; resmap(); centre_phasors(A.at - 0.2, A.at + 0.2)
    if A.attrib is not None: attrib(A.attrib); sys.exit()
    run("base", dict(L2))
    for v in A.var:
        nm, kv = v.split(":"); run(nm, dict(L2, **{kk: float(s) for kk, s in (x.split("=") for x in kv.split(","))}))
