r"""Real-time replay (tw = 1, PLAN §7 L1) of design v10 in PSCAD, three stages (S31 sec 75; twin: rms/rt2.sh rt2_0.0032).

usage: python iberia_eq\pscad\build_rt.py [--name v11] [--cpu 12] [--g1 0.00178]    (background; log build_<name>.log)
Time map t = 12 + r (report seconds after 12:32:00, 1:1). Values that depend on the map (REPLAY_TIMING_PARAMS.md):
  make_replay --tw 1 (nuclear Ttrip 94.702 / 95.515 / 95.590), patch_drivers --tw 1 (RRAMP 500 MW to 60 s),
  patch_v8 --tw 1 (DGR 525 MW ramp 12 -> 67 s, Table 3-1 steps at 12 + r), Granada Tforce 69.22, HVDC block 95.960.
Q-hold gains for real time (twin fit, RUNLOG S31 sec 75): the 5x values do not scale by 1/5 (the loop reaches its
target in real time); twin real-time fit G1 0.0032, G6 = G7 0.0216, others 0.00216, divided by the twin-PSCAD
calibration factor 1.8 (sec 73) -> PSCAD G1 --g1 (0.00178), G6 = G7 0.012, others 0.0012; after r 76 (t 88) the same
absolute values as v10: G4 / G5 0.4, G6 / G7 4.0.
Structure as v10: patch_split, patch_oos, patch_qhold (QH / VH hold and Q-hold release at 11.5 s), relays MeasSide 0,
Trel 0.15 s, thresholds from the cold stage's bus voltages (PMU mean over --pre; v11 10.5-12 s caught a swing crest, sec 77).
Stage A cold 0 -> 12.05 s (snapshot 12.0) -> thresholds; stage B1 12.0 -> 67.05 s (snapshot 67.0 = r 55, before Granada; sec 79);
stage B2 67.0 -> 88.05 s (snapshot 88.0 = r 76); Kiq of G4-G7 to the post-76 values; stage C 88.0 -> 96.5 s.
Tags <name>a, <name>b1, <name>b, <name>c. Block restarts: --a-from <tag> (r 0), --from55 <tag> (r 55), each changes only values after it.
"""
import argparse, os, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--name", default="v11"); ap.add_argument("--cpu", default="12"); ap.add_argument("--g1", default="0.00178")
ap.add_argument("--pre", default="6,12", help="relay threshold window of the cold stage [s] (sec 77: 6-12 spans the ~5 s swing; v11 used 10.5,12)")
ap.add_argument("--granada-dv", type=float, help="event 3 by Granada's relay at GRA pre-event + dV kV (Tforce off, MeasSide 0, Trel 0.15; sec 78) instead of forced")
ap.add_argument("--b-end", type=float, default=88.05, help="end of stage B [s]; below 88.05 the run stops after stage B (test runs, sec 78)")
ap.add_argument("--from55", help="restart from <tag>b1.snp (r 55, t 67) of an earlier build with the same cold stage (use with --a-from; sec 79)")
ap.add_argument("--no-b1", action="store_true", help="one stage B 12 -> 88.05 s without the r 55 snapshot (v11-v13 form)")
ap.add_argument("--k6", action="store_true", help="twin design k6_g / s2 (S31 sec 80): patch_v14 (UEL, ramped post-76 gain, nuclear UF), no Table 3-1 steps, aggregate OV stages")
ap.add_argument("--krt", type=float, default=800.0, help="--k6: post-76 Q-hold gain multiplier on G4-G7, ramped over --ramp s from t 88")
ap.add_argument("--ramp", type=float, default=2.5); ap.add_argument("--uel", default="-0.45:2", help="--k6: UEL Q floor pu : gain on G* / E* units")
ap.add_argument("--agg2", default="26:0.15:2.0:34:0.15:0.3", help="--k6: aggregate stages dV2:share2:Tt2:dV3:share3:Tt3 (kV over own pre-event V)")
ap.add_argument("--g6-kdrp", default="1.5")
ap.add_argument("--ka-unit", default="", help="S34c sec 109: exciter KA per unit, 'P0,P0:KA' (e.g. 1045,1692:160 = Catalan nuclear x2); KA is frozen in snapshots, so build only")
ap.add_argument("--ce-vscale", type=float, default=1.0, help="S34c sec 86: CE source voltage scale (update_ce_pscad --vscale); 1 = unchanged")
ap.add_argument("--ce-params", help="sec 84: CE equivalent from this twin design file (update_ce_pscad.py, e.g. v6j_x16: X_IW 16 ohm) before stage A")
ap.add_argument("--g1-kdrp", help="sec 84: Kdrp of G1 (P0 660; twin c5 design 0.5)")
ap.add_argument("--agg1", help="--k6, sec 84: activate aggregate sub-block 1 as dV1:Tt1 (share 1 - s2 - s3; twin c5 3-stage form)")
ap.add_argument("--nuc-uf", help="--k6, sec 84: per-unit nuclear UF Hz as 1045=47.9,660=47.15,1692=47.15 (default 47.5 on all)")
ap.add_argument("--drv-shape", action="store_true", help="sec 86: driver shaped like the Fig 3-5 export decline (patch_drvshape.py; twin --drv-shape fig3-5)")
ap.add_argument("--drv-rfull", type=float, default=57.0, help="S32 sec 20: --drv-shape end time r_full (twin --drv-shape fig3-5:r_full)")
ap.add_argument("--drv-ramp", type=float, default=500.0, help="S32 sec 20: --drv-shape RES ramp MW (twin --ramp)")
ap.add_argument("--drs", help="sec 85: two-beat DRS separation (patch_drs.py) d1:d2:tdrs:beats, e.g. 170:90:0.05:2")
ap.add_argument("--kiq-twin", help="sec 85: twin Q-hold gains G1,G6B,KQ2 (lsq_block12); PSCAD Kiq = twin / 1.8 on G1 / G6-G7 / the others")
ap.add_argument("--pv-dv", help="sec 84: rooftop-PV band dv0:dv1 kV over the held reference (patch_pvband.py; v6j12 7:19)")
ap.add_argument("--dg", type=float, default=525.0, help="sec 84: forced events 1 + 2a/2b ramp MW (patch_v8 --dg); 448 = 525 - 77 MW LV PV left to the PV band")
ap.add_argument("--src", default=r"C:\PSCAD_work\v6j12", help="sec 104: base case folder (v6j12cs = Catalonia split, patch_catsplit.py)")
ap.add_argument("--a-from", help="reuse the cold stage <tag>a and work folder of an earlier build (sec 77)")
ap.add_argument("--a-only", action="store_true", help="S32 sec 20: stop after the cold stage (start it while the stage-B values are still being fitted; then --a-from)")
ap.add_argument("--verify-ref", default="", help="sec 142: reference case for the full diff (verify_case --ref); --verify-allow lists the components allowed to differ")
ap.add_argument("--verify-allow", default="")
ap.add_argument("--thr-from", default="", help="paper 2026-12-30: A record the relay thresholds are read from (a measure chain uses v112a: the levels of v112, never refitted per measure)")
ap.add_argument("--machine-check", default="", help="S36 sec 83: CTLREC;CTLBUILD; after the cold stage, machine_check.py (new units |P| < 5 MW, |Q| < 25 Mvar, other units within 0.5 %% of the control, t 6-12 s); a failure stops the chain. Required for chains that add machines")
ap.add_argument("--levels-from", default="", help="S36 sec 78: copy every RES_Plant Vt1-Vt3 (matched by Sbase) from this case before the stage-B check, so a lever that shifts the cold-stage swing (P7 inertia) keeps the control's relay levels")
ap.add_argument("--final-patch", default="", help="paper 2026-12-28: a script run with --pscx as the last change of the case before stage A (v93_final.py); a failure stops the build")
ap.add_argument("--set", action="append", default=[], help="S36 sec 73: Defn|match|K=V,K=V applied to the case before stage A (and again before stage B); e.g. P7 inertia")
ap.add_argument("--verify", default="", help="sec 142: verify_case.py --expect list; checked on the written case before every stage run, mismatch stops the build")
ap.add_argument("--efmx", type=float, help="S34 sec 141: SyncUnit exciter ceiling EFMX_1 (patch_efmx.py, built 6.03)")
ap.add_argument("--frsplit", default="", help="S34c sec 116: French hub split XS:FRL (patch_frsplit.py: each French node XS x X_IW to CE-West, Baixas-Argia FRL ohm; +6 nodes)")
ap.add_argument("--captrip", action="store_true", help="S34 sec 171: capacitor-bank OV trip in the DSO shunts (patch_captrip.py; CT_SH 0 = unchanged; set at stage C)")
ap.add_argument("--gradestage", action="store_true", help="S34 sec 161: graded RES OV stages (patch_gradestage.py: ratelimit on STGU1-3, Dr1-3 default 1e6 = unchanged)")
ap.add_argument("--linex", default="", help="S34c sec 112: scale line pi-sections, e.g. L11=2,L17=1.5,L22=0.5,L_CCS=0.3 (patch_linex.py after make_replay)")
ap.add_argument("--grats", action="store_true", help="S34c sec 87: Granada TS1 node GRA_TS (patch_grats.py after make_replay; R1_Granada and its relay on "
                "GRA_TS, Granada relay pre-event V read from V_GRA_TS). Default off (BASELINE_build.txt: name it in --deviate)")
ap.add_argument("--res-cf-trip", action="store_true", help="S34c sec 101: a tripped RES_Plant takes its filter Cf with it (patch_cftrip.py after make_replay: "
                "filter rtcbranch -> var_impedance, C = Cf x (1 - TRIP)). Default off (BASELINE_build.txt: name it in --deviate)")
ap.add_argument("--emb-of", help="S34c sec 101: HZ[:T] over-frequency turbine trip of the embedded units E1-E3 (patch_embof.py after patch_v14; "
                "[FR] Table 3-4: 50.2 / 50.5 Hz, ~0.15 s). Default not set (BASELINE_build.txt '-': name it in --deviate)")
ap.add_argument("--exc-chan", action="store_true", help="S34c sec 101: record EFD / IFD / VFE / VF of every SyncUnit (patch_excchan.py after make_replay; "
                "recording only). Default off (BASELINE_build.txt: name it in --deviate)")
ap.add_argument("--generate-only", action="store_true", help="S34c sec 87: write the stage-A case (make_replay + patches + values) and stop before any PSCAD run (checks)")
ap.add_argument("--dv0", help="S34 sec 213: change of units' starting voltage, P0:dpu,.. (patch_v0.py); name dv0 in --deviate")
ap.add_argument("--tsoq", help="S34 sec 212: fixed shunt trim per zone [Mvar, + capacitive], e.g. WAN=-65,MAD=45 (patch_tsoq.py after patch_linex); name tsoq in --deviate")
ap.add_argument("--emb-brk", action="store_true", help="S34 sec 197: the Catalan embedded unit's breaker opens on its OF trip (patch_embbrk.py, needs --emb-of); name emb-brk in --deviate")
ap.add_argument("--late-rows", action="store_true", help="S34 sec 197: Table 3-1 PV / wind rows after r 82 as extra RF_S steps, gain at stage C (patch_v8 --late-rows); name late-rows in --deviate")
ap.add_argument("--pss2w", help="S36 sec 29: second PSS washout (PSS2B-style) on one unit, P0:Tw2 (patch_pss2w.py after patch_tsoq); name pss2w in --deviate")
ap.add_argument("--gfm", type=float, help="S36 sec 37: P11, every RES plant grid forming from this time [s] (mitigation/gfm/net_gfm.py --mode gfm; RES_Plant content = RES_GFM); name gfm in --deviate")
ap.add_argument("--gfm-both", action="store_true", help="S36 sec 41: v78, one plant definition with both switches (GFM and P1), both off (net_gfm.py --mode both); name gfm in --deviate")
ap.add_argument("--gfm-set", action="append", default=[], help="S36 sec 40: RES_GFM value for every plant with --gfm, K=V (e.g. TV=0.004); repeatable")
ap.add_argument("--p1", help="S36 sec 37: P1 at the matched gain, KQV:REC[@t] (net_gfm.py --mode p1: Qmode 1, Itot 1.1, Kqv, bumpless Vset from record REC); name p1 in --deviate")
ap.add_argument("--delayshunt", action="store_true", help="S36 sec 33: latched voltage timers per zone for the delayed Part II measures (patch_delay_shunt.py, off until stage C); name delayshunt in --deviate")
ap.add_argument("--deviate", default="", help="S32 sec 26: options allowed to differ from BASELINE_build.txt (a deliberate test), comma list")
A = ap.parse_args(); N = A.name
def _baseline_check():                                             # S32 sec 26 (claude-mac): accepted build state (BASELINE_build.txt)
    col = 2 if A.a_from else 1; dev = set(A.deviate.split(",")) - {""}; bad = []
    def norm(v):
        if v is True: return "on"
        if v is False: return "off"
        if v is None: return "-"
        try: return repr(round(float(v), 9))
        except (TypeError, ValueError): return ",".join(repr(round(float(x), 9)) if x.replace(".", "").replace("-", "").isdigit() else x for x in str(v).split(","))
    for ln in open(os.path.join(HERE, "BASELINE_build.txt"), encoding="utf-8"):
        if not ln.strip() or ln.startswith("#"): continue
        f = [x.strip() for x in ln.split("|")]; opt = f[0]; want = f[col]
        have = getattr(A, opt.replace("-", "_"))
        if norm(have) != norm(True if want == "on" else False if want == "off" else None if want == "-" else want):
            (print if opt in dev else bad.append)(f"--{opt} {have} (baseline {'B' if col == 2 else 'A'}: {want})" + ("  [deviation allowed]" if opt in dev else ""))
    if bad: sys.exit("build_rt.py: options differ from the accepted build state (BASELINE_build.txt, RUNLOG S32 sec 26):\n  " + "\n  ".join(bad)
                     + "\nname them in --deviate if the difference is the test")
_baseline_check()
for _e in ("PSCAD_RUNROOT", "PSCAD_RUNS", "PSCAD_WORK"):            # sec 142 (owner, strict): no defaults -> no stray folders
    if not os.environ.get(_e): sys.exit(f"build_rt: environment {_e} not set (use start_queue_watch.sh / gen_v42fam.sh exports): stopped")
try:                                                                # S36 sec 83: a measure chain that adds machines must run machine_check
    import json as _j; _lev = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "best_chain.json"), encoding="utf-8"))["chains"].get(A.name, {}).get("measure", {}).get("levers", [])
except Exception: _lev = []
if any(l.startswith("new:SyncUnit") or l.startswith("new:PumpUnit") for l in _lev) and not A.machine_check and not A.generate_only:
    sys.exit(f"build_rt: chain {A.name} adds machines: --machine-check CTLREC;CTLBUILD is required (S36 sec 83)")
if not A.verify: sys.exit("build_rt: --verify is required (sec 142 owner rule: every built case is checked before any run): stopped")
LOG = os.path.join(HERE, f"build_{N}.log"); WORK = os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), N); PX = os.path.join(WORK, "v2.pscx"); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
AT = f"{A.a_from}a" if A.a_from else f"{N}a"; W0, W1 = map(float, A.pre.split(","))
if A.a_from and not os.path.exists(WORK): shutil.copytree(os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), A.a_from), WORK, ignore=shutil.ignore_patterns("*.out", "*.psout"))
import refused
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
def step(args, what):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True); log(f"{what}:\n" + r.stdout + r.stderr)
    if r.returncode:
        log(f"{what} failed: {N} stopped")
        if os.path.basename(args[0]) in ("verify_case.py", "ref_check.py"): refused.stop(N, what)   # paper 2026-12-30: not retried
        sys.exit(1)
    return r.stdout
def set_done(defn, match, kv):                                     # S36 sec 78: a --set that changes its own match key (P7: H=5.25 -> H=6.30) finds no
    import xml.etree.ElementTree as ET_                            # instance at stage B, because stage A already wrote it; done if none carries the old
    mk, mv = match.split("="); new = dict(x.split("=") for x in kv.split(","))   # value and some carry the new one
    if mk not in new: return False
    pv_ = [{q.get("name"): q.get("value") for q in u.iter("param")} for u in ET_.parse(PX).getroot().iter("User") if u.get("defn", "").split(":")[-1] == defn]
    eq = lambda a, b: a is not None and abs(float(a) - float(b)) < 1e-9
    return not any(eq(p.get(mk), mv) for p in pv_) and any(eq(p.get(mk), new[mk]) for p in pv_)
def sup(defn, match, sets, what): return step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", defn, "--match", match, "--set", *sets], what)
def run(tag, args):
    refused.clear(N)
    shutil.copy(os.path.join(HERE, "build_v6j.out"), os.path.join(HERE, f"build_{tag}.out"))
    out = os.path.join(HERE, f"run_v2_{tag}.out")
    for attempt in (1, 2):                                       # one retry on a hung launch (sec 72)
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), tag, "--work", WORK, *args, "--no-health", "--affinity", A.cpu, "--priority", "High",
                              "--gui-affinity", "8-23"], cwd=HERE, stdout=open(out, "w"), stderr=subprocess.STDOUT)
        log(f"launched {tag} (attempt {attempt}): {' '.join(args)}"); p.wait(); txt = open(out, errors="replace").read()
        if "outputs copied" in txt and "RUN FAILED" not in txt: log(f"{tag} done"); return
        if "stage 'launch'" not in txt: break
        shutil.copy(out, out.replace(".out", f"_try{attempt}.out"))
    log(f"{tag} failed (see {out}): {N} stopped"); sys.exit(1)
def verify(stage):                                                 # sec 142 (owner): no run before the built case is checked
    if not A.verify: log(f"verify: no --verify list given ({stage})"); return
    o = step([os.path.join(HERE, "verify_case.py"), "--pscx", PX, "--expect", A.verify, "--root", os.environ["PSCAD_RUNROOT"]]
             + (["--ref", A.verify_ref, "--allow", A.verify_allow] if A.verify_ref else []), f"verify_case before {stage}")
    if "PASS" not in (o or ""): log(f"verify_case FAILED before {stage}: stopped"); sys.exit(1)
    if stage == "stage B":                                         # S34 sec 154: reference-chain diff (ref_check.py, best_chain.json)
        o2 = step([os.path.join(HERE, "ref_check.py"), "--name", N, "--stage", "b_rt", "--pscx", PX], "ref_check before stage B")
        if "ref_check: PASS" not in (o2 or ""): log("ref_check FAILED before stage B: stopped"); sys.exit(1)
UNITS = {"660": A.g1, "1045": "0.0012", "1692": "0.0012", "570": "0.0012", "290": "0.0012", "320": "0.012", "330": "0.012"}
if A.kiq_twin:                                                      # sec 85: twin fit -> PSCAD (calibration 1.8, sec 73)
    g1_, g6_, kq_ = (float(x) / 1.8 for x in A.kiq_twin.split(","))
    UNITS = {"660": f"{g1_:.6f}", "1045": f"{kq_:.6f}", "1692": f"{kq_:.6f}", "570": f"{kq_:.6f}", "290": f"{kq_:.6f}", "320": f"{g6_:.6f}", "330": f"{g6_:.6f}"}
NAMED = {"646.67": ("BAD_TS", 435.0 - 412.5), "161.11": ("BAD_TS", 438.7 - 412.5), "131.11": ("BAD_TS", 443.0 - 412.5), "120.00": ("BAD_TS", 447.7 - 412.5),
         "611.11": ("WAN_TS", 437.7 - 413.5), "170.00": ("WAN_TS", 26.6), "87.22": ("CAC", 444.3 - 406.0), "130.00": ("CYL", 17.4),
         "171.11": ("GRA", 448.6 - 415.0), "588.89": ("VAL", 28.4)}
if A.generate_only or not os.path.exists(os.path.join(RUNS, AT, f"{AT}.snp")):   # S36 sec 88: --generate-only always writes the case (v76p4t ran an old case because the A snapshot existed)
    step([os.path.join(HERE, "make_replay.py"), N, "--settle", "v6i_b20s", "--src", A.src, "--t0", "12", "--tw", "1", "--pre", "10,11.4",
          "--relays", "--nuclear"], f"make_replay {N}")
    if A.ce_params: step([os.path.join(HERE, "update_ce_pscad.py"), "--pscx", PX, "--params", A.ce_params] + (["--vscale", f"{A.ce_vscale:g}"] if A.ce_vscale != 1.0 else []), f"CE equivalent from {A.ce_params} (V0 x {A.ce_vscale:g})")   # sec 142: CE first (it rewrites L_CEW / L_CEE), then the line patches
    if A.grats: step([os.path.join(HERE, "patch_grats.py"), "--pscx", PX], "patch_grats (GRA_TS node, S34c sec 87)")
    if A.efmx: step([os.path.join(HERE, "patch_efmx.py"), "--pscx", PX, "--efmx", f"{A.efmx:g}"], f"patch_efmx {A.efmx:g} (S34 sec 141)")
    if A.frsplit:
        xs_, frl_ = A.frsplit.split(":"); step([os.path.join(HERE, "patch_frsplit.py"), "--pscx", PX, "--xs", xs_, "--frl", frl_], f"patch_frsplit {A.frsplit} (S34c sec 116)")
    if A.linex: step([os.path.join(HERE, "patch_linex.py"), "--pscx", PX, "--scale", A.linex], f"patch_linex {A.linex} (S34c sec 112)")
    if A.dv0: step([os.path.join(HERE, "patch_v0.py"), "--pscx", PX, "--dv", A.dv0], f"patch_v0 {A.dv0} (S34 sec 213)")
    if A.tsoq: step([os.path.join(HERE, "patch_tsoq.py"), "--pscx", PX, "--dq", A.tsoq], f"patch_tsoq {A.tsoq} (S34 sec 212)")
    if A.delayshunt: step([os.path.join(HERE, "patch_delay_shunt.py"), "--pscx", PX], "patch_delay_shunt (S36 sec 33)")
    if A.gfm_both: step([os.path.join(HERE, "mitigation", "gfm", "net_gfm.py"), "--pscx", PX, "--mode", "both"], "net_gfm both switches, off (S36 sec 41)")
    if A.gfm is not None: step([os.path.join(HERE, "mitigation", "gfm", "net_gfm.py"), "--pscx", PX, "--mode", "gfm", "--tgfm", f"{A.gfm:g}"] + [x for kv in A.gfm_set for x in ("--set", kv)], f"net_gfm gfm from t {A.gfm:g} s (S36 sec 37)")
    if A.p1:
        kq_, rec_ = A.p1.split(":", 1); step([os.path.join(HERE, "mitigation", "gfm", "net_gfm.py"), "--pscx", PX, "--mode", "p1", "--kqv", kq_, "--rec", rec_], f"net_gfm p1 Kqv {kq_} (S36 sec 37)")
    if A.pss2w:
        p0_, tw2_ = A.pss2w.split(":"); step([os.path.join(HERE, "patch_pss2w.py"), "--pscx", PX, "--p0", p0_, "--tw2", tw2_], f"patch_pss2w {A.pss2w} (S36 sec 29)")
    if A.gradestage: step([os.path.join(HERE, "patch_gradestage.py"), "--pscx", PX], "patch_gradestage (S34 sec 161)")
    if A.captrip: step([os.path.join(HERE, "patch_captrip.py"), "--pscx", PX], "patch_captrip (S34 sec 171)")
    if A.res_cf_trip: step([os.path.join(HERE, "patch_cftrip.py"), "--pscx", PX], "patch_cftrip (tripped RES plant's filter Cf off, S34c sec 101)")
    if A.exc_chan: step([os.path.join(HERE, "patch_excchan.py"), "--pscx", PX], "patch_excchan (EFD / IFD / VFE / VF channels, S34c sec 101)")
    if A.emb_of and not A.k6: log("--emb-of needs --k6 (patch_v14's trip path): stopped"); sys.exit(1)
    for p0, kiq in UNITS.items(): sup("SyncUnit", f"P0={float(p0)}", [f"Kiq={kiq}", "Kdrp=1"], f"Kiq {kiq} Kdrp 1 on P0 {p0}")
    step([os.path.join(HERE, "patch_drivers.py"), "--pscx", PX, "--t0", "12", "--tw", "1"], "patch_drivers")
    step([os.path.join(HERE, "patch_v8.py"), "--pscx", PX, "--t0", "12", "--tw", "1", "--dg", f"{A.dg:g}"] + (["--uscale", "0"] if A.k6 else []) + (["--late-rows"] if A.late_rows else []), "patch_v8")
    if A.drv_shape: step([os.path.join(HERE, "patch_drvshape.py"), "--pscx", PX, "--dg", f"{A.dg:g}", "--r-full", f"{A.drv_rfull:g}", "--ramp", f"{A.drv_ramp:g}"], "patch_drvshape")
    step([os.path.join(HERE, "patch_split.py"), "--pscx", PX], "patch_split")
    step([os.path.join(HERE, "patch_oos.py"), "--pscx", PX], "patch_oos")
    if A.drs:
        d1_, d2_, td_, nb_ = A.drs.split(":"); step([os.path.join(HERE, "patch_drs.py"), "--pscx", PX, "--d1", d1_, "--d2", d2_, "--tdrs", td_, "--beats", nb_], "patch_drs")
    step([os.path.join(HERE, "patch_qhold.py"), "--pscx", PX], "patch_qhold")
    if A.k6:                                                        # sec 80: twin design k6_g in PSCAD form
        step([os.path.join(HERE, "patch_v14.py"), "--pscx", PX, f"--pump-uel={A.uel}"], "patch_v14")
        if A.emb_of:                                                # S34c sec 101: embedded units' OF trip on the patch_v14 Ttrip path
            hz_, dl_ = (A.emb_of.split(":") + ["0.15"])[:2]
            step([os.path.join(HERE, "patch_embof.py"), "--pscx", PX, "--hz", hz_, "--delay", dl_], f"patch_embof ({hz_} Hz, {dl_} s, S34c sec 101)")
            if A.emb_brk: step([os.path.join(HERE, "patch_embbrk.py"), "--pscx", PX], "patch_embbrk (E3-CAT breaker, S34 sec 197)")
        uq, ug = A.uel.split(":")
        for p0 in ("660", "1045", "1692", "570", "290", "320", "330", "600", "1520", "760", "1035", "621", "414", "535"):
            sup("SyncUnit", f"P0={float(p0)}", [f"Uelq={uq}", f"Kuel={ug}"], f"UEL {uq} pu gain {ug} on P0 {p0}")
        if A.ka_unit:                                             # S34c sec 109: exciter gain per unit (fit to [FR] Fig 3-14)
            ps_, ka_ = A.ka_unit.split(":")
            for p0 in ps_.split(","): sup("SyncUnit", f"P0={float(p0)}", [f"KA={ka_}"], f"exciter KA {ka_} on P0 {p0}")
        for p0 in ("570", "290", "320", "330"):
            sup("SyncUnit", f"P0={float(p0)}", [f"Krt1={A.krt - 1:g}", "Trt=88.0", f"IRmp={1 / A.ramp:.4f}"], f"post-76 gain x {A.krt:g} ramped over {A.ramp:g} s on P0 {p0}")
        NUF = {"1045": 47.5, "660": 47.5, "1692": 47.5}
        if A.nuc_uf: NUF.update({kv.split("=")[0]: float(kv.split("=")[1]) for kv in A.nuc_uf.split(",")})
        for p0, hz in NUF.items(): sup("SyncUnit", f"P0={float(p0)}", ["Ttrip=1e6", f"Wuf={2 * 3.14159265 * hz:.3f}", "Tuf=0.2"], f"nuclear UF {hz:g} Hz 0.2 s on P0 {p0}")
        sup("SyncUnit", "P0=320.0", [f"Kdrp={A.g6_kdrp}"], f"G6 Kdrp {A.g6_kdrp}")
    if A.g1_kdrp: sup("SyncUnit", "P0=660.0", [f"Kdrp={A.g1_kdrp}"], f"G1 Kdrp {A.g1_kdrp}")
    if A.pv_dv: step([os.path.join(HERE, "patch_pvband.py"), "--pscx", PX, "--dv0", A.pv_dv.split(":")[0], "--dv1", A.pv_dv.split(":")[1]], f"rooftop-PV band {A.pv_dv}")
    sup("RES_Plant", "Sbase=394.44", ["Tforce=69.22", "Vt1=1.5"], "Granada forced at 12 + 57.22, relay parked")
    for sb in NAMED: sup("RES_Plant", f"Sbase={sb}", ["Trel=0.15", "MeasSide=0"], f"Trel 0.15, MeasSide 0 on Sbase {sb}")
    o = step([os.path.join(HERE, "set_live.py"), "--pscx", PX, "--cmp", "12.0=95.960"], "HVDC block at 12 + 83.96")
    if "on 1" not in o: log("HVDC compare not set: stopped"); sys.exit(1)
    for s_ in A.set: d_, m_, kv_ = s_.split("|"); sup(d_, m_, kv_.split(","), f"--set {s_}")   # sec 73
    if A.final_patch: step([os.path.join(HERE, A.final_patch), "--pscx", PX], f"final patch {A.final_patch}")
    verify("stage A")
    if A.generate_only: log(f"{N}: case written to {PX}, --generate-only: no run"); sys.exit(0)
    run(f"{N}a", ["--dur", "12.05", "--snap", "12.0"])
    if A.machine_check:
        cr_, cb_ = A.machine_check.split(";", 1)                     # CTLREC;CTLBUILD (a Windows path holds ':')
        o_ = step([os.path.join(HERE, "machine_check.py"), "--rec", f"{N}a", "--build", WORK, "--ctl", cr_, "--ctl-build", cb_, "--t", "6.0:12.0"], "machine_check after the cold stage")
        if "MACHINE CHECK PASS" not in (o_ or ""): log("machine_check FAILED after the cold stage: stopped"); sys.exit(1)
if A.a_only: log(f"{N}: cold stage only (--a-only)"); sys.exit(0)
from legacy_out import load
from pmu import pmu
TA = A.thr_from or AT
t, c = load(os.path.join(RUNS, TA), "v2"); w = (t >= W0) & (t < W1); log(f"relay thresholds from {TA}, window {W0:g}-{W1:g} s")
for sb, (bus, dv) in NAMED.items():
    q = pmu(t, c[f"V_{bus}[1]"], c[f"V_{bus}[2]"], c[f"V_{bus}[3]"], cycles=3); pre = float(np.mean(np.interp(t[w], q["t"], q["V"])))
    sup("RES_Plant", f"Sbase={sb}", [f"Vt1={(pre + dv) / 400:.4f}", "MeasSide=0"], f"relay Sbase {sb} at {bus}: pre {pre:.1f} kV + {dv:.1f} = {pre + dv:.1f} kV")
AGG = {"1902.22": "WAN", "1536.67": "BAD", "1541.67": "CAC", "3988.89": "SCE", "1421.11": "GRA", "998.89": "CYL", "2015.56": "VAL",
       "1497.78": "SE", "2978.89": "PT_S", "1784.44": "ARA"}                  # zone aggregates A1-A9, A7b (twin buses)
if A.k6:                                                            # sec 80: 2 active OV stages per aggregate (sub-block 1 parked)
    d2, s2, t2, d3, s3, t3 = (float(x) for x in A.agg2.split(":"))
    for sb, bus in AGG.items():
        q = pmu(t, c[f"V_{bus}[1]"], c[f"V_{bus}[2]"], c[f"V_{bus}[3]"], cycles=3); pre = float(np.mean(np.interp(t[w], q["t"], q["V"])))
        v1 = [f"Vt1={(pre + float(A.agg1.split(':')[0])) / 400:.4f}", f"Tt1={A.agg1.split(':')[1]}"] if A.agg1 else ["Vt1=1.5"]
        sup("RES_Plant", f"Sbase={sb}", ["Nsub=3", *v1, f"Share1={1 - s2 - s3:.4f}", f"Share2={s2:.4f}", f"Vt2={(pre + d2) / 400:.4f}", f"Tt2={t2:g}",
            f"Share3={s3:.4f}", f"Vt3={(pre + d3) / 400:.4f}", f"Tt3={t3:g}", "MeasSide=0", "Trel=0.15"],
            f"aggregate Sbase {sb} at {bus}: pre {pre:.1f}; {s2:.0%} at {pre + d2:.1f} kV / {t2:g} s, {s3:.0%} at {pre + d3:.1f} kV / {t3:g} s")
if A.granada_dv is not None:                                       # sec 78: Granada (event 3) by its relay ([CA] p.90-93: instantaneous OV)
    gb = "GRA_TS" if A.grats else "GRA"                            # S34c sec 87: --grats, R1_Granada sits on GRA_TS
    if f"V_{gb}[1]" not in c: log(f"no V_{gb} channel in {AT}: {N} stopped"); sys.exit(1)
    q = pmu(t, c[f"V_{gb}[1]"], c[f"V_{gb}[2]"], c[f"V_{gb}[3]"], cycles=3); pg = float(np.mean(np.interp(t[w], q["t"], q["V"])))
    sup("RES_Plant", "Sbase=394.44", ["Tforce=1e9", f"Vt1={(pg + A.granada_dv) / 400:.4f}", "MeasSide=0", "Trel=0.15"],
        f"Granada relay at {gb}: pre {pg:.1f} + {A.granada_dv:g} = {pg + A.granada_dv:.1f} kV, Tforce off")
# sec 79: stage B in two blocks with a snapshot at r 55 (t 67, before Granada): B1 12 -> 67.05 (tag <name>b1), B2 67 -> 88.05 (tag <name>b)
B1 = f"{A.from55}b1" if A.from55 else f"{N}b1"
if not os.path.exists(os.path.join(RUNS, f"{N}b", f"{N}b.snp")):
    for p0, kiq in UNITS.items(): sup("SyncUnit", f"P0={float(p0)}", [f"Kiq={kiq}"], f"stage-B Kiq {kiq} on P0 {p0}")
    if A.a_from:                                                    # S32 sec 20: droops are values too (stage-A block skipped with --a-from)
        sup("SyncUnit", "P0=320.0", [f"Kdrp={A.g6_kdrp}"], f"stage-B G6 Kdrp {A.g6_kdrp}")
        if A.g1_kdrp: sup("SyncUnit", "P0=660.0", [f"Kdrp={A.g1_kdrp}"], f"stage-B G1 Kdrp {A.g1_kdrp}")
    for s_ in A.set:                                                # sec 73: the B rebuild keeps them
        d_, m_, kv_ = s_.split("|")
        if set_done(d_, m_, kv_): log(f"--set {s_} (stage B): already in the case (its match key is one of the values set), kept"); continue
        sup(d_, m_, kv_.split(","), f"--set {s_} (stage B)")
    if A.levels_from:
        import xml.etree.ElementTree as ET_
        pv_ = lambda u: {q.get("name"): q for q in u.iter("param")}
        R_ = {pv_(u)["Sbase"].get("value"): pv_(u) for u in ET_.parse(A.levels_from).getroot().iter("User") if u.get("defn", "").endswith(":RES_Plant")}
        tr_ = ET_.parse(PX); n_ = 0
        for u in tr_.getroot().iter("User"):
            if not u.get("defn", "").endswith(":RES_Plant"): continue
            p_ = pv_(u); r_ = R_.get(p_["Sbase"].get("value"))
            if r_ is None: sys.exit(f"build_rt: --levels-from: no RES_Plant Sbase {p_['Sbase'].get('value')} in {A.levels_from}")
            for k_ in ("Vt1", "Vt2", "Vt3"):
                if k_ in p_ and k_ in r_ and p_[k_].get("value") != r_[k_].get("value"): log(f"levels-from: Sbase {p_['Sbase'].get('value')} {k_} {p_[k_].get('value')} -> {r_[k_].get('value')}"); p_[k_].set("value", r_[k_].get("value")); n_ += 1
        tr_.write(PX, encoding="utf-8", xml_declaration=True); log(f"levels-from {A.levels_from}: {n_} relay levels copied")
    verify("stage B")
    if A.no_b1:
        run(f"{N}b", ["--from", os.path.join(RUNS, AT, f"{AT}.snp"), "--dur", f"{A.b_end:g}"] + (["--snap", "88.0"] if A.b_end >= 88.05 else []))
    else:
        if not os.path.exists(os.path.join(RUNS, B1, f"{B1}.snp")):
            run(B1, ["--from", os.path.join(RUNS, AT, f"{AT}.snp"), "--dur", f"{min(A.b_end, 67.05):g}"] + (["--snap", "67.0"] if A.b_end >= 67.05 else []))
        if A.b_end > 67.05:
            run(f"{N}b", ["--from", os.path.join(RUNS, B1, f"{B1}.snp"), "--dur", f"{A.b_end:g}"] + (["--snap", "88.0"] if A.b_end >= 88.05 else []))
if A.b_end < 88.05: log(f"{N}: test run, stage B only"); sys.exit(0)
if not A.k6:                                                        # --k6: the ramped multiplier inside SyncUnit replaces the stage-C step
    for p0, kiq in (("570", "0.4"), ("290", "0.4"), ("320", "4.0"), ("330", "4.0")): sup("SyncUnit", f"P0={float(p0)}", [f"Kiq={kiq}"], f"post-76 Kiq {kiq} on P0 {p0}")
run(f"{N}c", ["--from", os.path.join(RUNS, f"{N}b", f"{N}b.snp"), "--dur", "96.5"])
log(f"{N}: all three stages done")
