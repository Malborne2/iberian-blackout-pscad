r"""Stage variant of a staged real-time replay (S31 sec 80): copy a built base case, change parameter values, restart from
the base's snapshot before the stage, run that stage (and optionally the later ones). Variants run in parallel, one CPU each.

usage: python iberia_eq\pscad\stage_variant.py --base v14 --from c --name v14c_x --cpu 16 \
           --set "RES_Plant|Sbase=1902.22|Vt2=1.0800" --set "SyncUnit|P0=320.0|Kdrp=2" [--through]
  --from b1 : restart at r 0  (base <base>a.snp,  t 12) -> stage B1 to 67.05 s (snapshot 67.0)   [r 0-55: Q-hold, drivers]
  --from b2 : restart at r 55 (base <base>b1.snp, t 67) -> stage B2 to 88.05 s (snapshot 88.0)   [r 55-76: Granada, rise to 4a]
  --from c  : restart at r 76 (base <base>b.snp,  t 88) -> stage C  to 96.5 s                    [r 76-84.5: cascade, collapse]
  --from cr : restart at r 100 (<snapbase>c.snp, t 112) -> to --dur-c                              [S36 sec 62: continue a run to r 130]
  --from q  : restart at r 0  (base <base>a.snp,  t 12) -> to 18.05 s, no snapshot                 [S36 sec 47: quiet lever check]
  --from c1 : restart at r 76 (base <base>b.snp,  t 88) -> to 92.05 s (snapshot 92.0 = r 80)      [S31 sec 112: short tests]
  --from c2 : restart at r 80 (<snapbase>c1.snp,  t 92) -> to 94.5 s (r 82.5)                     [slip / separation window]
              --snapbase = the variant whose c1 snapshot is used (default --base); its values must be repeated in --set
  --live "cmp:OLD=NEW" / "gain:OLD=NEW": live compare X / gain G values (set_live.py; e.g. out-of-step angle cmp:120=150)
  --through : continue through the later stages (a b1 variant then also runs B2 and C, each from its own new snapshot)
Only value changes are allowed (the snapshot holds the network state; a structural change needs a new build_rt.py base).
A change acts only after the restart time: tune stages in time order (B1, then B2 from the new r 55 snapshot, then C).
Tags: <name>b1, <name>b, <name>c (as build_rt.py), so cascade_events.py / report_overlay.py take
  --prefix <name>b,<name>b1,<base>a   (or the base's earlier stages for a C-only variant).
Log: iberia_eq\pscad\build_<name>.log.
"""
import argparse, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--from", dest="frm", choices=("b1", "b2", "c", "c1", "c2", "q", "cr"), required=True)
ap.add_argument("--name", required=True); ap.add_argument("--cpu", required=True); ap.add_argument("--set", action="append", default=[])
ap.add_argument("--snp", help="paper 2026-12-28: a patched start snapshot (needs --patched-report)"); ap.add_argument("--patched-report"); ap.add_argument("--screening")
ap.add_argument("--case-base", help="claude-main, paper 2026-12-29: diff the built case against this case; refuse other differences"); ap.add_argument("--case-allow", action="append", default=[])
ap.add_argument("--through", action="store_true"); ap.add_argument("--snapbase", help="sec 112: variant whose c1 snapshot --from c2 uses")
ap.add_argument("--allow-extra", default="", help="sec 142: extra verify_case --allow entries (components a PATCH set changes)")
ap.add_argument("--dur-c", default="96.5", help="end time t [s] of a stage-C run (default 96.5 = r 84.5; Part II campaign: 112 = r 100)")
ap.add_argument("--live", action="append", default=[], help="sec 84: live compare/gain values via set_live.py, e.g. 'cmp:120=150' or 'gain:-0.03=-0.05'"); A = ap.parse_args()
for _e in ("PSCAD_RUNROOT", "PSCAD_RUNS", "PSCAD_WORK"):            # sec 142 (owner, strict): no defaults -> no stray folders
    if not os.environ.get(_e): sys.exit(f"stage_variant: environment {_e} not set: stopped")
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"); WORK = os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), A.name); PX = os.path.join(WORK, "v2.pscx"); LOG = os.path.join(HERE, f"build_{A.name}.log")
import refused
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
def step(args, what):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True); log(f"{what}:\n" + r.stdout + r.stderr)
    chk = os.path.basename(args[0]) in ("case_diff.py", "verify_case.py", "ref_check.py")
    if r.returncode:
        log(f"{what} failed: {A.name} stopped")
        if chk and not CHECK: refused.stop(A.name, what)          # paper 2026-12-30: a refused case is not retried
        sys.exit(1)
def run(tag, args):
    refused.clear(A.name)
    shutil.copy(os.path.join(HERE, "build_v6j.out"), os.path.join(HERE, f"build_{tag}.out")); out = os.path.join(HERE, f"run_v2_{tag}.out")
    for attempt in (1, 2):
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), tag, "--work", WORK, *args, "--no-health", "--affinity", A.cpu,
                              "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=open(out, "w"), stderr=subprocess.STDOUT)
        log(f"launched {tag} (attempt {attempt}): {' '.join(args)}"); p.wait(); txt = open(out, errors="replace").read()
        if "outputs copied" in txt and "RUN FAILED" not in txt: log(f"{tag} done"); return
        if "stage 'launch'" not in txt: break
    log(f"{tag} failed (see {out}): {A.name} stopped"); sys.exit(1)
SNAP = {"b1": (f"{A.base}a", "67.05", "67.0", f"{A.name}b1"), "b2": (f"{A.base}b1", "88.05", "88.0", f"{A.name}b"), "c": (f"{A.base}b", (f"{float(A.dur_c) + 0.05:g}" if abs(float(A.dur_c) - 112) < 1e-6 else A.dur_c), ("112.0" if float(A.dur_c) >= 112 - 1e-6 else None), f"{A.name}c"),   # S36 sec 62: r 100 snapshot
        "q": (f"{A.base}a", "18.05", None, f"{A.name}q"),
        "cr": (f"{A.snapbase or A.base}c", A.dur_c, None, f"{A.name}cr"),     # S36 sec 62: continue at r 100 from the stage-C snapshot (t 112)                    # S36 sec 47: quiet 6 s from r 0 (lever check of a measure build)
        "c1": (f"{A.base}b", "92.05", "92.0", f"{A.name}c1"), "c2": (f"{A.snapbase or A.base}c1", "94.5", None, f"{A.name}c2")}
src = os.path.join(RUNS, SNAP[A.frm][0], f"{SNAP[A.frm][0]}.snp")
if bool(A.snp) != bool(A.patched_report): sys.exit("--snp and --patched-report go together")
if A.snp: src = A.snp
CHECK = bool(os.environ.get("STAGE_CHECK_ONLY"))   # paper 2026-12-30: build and check the case, no run (dry run of a later stage)
if not os.path.exists(src) and not CHECK: sys.exit(f"no snapshot {src}")
_BPX = os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), A.base, "v2.pscx")   # S34 sec 170: a work folder copied before its base was
if os.path.exists(PX) and os.path.exists(_BPX) and os.path.getmtime(_BPX) > os.path.getmtime(PX):   # rebuilt is stale (v45k kept stage A's Kiq)
    log(f"{A.name}: work folder older than its base {A.base} (base rebuilt): re-copied"); shutil.rmtree(WORK)
if os.path.exists(WORK) and not os.path.exists(os.path.join(WORK, ".variant_done")):   # S36 sec 53: a failed attempt left its patches applied
    log(f"{A.name}: work folder from an unfinished attempt: re-copied"); shutil.rmtree(WORK)            # (patch_pvfig480 then found nothing to patch)
if not os.path.exists(WORK): shutil.copytree(os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), A.base), WORK, ignore=shutil.ignore_patterns("*.out", "*.psout", "run_v2.lock", ".variant_done"))
log(f"variant {A.name} of {A.base} from {A.frm} ({src}); sets: {A.set}")
for s in A.set:
    d, m, kv = s.split("|")
    if d == "PATCH":                                            # S34b sec 42: value patch script on the variant's pscx (PATCH|script.py|args)
        step([os.path.join(HERE, m), "--pscx", PX, *kv.split()], f"patch {s}"); continue
    step([os.path.join(HERE, "set_unit_params.py"), "--pscx", PX, "--defn", d, "--match", m, "--set", *kv.split(",")], f"set {s}")
# sec 142 (owner, strict): every --set must be in the written case, and nothing else may differ from the base case
_sets = [x for x in A.set if not x.startswith("PATCH|")]
_last = {}                                                       # sec 148: a later set of the same Defn|match|key wins (make_stagec rforce after rvt)
for x in _sets:
    d_, m_, kv_ = x.split("|")
    for kv in kv_.split(","): k_, v_ = kv.split("=", 1); _last[(d_, m_, k_)] = v_
_sets = [f"{d_}|{m_}|{k_}={v_}" for (d_, m_, k_), v_ in _last.items()]
_allow = []
for x in _sets:
    d_, m_, kv_ = x.split("|"); _allow += [f"{d_}[{m_}].{kv.split('=')[0]}" for kv in kv_.split(",")]
_vc = [os.path.join(HERE, "verify_case.py"), "--pscx", PX, "--root", os.environ["PSCAD_RUNROOT"], "--ref",
       os.path.join(os.environ["PSCAD_RUNROOT"], A.base, "v2.pscx"), "--allow", ",".join(_allow) + ("," + A.allow_extra if A.allow_extra else "")]
for x in _sets: _vc += ["--sets", x]
if not any(x.startswith("PATCH|") for x in A.set) or A.allow_extra: step(_vc, "verify_case (sets present, no other change vs base)")
else: log("verify_case: PATCH sets present and no --allow-extra: full diff skipped, --sets still checked"); step([os.path.join(HERE, "verify_case.py"), "--pscx", PX, "--root", os.environ["PSCAD_RUNROOT"]] + [a for x in _sets for a in ("--sets", x)], "verify_case (sets)")
for s in A.live:
    kind, kv = s.split(":", 1); step([os.path.join(HERE, "set_live.py"), "--pscx", PX, f"--{kind}", f" {kv}"], f"live {s}")   # set_live fails if none matched
def _tforce(px):                                                 # S36 sec 55: Tforce of every RES plant by Sbase
    import re as _re; t_ = open(px, encoding="utf-8", errors="ignore").read(); o_ = {}
    for u_ in _re.findall(r'<User [^>]*defn="v2:RES_Plant".*?</User>', t_, _re.S):
        q_ = dict(_re.findall(r'name="(\w+)" value="([^"]*)"', u_))
        try: o_[f"{float(q_['Sbase'].split()[0]):g}"] = float(q_.get("Tforce", "1e9").split()[0])
        except (KeyError, ValueError): pass
    return o_
_t0 = {"b1": 12.0, "q": 12.0, "b2": 67.0, "c": 88.0, "c1": 88.0, "c2": 92.0, "cr": 112.0}[A.frm]
_tb, _tv = _tforce(_BPX), _tforce(PX)
_lost = [f"{k} (base Tforce {_tb[k]:g} <= t {_t0:g}, variant {_tv.get(k, 1e9):g})" for k in _tb if _tb[k] <= _t0 < _tv.get(k, 1e9)]
if _lost:                                                       # owner via paper session: a plant forced off before the snapshot must stay off after it
    log(f"forced-trip check FAILED: these plants were forced off before the restart and would reconnect: {', '.join(_lost)}"); sys.exit(f"{A.name}: forced trip lost at the restart")
log(f"forced-trip check: {sum(1 for k in _tb if _tb[k] <= _t0)} plant(s) forced off before t {_t0:g} stay off")
step([os.path.join(HERE, "ref_check.py"), "--name", A.name, "--stage", A.frm, "--pscx", PX], "ref_check (best chain, same stage; S34 sec 153)")   # owner, strict
if A.case_base: step([os.path.join(HERE, "case_diff.py"), os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), A.case_base), WORK, "--allow", *(A.case_allow or ["^$"])], f"case_diff against {A.case_base}")
if CHECK: log("STAGE_CHECK_ONLY: checks passed, no run"); print("CHECK PASS", A.name); sys.exit(0)
order = ["b1", "b2", "c"]; stages = order[order.index(A.frm):] if A.through and A.frm in order else [A.frm]
prev = src
for st in stages:
    _, dur, snap, tag = SNAP[st]
    if st == "b2" and os.path.isfile(os.path.join(HERE, f"split_{A.name}")):    # paper 2026-12-28: a snapshot at r 66 too (t 78), same built case;
        run(f"{A.name}m", ["--from", prev, "--dur", "78.05", "--snap", "78.0"])  # run() stops the chain if this part fails
        prev = os.path.join(RUNS, f"{A.name}m", f"{A.name}m.snp")
    run(tag, ["--from", prev, "--dur", dur] + (["--snap", snap] if snap else []) + (["--patched-report", A.patched_report] if A.snp and prev == src else []) + (["--screening", A.screening] if A.screening else []))
    prev = os.path.join(RUNS, tag, f"{tag}.snp")
log(f"{A.name}: {' '.join(stages)} done")
open(os.path.join(WORK, ".variant_done"), "w").write(time.strftime("%Y-%m-%d %H:%M:%S"))   # S36 sec 53
