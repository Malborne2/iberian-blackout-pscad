r"""G and C stages of the v112 Part II runs (paper 2026-12-30). One set of values for every run, never refitted per measure:
  G values: Granada Vt1 = 1.0342 + shift (0.5 s), Badajoz 4a Vt1 = 1.0772 + shift (11.0 s), shift = last 0.5 s of the lagged relay voltage
            of v112kb1 against v102kb1 (relay_shift.py, paper RUNLOG sec 194). Refused if Granada's lagged voltage in v112kb1 reaches Vt1.
  C values: the plant levels shifted from the v112 G record v112geb (shift_levels.py, as night_c.py), with the G relay settings, and the
            small-PV v0 of each load bus = highest voltage held for 1 s in v112geb before r 76, plus 0.5 kV.
usage: python v112_run.py g <ref|ref2|gfm|p4|p7|p1|p4e|p10|gfm34|p3f|p2r|p5> <cpu> [--dry]
       python v112_run.py c <REF|gfm..p3f|p2r|p5|P5c|P6a|P6b|C1|C2|P2s1|P2s2|P2s3|P8|ge2C|kgC> <cpu> [--dry]
       python v112_run.py chk            (exit 0 only if the v112p2REF record has collapsed: median machine frequency below 47.5 Hz)
--stand-in <K record> <K build> <G record> <G build base>: dry test on another chain's records."""
import json, os, re, shutil, subprocess, sys, time
import numpy as np
from scipy.signal import lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "mitigation", "part2v2"))
import night_common as n
from legacy_out import load
import p2_spec
W = n.W; LONG = ("gfm", "p4", "p7", "p1", "p4e", "p10", "gfm34", "p3f", "p10s800")
BUS = "ARA BAD CAC CAT CYL GRA MAD N NW SCE SE VAL WAN".split(); WIDTH = 6.0
DRY = "--dry" in sys.argv
KREC, KB, GREC, GBASE = ("v112kb1", "v112k", "v112ge2b", "v112ge2")   # paper sec 219: ge2 = 4a Vt1 1.0703
if "--stand-in" in sys.argv:
    i = sys.argv.index("--stand-in"); KREC, KB, GREC, GBASE = sys.argv[i + 1:i + 5]
GV = os.path.join(HERE, "v112_gvalues.json"); CREF = os.environ.get("V112_CREF") or os.path.join(HERE, "stagec_night_v112ge2C.txt")
# paper 2026-12-30, round 2: Granada (RES_Plant 0) and 4a (RES_Plant 3) forced as v112kg, by timer, nothing else
FG = {"394.44": "Vt1=1.5000,Tt1=0.02,Trel=0.15,Tforce=69.220", "646.67": "Vt1=1.2000,Tt1=0.42,Trel=0.15,Tforce=88.443"}
FORCED_ALLOW = r"RES_Plant [03] P0  (Tforce 1e9 -> (69\.220|88\.443)|Tt1 [\d.]+ -> 0\.(02|42)|Vt1 [\d.]+ -> (1\.5000|1\.2000))$"
FORCED = ("gfm", "p1", "p4", "p4e", "p10s800", "gfm34", "p3f", "p5", "p2r")
RUNG_ALLOW = r"varrlc0\s+\d+\s+VLoad_GRA\s+AR\s+150\.00\s+->\s+{}\.00$"
OLD_G = ("gfm", "gfm34", "p3f", "p1")                     # their G ran with 4a at 1.07295: relay check before C (paper sec 219)

def lagged(rec, build):
    bf = f"{W}/{build}/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    cl = [[q.strip() for q in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
    t, c = load(f"{W}/v2_runs/{rec}", "v2"); r = np.asarray(t) - 12; al = .001 / .151; d = {}
    for o, a in zip(order, cl):
        v = np.asarray(c[o + ":VDF"], float)[:len(r)]; d[a[2]] = lfilter([al], [1, al - 1], v, zi=[v[0] * (1 - al)])[0]
    return r, d

def gvalues():
    if os.path.exists(GV) and "--stand-in" not in sys.argv: return json.load(open(GV))
    r, A = lagged("v102kb1", "v102k"); q, B = lagged(KREC, KB); out = {}
    for key, k, base in (("gra", "T_R1_Granada", 1.0342), ("bad", "T_R2_Badajoz4a", 1.0772)):
        s = float(B[k][q > q[-1] - .5].mean() - A[k][r > r[-1] - .5].mean()); out[key] = round(base + s, 5); out[key + "_shift"] = round(s, 5)
    out["gra_max"] = round(float(B["T_R1_Granada"][q > q[0] + 1].max()), 5)
    print("G values:", out, "from", KREC, flush=True)
    if out["gra_max"] >= out["gra"]: sys.exit(f"STOP: Granada is not dormant in {KREC}: lagged maximum {out['gra_max']} >= Vt1 {out['gra']}")
    if "--stand-in" not in sys.argv and not DRY: json.dump(out, open(GV, "w"))
    return out

def g_sets(code, size=""):
    forced = code.endswith("F"); code = code[:-1] if forced else code
    floor = int(size) / 1000 if code == "p5" and size else 1.125; mvar = size if code == "p2r" and size else "150"
    V = gvalues(); gra, bad = V["gra"], V["bad"]
    if code == "p5": gra, bad = max(gra, floor), max(bad, floor)
    line = next(l for f in sorted(os.listdir(HERE)) if re.match(r"queue_jobs_s36v100.*\.txt$", f) for l in open(f"{HERE}/{f}", encoding="utf-8") if l.startswith("G100 "))
    sets = re.findall(r'--set "([^"]*)"', line)
    new = {"394.44": f"Vt1={gra:.5f},Tt1=0.5,Trel=0.15,Tforce=1e9", "646.67": f"Vt1={bad:.5f},Tt1=11.0,Trel=0.15,Tforce=1e9"}
    for sb, v in new.items():
        assert sum(s.startswith(f"RES_Plant|Sbase={sb}|") for s in sets) == 1
        sets = [f"RES_Plant|Sbase={sb}|{v}" if s.startswith(f"RES_Plant|Sbase={sb}|") else s for s in sets]
    assert not any("P0=1045|" in x and "Wuf" in x for x in sets)
    sets.append("SyncUnit|P0=1045|Wuf=299.080")   # as night_ge.py
    if code == "p5": sets = [re.sub(r"(Vt[123])=([\d.]+)", lambda m: f"{m[1]}={max(float(m[2]), floor):.5f}", s) for s in sets]
    if forced:
        for sb, v in FG.items(): sets = [f"RES_Plant|Sbase={sb}|{v}" if s.startswith(f"RES_Plant|Sbase={sb}|") else s for s in sets]
    if code == "p2r": sets.append(f"PATCH|patch_auto_shunt.py|--mvar={mvar} --only=GRA --pre= --v1=0.90 --v2=0.91 --ramp=67.5:68.5")   # as the v68 P2r: from r 55.5
    return sets

def kcheck(code):
    """paper 2026-12-30: end of K against v112kb1, mean r 45-54.5. Stop only for p7 (Carmona 2 kV, exchange 150 MW); the others log."""
    from measure_kcheck import volts, STRICT
    dv, dp = volts(code)
    print(f"K CHECK v112{code}b1 - v112kb1, mean r 45-54.5: Carmona {dv:+.2f} kV, exchange {dp:+.0f} MW" + (" (limits 2 kV, 150 MW)" if code in STRICT else " (logged only)"), flush=True)
    if not (np.isfinite(dv) and np.isfinite(dp)): sys.exit("K CHECK FAIL: Carmona or exchange could not be read, stage G not started")
    if code in STRICT and (abs(dv) > 2 or abs(dp) > 150): sys.exit("K CHECK FAIL: stage G not started")

def run_g(code, cpu):
    code, _, size = code.partition("@")                   # round 3 rung: p2r@100, p5@1115 (= 1.115 pu)
    assert not size or code in ("p2r", "p2rF", "p5"), ("no rungs for", code)
    forced = code.endswith("F") and code[:-1] in FORCED
    stem = code[:-1] if forced else code
    m = "" if stem in ("ref", "ref2", "p2r", "p5") else stem
    if code in ("p4", "p7", "p1", "p3f") and "--stand-in" not in sys.argv: kcheck(code)
    base, name = f"v112{m}k", {"ref": "v112ge", "ref2": "v112ge2"}.get(code, f"v112{code}ge")
    if size: name = f"v112{code}_{size}ge"
    a = [sys.executable, os.path.join(HERE, "stage_variant.py"), "--base", base, "--from", "b2", "--name", name, "--cpu", cpu]
    if code == "ref2": a += ["--case-base", "v112ge", "--case-allow", r"RES_Plant \d+ .*Vt1 1\.07295 -> 1\.07030$"]   # only 4a differs from v112ge
    if stem == "p2r": a += ["--allow-extra", "varrlc0.AR,varrlc0.AV1,varrlc0.AV2,varrlc0.AT0,varrlc0.AT1,varrlc0.CS,varrlc0.CK,varrlc0.CX,varrlc0.CR,varrlc0.CV,varrlc0.CF"]
    if forced: a += ["--case-base", "v112p2rFge", "--case-allow", RUNG_ALLOW.format(size)] if size else ["--case-base", f"v112{stem}ge", "--case-allow", FORCED_ALLOW]
    for s in g_sets(code, size): a += ["--set", s]
    print(name, "from", base, {k: v for k, v in gvalues().items()}, flush=True)
    if DRY: return print("\n".join(x for x in a if "394.44" in x or "646.67" in x or x.startswith("PATCH")))
    os.chdir(W + "/w36"); raise SystemExit(subprocess.run(a).returncode)

def v0_values():
    t, c = load(f"{W}/v2_runs/{GREC}", "v2"); r = np.asarray(t) - 12; out = {}
    dt = float(np.median(np.diff(r))); al = dt / (0.040 + dt); lag = [int(round(k * 0.25 / dt)) for k in range(5)]
    for b in BUS:
        v = np.sqrt(sum(np.asarray(c[f"V_{b}[{k}]"], float)[:len(r)] ** 2 for k in (1, 2, 3))); v = lfilter([al], [1, al - 1], v, zi=[v[lag[0]] * (1 - al)])[0]
        held = np.min([v[lag[-1] - L: len(v) - L] for L in lag], axis=0); rr = r[lag[-1]:]; m = (rr > r[0] + 1.2) & (rr < 76.0)
        out[b] = round(float(held[m].max()) + 0.5, 2)
        assert 390 < out[b] < 470, (b, out[b])
    return out

def band():
    path = os.environ.get("V112_BAND") or os.path.join(HERE, "v112_band.json")
    if not os.path.exists(path): print("waiting for the band values (v112_band.json, from the paper session)", flush=True)
    while not os.path.exists(path): time.sleep(60)
    return json.load(open(path))

def shifted(grec, name):
    """The v112 C settings: levels of v97kgY1 shifted to the G record, timed ramp off, small-PV band set (paper RUNLOG sec 219)."""
    B = band(); W3 = float(B["width"])
    p = subprocess.run([sys.executable, "shift_levels.py", "stagec_w.txt", "v97kgY1", "v97kgb", grec, name, "--zones"], cwd=HERE, capture_output=True, text=True)
    if p.returncode: sys.exit("shift_levels failed:\n" + p.stderr[-1500:])
    print(p.stdout.splitlines()[0], flush=True)
    K = dict(x.split("=", 1) for x in next(l for l in p.stdout.splitlines() if l.startswith(name + " |")).split("|", 1)[1].split())
    K["pat"] = ";".join(re.sub(r"--mw=\d+", "--mw=0", x) for x in K["pat"].split(";") if not x.startswith("patch_alpha76.py")); [K.pop(k, None) for k in ("screen", "casebase", "caseallow")]
    K["const"] = ";".join([f"PV2K:{float(B['mw']) / (200.0 / 0.00939374):.8g}", f"PV2A:{400.0 / W3:.8g}"] + [f"PV2O_{b}:{B['v0'][b] / W3:.8g}" for b in BUS])
    print("small-PV band:", B["mw"], "MW, width", W3, "kV, v0", B["v0"], flush=True)
    return K

def write(out, name, K):
    tmp = f"{out}.{os.getpid()}"                          # whole file at once: CREF and ge2C may start together
    open(tmp, "w", encoding="utf-8", newline="\n").write(name + " | " + " ".join(f"{a}={b}" for a, b in K.items()) + "\n"); os.replace(tmp, out); return out

def cref():
    if os.path.exists(CREF): return CREF
    lock = CREF + ".lock"                                 # several C jobs may come here at once: one writes, the others wait
    for _ in range(120):
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except FileExistsError:
            time.sleep(5)
            if os.path.exists(CREF): return CREF
    else: sys.exit(f"cref: {lock} held for 10 min")
    try: return cref_write()
    finally: os.remove(lock)

def cspec():
    """paper 2026-12-30: no CREF-run gate. Write the v112 C settings once and build (no run) the reference case that the measure
    chains' stage C gate compares with, as its own copy v112p2REFctl (the CREF run rebuilds v112p2REF at the same time)."""
    p = subprocess.run([sys.executable, os.path.abspath(__file__), "c", "REF", "12"], env=dict(os.environ, STAGE_CHECK_ONLY="1"))
    if p.returncode: sys.exit(p.returncode)
    os.makedirs(W + "/v112p2REFctl", exist_ok=True); shutil.copy(W + "/v112p2REF/v2.pscx", W + "/v112p2REFctl/v2.pscx"); print("control case v112p2REFctl written")

def cref_write():
    if os.path.exists(CREF): return CREF
    V = gvalues(); name = "v112ge2C"
    K = shifted(GREC, name); K.pop("rforce", None)
    for key, new in (("tforce", {"394.44": "1e9"}), ("rtt", {"646.67": "11.0", "394.44": "0.5"}), ("rvt", {"646.67": f"{V['bad']:.5f}", "394.44": f"{V['gra']:.5f}"}), ("trel", {"394.44": "0.15", "646.67": "0.15"})):
        d = dict(x.split(":", 1) for x in K.get(key, "").split(",") if x); d.update(new); K[key] = ",".join(f"{a}:{b}" for a, b in d.items())
    return write(CREF if not DRY else CREF.replace(".txt", "_test.txt"), name, K)

def relay_check(code):
    """paper sec 219: a measure G run with 4a at 1.07295 may go on to C with 1.0703 only if 1.0703 would not have picked up in it."""
    p = subprocess.run([sys.executable, "relay_live.py", f"{W}/v2_runs/v112{code}geb", f"v112{code}ge", "v112kgb", "1.0703:11.0"], cwd=HERE, capture_output=True, text=True)
    m = re.search(r"^1\.0703:11\.0 trip r \S+, longest pickup ([\d.]+) s", p.stdout, re.M)
    print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("shift", "1.0703"))), p.stderr[-800:], flush=True)
    if not m: sys.exit("RELAY CHECK FAIL: relay_live.py gave no result, stage C not started")
    if float(m[1]) != 0: sys.exit(f"RELAY CHECK STOP v112{code}: longest pickup {m[1]} s at 1.0703, tell the paper session before its stage C")

def run_c(code, cpu, band0=False):                      # paper 2026-12-31: Part II base = v112 snapshots with the small-PV band at 0 MW
    if band0 and code == "P8": sys.exit("P8 (small PV rides through) is the reference itself when the band is 0 MW: nothing to run")
    if code == "geC": return print("superseded by ge2C (paper sec 219): nothing to run")
    if code in ("kgC", "kgCm9", "kgCm11", "kgCm14", "kgCm75", "kgCm70", "kgCm78", "kgCm62"):               # paper sec 219: early look, Granada and 4a on timers (4a at r 76.44), as night_c.py
        name = "v112" + code
        if code != "kgC":                                # paper 2026-12-30: only the small-PV band total changed; stop 5 s after the collapse
            B = band(); B["mw"] = dict(kgCm9=8900, kgCm11=11100, kgCm14=14000, kgCm75=7500, kgCm70=7000, kgCm78=7800, kgCm62=6200)[code]; path = os.path.join(HERE, f"v112_band_{code}.json")
            json.dump(B, open(path, "w")); os.environ["V112_BAND"] = path; os.environ["PSCAD_COLLAPSE_STOP"] = "1"
        K = shifted("v112kgb", name); K["rvt"] += ",394.44:1.5000"
        assert "646.67:76.443" in K["rforce"]
        return run_spec("v112kg", name, write(os.path.join(HERE, f"stagec_night_{name}.txt"), name, K), 100, cpu)
    if code == "kgCt":                                   # owner via paper 2026-12-31: v112kgC with no small-PV band and v105ge2C's timed loss, to r 88
        os.environ["PSCAD_COLLAPSE_STOP"] = "1"; t = open(os.path.join(HERE, "stagec_night_v112kgC.txt"), encoding="utf-8").read()
        for old, new in (("PV2K:0.20886981", "PV2K:0"), ("--mw=0,", "--mw=3430,")): assert t.count(old) == 1; t = t.replace(old, new)
        spec = os.path.join(HERE, "stagec_night_v112kgCt.txt"); open(spec, "w", encoding="utf-8").write(t.replace("v112kgC", "v112kgCt"))
        return run_spec("v112kg", "v112kgCt", spec, 100, cpu)
    if code in ("kgCv", "kgCv15", "kgCv30", "kgCw", "kgCx"):   # paper 2026-12-31 "v112 voltage loss" (Part I screening): v112kgCt without the ramp,
        os.environ["PSCAD_COLLAPSE_STOP"] = "1"          # a 12 kV wide small-PV band and stage 1 of seven area plants on
        s1 = json.load(open(os.path.join(HERE, "v112_voltloss_w.json" if code in ("kgCw", "kgCx") else "v112_voltloss.json")))
        if code == "kgCx": s1["mw"] = 1900          # paper: six groups + about 300 MW of small PV
        t = open(os.path.join(HERE, "stagec_night_v112kgC.txt"), encoding="utf-8").read()
        K = dict(x.split("=", 1) for x in t.split("|", 1)[1].split())
        K["const"] = ";".join([f"PV2K:{s1['mw'] / (200.0 / 0.00939374):.8g}", f"PV2A:{400.0 / s1['width']:.8g}"] + [f"PV2O_{b}:{s1['v0'][b] / s1['width']:.8g}" for b in BUS])
        later = dict(kgCv15=(.25, .45, .65, .75, .85, 1.20, 1.45), kgCv30=(.40, .60, .80, .90, 1.00, 1.20, 1.60))   # paper: Tt1 only, later trips
        if code in later:
            for sb, tt_ in zip(("3988.89", "2015.56", "1902.22", "1541.67", "1536.67", "1497.78", "1421.11"), later[code]): s1["stage1"][sb][1] = tt_
        for sb, (vt, tt) in s1["stage1"].items():
            assert sb + ":" not in K["rvt"] + K["rtt"]; K["rvt"] += f",{sb}:{vt:.4f}"; K["rtt"] += f",{sb}:{tt:g}"
            if s1["trel"]: K["trel"] += f",{sb}:{s1['trel']:g}"
        return run_spec("v112kg", "v112" + code, write(os.path.join(HERE, f"stagec_night_v112{code}.txt"), "v112" + code, K), 100, cpu)
    if code in ("ge2Cw", "ge2Cx", "ge2Cy", "ge2Cz"):                       # paper 2026-12-31 runs E / F: v112kgCw / Cx from v112ge2b, every trip on its own relay (sec 446)
        os.environ["PSCAD_COLLAPSE_STOP"] = "1"
        K = dict(x.split("=", 1) for x in open(cref(), encoding="utf-8").read().split("|", 1)[1].split())
        W_ = dict(x.split("=", 1) for x in open(os.path.join(HERE, f"stagec_night_v112kgC{'x' if code[-1] == 'x' else 'w'}.txt"), encoding="utf-8").read().split("|", 1)[1].split())
        K["const"] = W_["const"]                          # the voltage-loss band of v112kgCw / Cx
        for key in ("rvt", "rtt"):                        # stage 1 of the six groups, as v112kgCw
            d = dict(x.split(":", 1) for x in W_[key].split(",")); add = [f"{b}:{d[b]}" for b in ("1902.22", "1541.67", "3988.89", "1536.67", "1421.11", "1497.78")]
            assert not any(a.split(":")[0] + ":" in K[key] for a in add); K[key] += "," + ",".join(add)
        if code == "ge2Cy":                               # paper 2027-01-02 C1: shorter stage-1 delays of the six groups (WAN CAC SCE BAD GRA SE)
            d = dict(x.split(":", 1) for x in K["rtt"].split(",")); new = {"1902.22": "0.05", "1541.67": "0.05", "3988.89": "0.3", "1536.67": "0.6", "1421.11": "0.85", "1497.78": "1.05"}
            assert all(k in d for k in new); d.update(new); K["rtt"] = ",".join(f"{a}:{b}" for a, b in d.items())
        if code == "ge2Cz":                               # paper 2027-01-02 C2: small-PV band 950 MW nominal
            assert K["const"].count("PV2K:0;") == 1; K["const"] = K["const"].replace("PV2K:0;", f"PV2K:{950 / (200.0 / 0.00939374):.8g};")
        return run_spec(GBASE, "v112" + code, write(os.path.join(HERE, f"stagec_night_v112{code}.txt"), "v112" + code, K), 100, cpu)
    if code in OLD_G: relay_check(code)
    code, _, size = code.partition("@")                   # round 3 rung of a short case: P2s1@1250, P6a@900, P5c@8
    assert not size or code in ("P2s1", "P6a", "P5c", "p2r", "p2rF", "p5"), ("no rungs for", code)
    forced = code.endswith("F") and code[:-1] in FORCED
    tag = ("_0" if code.split("@")[0][-1].isdigit() else "0") if band0 else ""
    src = cref(); K = dict(x.split("=", 1) for x in open(src, encoding="utf-8").read().split("|", 1)[1].split())
    if code == "ge2C":                                   # paper 2026-12-30: Part I candidate, listed losses as in v102ge2C, to t 100
        return run_spec(GBASE, "v112ge2C", write(os.path.join(HERE, "mitigation", "part2v2", "stagec_v112ge2C.txt"), "v112ge2C", K), 100, cpu)
    os.environ["PSCAD_COLLAPSE_STOP"] = "1"               # paper overnight rules: Part II stage C only (not kgC, ge2C)
    base, name, extra, dur = GBASE, f"v112p2{code}{tag}", {}, 142
    ramp0 = ";".join(re.sub(r"--mw=\d+", "--mw=0", x) for x in K["pat"].split(";") if not x.startswith("patch_unscale.py"))
    if code == "REF": dur = 112
    elif code == "REF0": dur, extra = 112, dict(const=re.sub(r"PV2K:[\d.]+", "PV2K:0", K["const"]))   # paper: small-PV band 0 MW, v112 snapshot as Part II base
    elif forced:
        base, name = (f"v112{code}_{size}ge", f"v112{code}_{size}_0C") if size else (f"v112{code}ge", f"v112{code}{tag}C")
        kg = dict(x.split("=", 1) for x in open(os.path.join(HERE, "stagec_night_v112kgC.txt"), encoding="utf-8").read().split("|", 1)[1].split())
        for key in ("rvt", "rtt", "tforce", "trel", "rforce"):    # only the two plants' relay keys, as v112kgC
            d = dict(x.split(":", 1) for x in K.get(key, "").split(",") if x); e = dict(x.split(":", 1) for x in kg.get(key, "").split(",") if x)
            for b in FG:
                if b in e: d[b] = e[b]
                else: d.pop(b, None)
            K[key] = ",".join(f"{a}:{v}" for a, v in d.items())
        K["rforce"] = "646.67:76.567"                       # paper 2026-12-31: 4a forced at its v112p2REF0c trip time (Granada stays at r 57.22, stage G)
        src = write(os.path.join(HERE, f"stagec_night_{name}_src.txt"), name, K)
        extra = dict(casebase=f"v112{code[:-1]}{('_0' if code[-2].isdigit() else '0') if band0 else ''}C", caseallow=r"RES_Plant\s[03]\sP0\s+[TV][a-z]")
        if size: extra = dict(casebase="v112p2rF0C", caseallow=RUNG_ALLOW.format(size))   # paper 2026-12-31: P2r sizes forced; only the reactor size differs
        if code == "p5F": extra["vtmin"] = "1.125"           # paper 2026-12-31: the other limits stay at the raised values
    elif code in LONG or code in ("p2r", "p5"):
        rung = "_" + size if size else ""
        base, name = f"v112{code}{rung}ge", f"v112{code}{rung}{'_0' if size and band0 else tag}C"   # sized rungs: _0C, the name of their chain (sec 443)
        if code == "p5": extra = dict(vtmin=f"{int(size or 1125) / 1000:.3f}")
    else:
        pat = {"P6a": f"patch_hvdc_q.py:--mvar=1200,--pre={GREC}", "P6b": "patch_hvdc_p.py:--mw=1000", "C1": "patch_no_shed.py:--on=1", "C2": "patch_perfect_shed.py:--on=1",
               "P2s1": f"patch_delay_apply.py:--mvar=1500,--delay=1,--south,--pre={GREC}", "P2s2": f"patch_delay_apply.py:--mvar=1500,--delay=2,--south,--pre={GREC}", "P2s3": f"patch_delay_apply.py:--mvar=1500,--delay=3,--south,--pre={GREC}"}
        if size: name += "_" + size
        if size and code == "P6a": pat[code] = pat[code].replace("--mvar=1200", "--mvar=" + size)
        if size and code == "P2s1": pat[code] = pat[code].replace("--mvar=1500", "--mvar=" + size)
        if code == "P5c": extra = dict(tmin=size or "5")
        elif code == "P8": extra = dict(const=re.sub(r"PV2K:[\d.]+", "PV2K:0", K["const"]))
        else: extra = dict(pat=ramp0 + ";" + pat[code])
    if re.match(r"(gfm|gfm34|p1)F?$", code):              # paper sec 229: trips also reduce grid-forming / voltage-control plants; before gate-on
        pl = extra.get("pat", ramp0); assert pl.count("patch_gateon.py:") == 1 and "patch_ctltrip" not in pl
        extra["pat"] = pl.replace("patch_gateon.py:", "patch_ctltrip.py:;patch_gateon.py:")
    if band0: extra["const"] = re.sub(r"PV2K:[\d.]+", "PV2K:0", K["const"])
    spec = p2_spec.build(base, src, name, extra)
    run_spec(base, name, spec, dur, cpu)

def run_spec(base, name, spec, dur, cpu):
    a = [sys.executable, os.path.join(HERE, "make_stagec.py"), "--base", base, "--pre-from", "v49", "--cpus", cpu, "--spec", spec, "--only", name, "--dur-c", str(dur)]
    print(name, "from", base, "to t", dur, spec, flush=True)
    if DRY: a.append("--dry")
    os.chdir(W + "/w36"); raise SystemExit(subprocess.run(a).returncode)

def chk():
    t, c = load(f"{W}/v2_runs/v112p2REFc", "v2"); r = np.asarray(t) - 12
    f = np.median([np.asarray(c[k], float)[:len(r)] for k in c if k.endswith(":Wspd")], axis=0) / (2 * np.pi)   # rad/s
    low = np.flatnonzero((f < 47.5) & (r > 77))
    print(f"v112p2REF: record to r {r[-1]:.1f}, lowest median machine frequency {f[r > 77].min():.2f} Hz" + (f", below 47.5 Hz from r {r[low[0]]:.2f}" if len(low) else ""))
    sys.exit(0 if len(low) else 1)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "g": run_g(sys.argv[2], sys.argv[3])
    elif cmd == "c": run_c(sys.argv[2], sys.argv[3])
    elif cmd == "c0": run_c(sys.argv[2], sys.argv[3], band0=True)
    elif cmd == "cspec": cspec()
    else: chk()
