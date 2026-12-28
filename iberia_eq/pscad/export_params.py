r"""Generated parameter list of a run, read from the BUILT cases of its chain (not the intended patches) - for the papers
(request of the paper session, 2026-12-23; RUNLOG S36 sec 8).

usage: python iberia_eq\pscad\export_params.py <run> [--out data\params]
   e.g. python iberia_eq\pscad\export_params.py v67Y6k3ec
The chain is found from the run logs: v2_runs\<run>\run.log names its work case and the snapshot it started from
(<previous run>.snp), back to stage A. Writes <out>\<run>_params.csv (group, component, bus, parameter, symbol, value, unit,
stage, source, tag) and <out>\<run>_params.json (run, chain, commit, builds, solver step, PSCAD version, component counts).
tag: FR / CA / EXT / fit / inf; source "missing" where no SOURCES.md section or report page is recorded here (gaps stay visible).
Groups: 1 OV relays, 2 other protection / frequency functions, 3 synchronous units and pumps, 4 converter plants,
5 equivalents, 6 loads and drivers, 7 events scheduled by time, 8 values that differ between stages.
"""
import argparse, collections, csv, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
WORK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); RUNS = os.environ.get("PSCAD_RUNS", os.path.join(WORK, "v2_runs"))
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", default=os.path.join(REPO, "data", "params")); a = ap.parse_args()

# ---------------- chain from the run logs ----------------
def runinfo(run):
    txt = open(os.path.join(RUNS, run, "run.log"), encoding="utf-8", errors="replace").read()
    work = re.search(r"work: (\S+)", txt).group(1); snap = re.search(r"'startup_filename': '([^']+)'", txt)
    st = re.search(r"'StartType': '([^']+)'", txt)
    return work, (snap.group(1)[:-4] if snap and st and st.group(1) == "FROM_SNAP_FILE" else None)
chain, run = [], a.run
while run:
    try: work, prev = runinfo(run)
    except (FileNotFoundError, AttributeError): break
    chain.insert(0, (run, work)); run = prev if prev and prev != run else None
STAGES = {}                                   # stage label -> (run, case folder)
lab_of = lambda r: "A" if r.endswith("a") else "B1" if r.endswith("b1") else "B2" if r.endswith("b") else "C" if r.endswith("c") else r
for r, w in chain: STAGES[lab_of(r)] = (r, w)
print("chain:", " -> ".join(f"{lab_of(r)} {r} ({os.path.basename(w)})" for r, w in chain))

pv = lambda u: {p.get("name"): p.get("value") for p in u.iter("param")}
G = 18
def load(case):
    root = ET.parse(os.path.join(case, "v2.pscx")).getroot()
    main = next(d for d in root.iter("Definition") if d.get("name") == "Main"); us = list(main.iter("User"))
    L = collections.defaultdict(list)
    for u in us:
        if u.get("defn") == "master:datalabel": L[(int(u.get("x")) // G, int(u.get("y")) // G)].append(pv(u)["Name"])
    return root, us, L
def out_label(L, u, skip=("TR", "FTEST", "UFEN", "ZERO", "ONE_")):
    x, y = int(u.get("x")) // G, int(u.get("y")) // G
    for dx in (2, 3, 1, 4):
        n = [k for k in L.get((x + dx, y), []) if k not in skip]
        if n: return n[0]
    near = sorted({k for (i, j), ns in L.items() if abs(i - x) <= 4 and abs(j - y) <= 2 for k in ns if k not in skip})
    return near[0] if near else ""

# ---------------- names, buses, sources ----------------
NAMED = {"394.44": ("R1 Granada (event 3)", "GRA-TS", 417.9), "646.67": ("R2 Badajoz 4a", "BAD-TS", 435.0), "161.11": ("R3 Badajoz 4b", "BAD-TS", 438.7),
         "131.11": ("R4 Badajoz 5b1", "BAD-TS", 443.0), "120": ("R7 Badajoz TS3 6a3", "BAD-TS", 447.7), "611.11": ("R6 Sevilla 5a2", "WAN-TS", 437.7),
         "170": ("R9 Cadiz 6a7", "WAN-TS", 451.3), "87.22": ("R8 Caceres 6a4", "CAC", 444.3), "130": ("R5 Segovia 5a1", "CYL", 436.5),
         "171.11": ("R10 Malaga 6a8", "GRA", 448.6), "588.89": ("R11 Cuenca 6b", "VAL", 448.6)}
AGG = {"1902.22": "WAN", "1536.67": "BAD", "1541.67": "CAC", "3988.89": "SCE", "1421.11": "GRA", "1497.78": "SE", "998.89": "missing",
       "2015.56": "missing", "2978.89": "missing", "1784.44": "missing"}
SYNC = {"660": ("G1 Almaraz II", "CAC"), "1045": ("G2 Cat nuclear A", "CAT"), "1692": ("G3 Cat nuclear B", "CAT"), "570": ("G4 N thermal", "N"),
        "290": ("G5 N hydro", "N"), "320": ("G6 SW CCGT", "GRA"), "330": ("G7 E CCGT", "VAL"), "600": ("G8 PT conventional", "PT"),
        "4033.4": ("Morocco equivalent", "MA"), "-795": ("France / CE-West equivalent", "FR"), "0": ("CE equivalent (inertia)", "CE"),
        "1520": ("E embedded unit", "missing"), "760": ("E embedded unit", "missing"), "1035": ("E embedded unit", "missing"),
        "621": ("E embedded unit", "missing"), "414": ("E embedded unit", "missing"), "535": ("E embedded unit", "missing")}
PUMPS = {"-1049": ("M1 Duero pumps", "PS-CYL"), "-1017": ("M2 Ebro pumps", "PS-ARA"), "-381": ("M3 PT pump", "PS-PT"), "-450": ("M4 PT pump", "PS-PT"),
         "-438": ("M5 PT pump", "PS-PT"), "-470": ("M6 PT pump", "PS-PT"), "-359": ("M7 PT pump", "PS-PT"),
         "-908": ("M5+M6 PT pumps (v97)", "PS-PT")}
f = lambda s: f"{float(s):g}"
SRC_RES_NAMED = ("SOURCES 21; [FR] Table 3-3 p.144-145 (V at trip)", "fit")
# signal-label prefix -> (group, description, unit of X, source, tag)
CMPCLS = [(r"^BRKM[1-2]b$", 2, "Spanish pump trip, under-frequency", "Hz", "[FR] Table 3-9", "FR"),
          (r"^BRKM[3-7]b$", 2, "Portuguese pump trip, under-frequency", "Hz", "[FR] Table 3-11", "FR"),
          (r"^SES\db$", 2, "Spanish LFDD stage", "Hz", "[FR] Tables 3-9 / 3-10", "FR"),
          (r"^SPT\db$", 2, "Portuguese LFDD / industry / DSO-generation stage", "Hz", "[FR] Tables 3-4, 3-12, 3-13", "FR"),
          (r"^BRKMAb$", 2, "Morocco tie under-frequency transfer trip", "Hz", "[CA] p.55-57 (49.4 Hz, 50 ms [inf])", "inf"),
          (r"^HVB$", 7, "HVDC France blocked (event 51)", "s", "[FR] Table 3-1 event 51", "FR"),
          (r"^PTDGs$", 7, "Portuguese DSO generation loss (event 25, 1,073 MW)", "s", "[FR] Table 3-1 event 25", "FR"),
          (r"^UN\d+$", 7, "unnamed Table 3-1 loss", "s", "[FR] Table 3-1", "FR"),
          (r"^E[NS]\d+$", 7, "RES driver step, events 2a / 2b", "s", "[FR] Table 3-1 / p.122-126", "FR"),
          (r"^BRKFRt$", 7, "France AC tie time back-up", "s", "missing", "inf"),
          (r"^PV(EN|NOT)$", 6, "rooftop-PV latch enable", "s", "RUNLOG S34 sec 22", "inf")]
rows = []
def add(group, comp, bus, par, sym, val, unit, stage, src, tag): rows.append(dict(group=group, component=comp, bus=bus, parameter=par, symbol=sym,
                                                                                   value=val, unit=unit, stage=stage, source=src, tag=tag))
# ---------------- read every stage ----------------
DATA = {}
for st in ("B1", "B2", "C"):
    if st in STAGES: DATA[st] = load(STAGES[st][1])
ref = "C" if "C" in DATA else list(DATA)[-1]
root, us, L = DATA[ref]
for u in us:
    d = u.get("defn"); p = pv(u)
    if d == "v2:RES_Plant":
        sb = f(p["Sbase"]); nm, bus, vrep = NAMED.get(sb, (None, None, None))
        comp = nm or f"zone aggregate Sbase {sb}"; bus = bus or AGG.get(sb, "missing")
        src, tag = SRC_RES_NAMED if nm else ("RUNLOG S31 sec 39 (stage thresholds vs own pre-event V); [FR] Table 3-1", "fit")
        if nm and sb == "394.44": src = "RUNLOG S36 sec 7 (own-node threshold fitted to r 57.22); [FR] p.145-146"
        n = int(float(p.get("Nsub", "1")))
        for k in range(1, (n if not nm else 1) + 1):
            vt = float(p[f"Vt{k}"]); tt = p[f"Tt{k}"]; sh = p.get(f"Share{k}", "1")
            if vt >= 1.2 and not nm: continue
            add(1, comp, bus, f"stage {k} threshold", f"Vt{k}", f"{vt:.4f} pu = {vt * 400:.1f} kV", "pu / kV", "all", src, tag)
            add(1, comp, bus, f"stage {k} pickup time", f"Tt{k}", tt, "s", "all", src if nm else "SOURCES 21 (0.1 s)", tag)
            add(1, comp, bus, f"stage {k} share of plant MW", f"Share{k}", sh, "-", "all", src, tag)
        add(1, comp, bus, "measurement filter (release)", "Trel", p.get("Trel"), "s", "all", "missing", "inf")
        add(1, comp, bus, "measuring side (0 plant terminal VDF, 1 POI RMS)", "MeasSide", p.get("MeasSide"), "-", "all", "RUNLOG S36 sec 5", "inf")
        add(1, comp, bus, "relay hysteresis (cmphys HY in RES_Plant)", "HY", "0.05", "pu", "all", "SOURCES 21 (hysteresis)", "inf")
        if float(p.get("Tforce", "1e9")) < 1e5: add(7, comp, bus, "FORCED trip time (scheduled)", "Tforce", f"t {float(p['Tforce']):.3f} = r {float(p['Tforce']) - 12:.3f}", "s", "all", "missing", "fit")
        add(4, comp, bus, "rating", "Sbase", sb, "MVA", "all", "SOURCES 4 / [FR] Table 3-3", "FR" if nm else "inf")
        add(4, comp, bus, "Q/P feed-forward", "Kpf", p.get("Kpf"), "-", "all", "[CA] p.42 / [FR] Fig 4-2", "fit")
        for k_, u_ in (("Imax", "pu"), ("Ki", "-"), ("Kv", "-"), ("RampLim", "pu/s"), ("Qmode", "-"), ("Vset", "pu")):
            add(4, comp, bus, k_, k_, p.get(k_), u_, "all", "missing", "inf")
    elif d in ("v2:SyncUnit", "v2:PumpUnit"):
        key = f(p["P0"]); nm, bus = (PUMPS if d.endswith("PumpUnit") else SYNC).get(key, (f"unit P0 {key}", "missing"))
        grp = 5 if bus in ("FR", "CE", "MA") else 3
        for k_, u_ in (("P0", "MW"), ("Q0", "Mvar"), ("Sbase", "MVA"), ("H", "s"), ("KA", "-"), ("ExTA", "s"), ("Kuel", "-"), ("Uelq", "pu"), ("PSSK", "-"),
                       ("Kgov", "pu"), ("Tgov", "s"), ("Kdrp", "-"), ("GovLim", "pu"), ("Kiq", "-"), ("Ttrip", "s"), ("Ptrip", "pu"), ("Wuf", "pu"), ("Wof", "pu")):
            if k_ in p: add(grp, nm, bus, k_, k_, p[k_], u_, "all", "SOURCES 6 (inertia)" if k_ == "H" else "missing", "inf")
        add(grp, nm, bus, "PSS", "PSS on/off", "on" if float(p.get("PSSK", "0")) != 0 else "off", "-", "all", "missing", "inf")
        if float(p.get("Ttrip", "1e6")) < 1e5: add(7, nm, bus, "unit trip time (scheduled)", "Ttrip", f"t {p['Ttrip']} = r {float(p['Ttrip']) - 12:.3f}", "s", "all", "[FR] Table 3-1", "FR")
    elif d == "master:source3":
        for k_ in ("Es", "F", "Z1", "Phi1", "MVA", "Type"): add(5, "source3 " + (p.get("Name") or ""), "missing", k_, k_, p.get(k_), "", "all", "missing", "inf")
    elif d == "master:compare":
        lab = out_label(L, u)
        for rx, grp, desc, unit, src, tag in CMPCLS:
            if re.match(rx, lab):
                x = float(p["X"])
                if unit == "s":
                    if x >= 999: add(grp, desc, "", f"{lab} (disabled)", "X", p["X"], "s", "all", src, tag); break
                    add(grp, desc, "", lab, "X", f"t {x:.3f} = r {x - 12:.3f}", "s", "all", src, tag)
                else: add(grp, desc, "", lab, "X", p["X"], unit, "all", src, tag)
                break
    elif d == "master:gain":
        lab = out_label(L, u)
        if re.match(r"^UNw\d+$", lab): add(7, "unnamed Table 3-1 loss", "", lab, "G (MW = -G x 12943)", f"{float(p['G']):g} -> {-float(p['G']) * 12943:.0f} MW", "pu of PS", "all", "[FR] Table 3-1; patch_unscale (uscale)", "fit")
    elif d == "master:upramp":
        lab = out_label(L, u)
        add(6, "pre-event driver / ramp " + lab, "", lab, "X1, X2, Y2", f"{p.get('X1')}, {p.get('X2')}, {p.get('Y2')}", "s, s, pu", "all", "[FR] Fig 3-5 shape; RUNLOG S36 sec 1", "fit")
    elif d in ("master:varrlc", "v2:varrlc0"):
        add(6, "shunt " + (p.get("Name") or ""), "", "C", "C", p.get("C"), "uF", "all", "RUNLOG S34 sec 212 (CSH trims)", "fit")
    elif d == "master:gain" or d == "master:const":
        pass
# rooftop-PV latch gains (PVa / PVo / PVm) and load exponents are gains/consts with labels
for u in us:
    if u.get("defn") in ("master:gain", "master:const", "master:x_power_y"):
        lab = out_label(L, u); p = pv(u)
        if re.match(r"^PV(a|o|m)_?\w*$|^PV[aom]", lab or ""): add(6, "rooftop-PV latch " + lab, "", lab, "G / Value", p.get("G") or p.get("Value"), "-", "all", "RUNLOG S34 sec 22, S36 sec 1; [FR] Fig 4-80 p.289", "fit")
        elif u.get("defn") == "master:x_power_y" and lab: add(6, "load model exponent (x^y block) " + lab, "", lab, "Y", p.get("y"), "-", "all", "missing", "inf")
# ---------------- group 8: differences between stages ----------------
ids = {}
for st, (r_, us_, L_) in DATA.items():
    for u in us_:
        if u.get("defn") in ("master:datalabel", "master:nodelabel", "master:pgb", "master:annotation"): continue
        ids.setdefault(u.get("id"), {})[st] = (u.get("defn"), pv(u))
ndiff = 0
for cid, per in ids.items():
    sts = list(per)
    if len(sts) < 2: continue
    keys = set().union(*[set(v[1]) for v in per.values()])
    for k in sorted(keys):
        vals = {s: per[s][1].get(k) for s in sts}
        if len(set(vals.values())) > 1:
            ndiff += 1; why = "parameter absent in an earlier stage (definition changed)" if None in vals.values() else k
            add(8, f"{per[sts[0]][0]} id {cid}", "", why, k, " | ".join(f"{s} {v}" for s, v in vals.items()), "", "/".join(sts), "missing", "inf")
# ---------------- write ----------------
os.makedirs(a.out, exist_ok=True); csvp = os.path.join(a.out, f"{a.run}_params.csv")
with open(csvp, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["group", "component", "bus", "parameter", "symbol", "value", "unit", "stage", "source", "tag"]); w.writeheader()
    for r_ in sorted(rows, key=lambda r: (r["group"], r["component"])): w.writerow(r_)
st_ = next(pl for pl in root.iter("paramlist") if pl.get("name") == "Settings"); S = {q.get("name"): q.get("value") for q in st_}
cnt = collections.Counter(u.get("defn") for u in us)
commit = subprocess.run(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
J = dict(run=a.run, chain=[{"stage": lab_of(r), "run": r, "build": os.path.basename(w_)} for r, w_ in chain], git_commit=commit,
         solver_step_us=S.get("time_step"), sample_step_us=S.get("sample_step"), pscad_version=root.get("version"),
         counts=dict(bus_labels=len({pv(u)["Name"] for u in us if u.get("defn") == "master:nodelabel"}), synchronous_units=cnt["v2:SyncUnit"],
                     pumps=cnt["v2:PumpUnit"], converter_plants=cnt["v2:RES_Plant"], lines=cnt["master:pi_section"], breakers=cnt["master:breaker3"],
                     transformers=cnt["master:xfmr-3p2w"]),
         rows=len(rows), stage_differences=ndiff, missing_sources=sum(r_["source"] == "missing" for r_ in rows))
json.dump(J, open(os.path.join(a.out, f"{a.run}_params.json"), "w"), indent=1)
print(f"{csvp}: {len(rows)} rows, {ndiff} stage differences, {J['missing_sources']} without source"); print(json.dumps(J["counts"]))
