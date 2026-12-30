r"""Pre-flight gate for snapshot runs (S31 sec 113): refuse any change that cannot act after a snapshot restore.

usage: python iberia_eq\pscad\snap_gate.py <build folder> "DEFN|match|k=v,k=v" ...     (exit 1 if any change is not LIVE)
       from make_stagec.py: check(build_folder, sets) before anything is launched.
Rule (stage12/snap_live.py, S27 r6, S31 sec 112): a snapshot restores the whole EMTDC storage. A module parameter is LIVE only
if the per-step body of <Def>Dyn uses it in its own code; one used only in <Def>Dyn_Begin is FROZEN. Library components
(master:pi_section, sync_machine, source3, upramp, fixed_load, ...) set up network / machine data at Begin: FROZEN (sec 112:
L11 x 4 gave a run identical to the control). "LIVE?" (only passed to a master routine per step) is refused too until a smoke
run proves it. Live compare thresholds go through set_live.py (--live), which this gate does not see; they are LIVE (S30 sec 27).
"""
import os, re, sys

def classify(fold, d):
    src = re.sub(r"&\s*\n\s*&", "", open(os.path.join(fold, f"{d}.f"), encoding="latin-1").read())
    m = re.search(rf"SUBROUTINE {d}Dyn\((.*?)\)", src, flags=re.S)
    args = [a.strip() for a in re.sub(r"[&\n]", " ", m.group(1)).split(",")]
    body = src[m.end():src.find(f"SUBROUTINE {d}Dyn_Begin")]
    body = body[body.find("! Electrical Node Lookup") if "! Electrical Node Lookup" in body else 0:]
    lines = [l for l in body.split("\n") if not l.lstrip().startswith("!")]
    out = {}
    for a in args:
        use = [l.strip() for l in lines if re.search(rf"(?<![A-Za-z0-9_]){re.escape(a)}(?![A-Za-z0-9_])", l, flags=re.I)
               and not re.match(r"\s*(REAL|INTEGER|LOGICAL|CHARACTER|INCLUDE)", l, flags=re.I)
               and not re.match(r"\s*(STO[FI]\(IST\w+ *\+ *\d+\) *= *\w+|\w+ *= *STO[FI]\(IST\w+ *\+ *\d+\))\s*$", l, flags=re.I)]
        if not use:                                              # S34 sec 168: a parameter used in NO logic of the module (Dyn or Begin; only
            allu = [l for l in src.split("\n") if re.search(rf"(?<![A-Za-z0-9_]){re.escape(a)}(?![A-Za-z0-9_])", l, flags=re.I)   # declared, passed
                    and not l.lstrip().startswith(("!", "&")) and not re.match(r"\s*(REAL|INTEGER|LOGICAL|CHARACTER|INCLUDE|SUBROUTINE)", l, flags=re.I)   # and stored)
                    and not re.match(r"\s*(STO[FI]\(IST\w+ *\+ *\d+\) *= *\w+|\w+ *= *STO[FI]\(IST\w+ *\+ *\d+\))\s*$", l, flags=re.I)]   # has no effect: UNUSED
            if not allu: out[a.upper()] = "UNUSED"; continue
        out[a.upper()] = "FROZEN" if not use else ("LIVE?" if all(re.match(r"\s*(&|CALL\s+(E_|COMPONENT|SMACH|EXCAC|LOAD|.*_EXE))", u, flags=re.I) for u in use) else "LIVE")
    return out

def num(v):
    try: return f"{float(v):.6g}"
    except ValueError: return v

def base_values(pscx, d, match):
    """Values of the instances of d matching 'k=v' (as set_unit_params.py selects them) in the snapshot's own build."""
    t = open(pscx, encoding="utf-8").read(); D = d if ":" in d else f"v2:{d}"; M = dict(x.split("=", 1) for x in match.split(","))
    out = []
    for blk in re.findall(rf'<User [^>]*defn="{re.escape(D)}".*?</User>', t, flags=re.S):
        P = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', blk))
        if all(num(P.get(k, "")) == num(v) for k, v in M.items()): out.append(P)
    return out

# Declared snapshot-tool test (owner 2026-12-28: "Yes add the exception and run the tests"; paper RUNLOG 58): for these two run
# names only, and only the inertia SyncUnit.H / PumpUnit.H (paper 2026-12-28: the owner was asked to allow "the inertia difference"), a FROZEN refusal is passed. snpT1c needs the patched file (byte-identical) and verify() True;
# snpT0c is the unpatched control, wrong on purpose.
W_ = r"C:\PSCAD_work"
TESTS = {"snpT1c": W_ + r"\claude-paper\snap\v76kgb_to_v79h.snp", "snpT0c": W_ + r"\claude-main\v2_runs\v76kgb\v76kgb.snp"}

def declared(bad, run, snapshot):
    """bad without the SyncUnit.H / PumpUnit.H refusals, for the two declared test runs; anything else stops."""
    import hashlib, subprocess
    if run not in TESTS: sys.exit(f"snap_gate: no declared exception for run '{run}' (only {', '.join(TESTS)})")
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    if not snapshot or sha(snapshot) != sha(TESTS[run]): sys.exit(f"snap_gate: {run} needs a byte-identical copy of {TESTS[run]}")
    print(f"snapshot sha256 {sha(snapshot)}")
    if run == "snpT1c":
        R = W_ + r"\claude-main\v2_runs"
        a = [snapshot] + [os.path.join(R, x) for x in (r"v76b1\v76a.snp", r"v79hb1\v79ha.snp", r"v76kb1\v76kb1.snp", r"v79hkb1\v79hkb1.snp")]
        code = "import sys; sys.path.insert(0, sys.argv[1]); import snap_transplant as t; sys.exit(0 if t.verify(*sys.argv[2:]) else 1)"
        if subprocess.run([sys.executable, "-c", code, W_ + r"\claude-paper\repo\iberia_eq\pscad"] + a).returncode: sys.exit("snap_gate: snap_transplant.verify() did not return True")
    ok = [x for x in bad if re.match(r"(Sync|Pump)Unit\|[^|]*\.H=[^,|:]+: FROZEN$", x)]
    print(f"{len(ok)} SyncUnit.H / PumpUnit.H refusals passed for {run}: snapshot tool test, paper RUNLOG 58")
    return [x for x in bad if x not in ok]

def check(fold, sets, pscx=None):
    """List the changes that cannot act after a restore. A FROZEN key passes only if pscx (the build the snapshot came from)
    already holds that value on every matched instance (e.g. Nsub=3 rewritten by the stage keys)."""
    bad, cache = [], {}
    for s in sets:
        d, match, kv = s.split("|")
        if d == "PATCH":                                        # S34b sec 42: value patches. patch_unscale.py sets master:gain G values
        # S36 sec 112: patch_perfect_shed changes gain.G of the shedding stages only; the built case has them as literals run every step (Main.f "M_ESxw0 = -0.04 * SES0"), so a restore cannot bring the old value back (as compare.X)
            # patch_netload.py (paper 2026-12-28, stage C only): 16 UN compares / gains and the BRKMA compare are literals computed every step (v80netchk vs v80kgCp).
            # patch_alpha76.py (paper 2026-12-28, screening runs only): v80a76chk vs v80netchk differs only in 32 lines (VF**y, gain) of Main.f MainOut, run every step.
            # patch_macable_w.py (owner 2026-12-28, relayed by the paper: "Yes let th gate accept this ..."): v80maccbl vs v80kgU3 differs only in divcab W and
            # Main.f line 5857 (MainDyn, every step) BRKMAi -> BRKMA; both signals are 0 at the snapshot.
            if match not in ("patch_unscale.py", "patch_alpha.py", "patch_core.py", "patch_hyst.py", "patch_tsoq.py", "patch_macable.py", "patch_psstw.py", "patch_psslim.py", "patch_pvfig480.py", "patch_auto_shunt.py", "patch_no_shed.py", "patch_trip_gate.py", "patch_hvdc_q.py", "patch_hvdc_p.py", "patch_statcom.py", "patch_delay_apply.py", "patch_holdreset.py", "patch_pvm.py", "patch_perfect_shed.py", "patch_gateon.py", "patch_netload.py", "patch_alpha76.py", "patch_macable_w.py", "patch_ctltrip.py"): bad.append(f"{s}: unknown patch script, not checked")   # (signal blocks act after a restore); patch_tsoq.py (S34 sec 216): CSH_<zone> C is written inline in the per-step E_VARRLC1_EXE call (Main.f); patch_core.py (S34 sec 194): code in varrlc0 Dsdyn, evaluated per step; v2.map and the STOF / STOL / STOI map identical to v38g0300 (tst_core); patch_gateon.py (paper 2026-12-27): v68gw4S1Y6k3e RES_Plant.f computes g1..g6 = h * EN (lines 1126-1141) and ONE (line 393) every step in RES_PlantDyn, not only in Begin; EN stays used by TRIP0 (line 945), so no signal disappears; patch_ctltrip.py (paper 2026-12-31, RUNLOG sec 229): two script lines of the sumgfmd / sumgfmq blocks, evaluated every step; built v2.map / *.dta compared with the unpatched build (claude-main sec 423)
            continue
        KV = dict(x.split("=", 1) for x in kv.split(","))
        base = base_values(pscx, d, match) if pscx else []
        for k, v in KV.items():
            if d == "master:const" and k == "Value": st = "LIVE"       # S34 sec 171: const values are compiled per step in MainDyn (ONE_ = 1.0, CT_V = 1.12)
            elif d == "master:compare" and k == "X": st = "LIVE"     # S35 sec 18: comparator threshold is a literal in Main.f (CALL EMTDC_X2COMP(0,0,X,..)), not in the snapshot
            elif ":" in d: st = "library component, network / machine set-up data, FROZEN"
            else:
                if d not in cache: cache[d] = classify(fold, d)
                st = cache[d].get(k.upper(), "unknown parameter")
            if st in ("LIVE", "UNUSED"): continue                       # UNUSED: no logic reads it, so a restore cannot matter (sec 168)
            if base and all(num(P.get(k, "")) == num(v) for P in base): continue        # unchanged from the snapshot's build
            bad.append(f"{d}|{match}.{k}={v}: {st}")
    return sorted(set(bad))

# Patched snapshots (owner 2026-12-28: "Yes you can add a permanent rule for patched snapshots"). A frozen difference passes only if
# the run declares a report file, the snapshot's sha256 is the one in it, the gate's own repeat of the tool's check is OK and that
# check covers the key. Such a run is "screening only" (marker file + run.log; ref_check never takes it as reference or best).
# Report (JSON; lines: written by check_snapline.py, with "orig" and "orig_sha256"): {"tool": "patch_snapline" | "snap_transplant", "sha256": ..., "old_case": build the snapshot came from,
#   "new_case": build holding the new values; for snap_transplant also "donors": [old, new, old2, new2], "donor_cases": [old, new]}
MARK = "SCREENING_ONLY"
LINE_KEYS = ("Rp1", "Lp1", "Rz1", "Lz1")
SIGNAL_KEYS = {("master:gain", "G"), ("master:x_power_y", "y"), ("master:datalabel", "Name")}
SETPOINT_KEYS = {"SyncUnit.Pmec", "SyncUnit.P0", "SyncUnit.Q0", "SyncUnit.V0", "SyncUnit.Ph0", "PumpUnit.V0", "PumpUnit.Ph0", "upramp.Y2"}
START_KEYS = ("Ph0", "V0", "Pmec", "P0", "Q0")     # start conditions: they set running state, which no check of fixed values covers

def comps(case):
    t = open(os.path.join(case, "v2.pscx"), encoding="utf-8").read()
    return [(m.group(1), dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', m.group(2)))) for m in re.finditer(r'<User [^>]*defn="([^"]+)"[^>]*>(.*?)</User>', t, flags=re.S)]

def diffs(old, new):
    """[(set string, [(defn, match, key, value)])] of every component parameter that differs between two builds."""
    a, b = comps(old), comps(new)
    if [d for d, _ in a] != [d for d, _ in b]: sys.exit("snap_gate: REFUSED: the two builds have different components")
    out = []
    for (d, x), (_, y) in zip(a, b):
        kv = {k: y[k] for k in y if num(x.get(k, "")) != num(y[k])}
        if kv:
            ids = ("Name",) if d == "master:pi_section" else ("P0", "Pmec", "Name", "Sbase")
            out.append((d.removeprefix("v2:"), ",".join(f"{k}={x[k]}" for k in ids if k in x) or "all=all", kv, x, y))
    return out

def same_case(a, b):
    """case_diff finds nothing between the two builds (every parameter of every component)"""
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "case_diff.py"), a, b], capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "differences 0"

LIVE_ONE_SIDED = {("v2:varrlc0", k) for k in ("CS", "CK", "CX", "CR", "CV", "CF")}   # core saturation parameters, read every step

def one_sided(old, others, no):
    """paper 2026-12-29: parameters that only one of the two cases has (diffs() sees only those of the second). Listed; refused unless known live.
    Cases with another component list are left to diffs() and held()."""
    A = comps(old)
    for other in others:
        B = comps(other)
        if [d for d, _ in A] != [d for d, _ in B]: continue
        S = sorted({(d, k) for (d, x), (_, y) in zip(A, B) for k in set(x) ^ set(y)})
        if S: print(f"snap_gate: parameters in only one of {os.path.basename(old)} / {os.path.basename(other)}: " + ", ".join(f"{d}.{k}" for d, k in S))
        bad = [f"{d}.{k}" for d, k in S if (d, k) not in LIVE_ONE_SIDED]
        if bad: no(f"parameters in only one case and not known to be live ({os.path.basename(other)}): " + ", ".join(bad[:20]))

def setpoint_changes(O, T, so):
    """(reason to refuse or "", set-points moved, STORF copies moved) between an original snapshot O and a patched one T.
    A set-point is the STOF slot of slots() AND the hold block's own copy in STOR (snap_setpoint.stor): both must change, to the same value
    (paper RUNLOG sec 166). A STORF place may change only as an exact copy of a set-point (same value before and after). Nothing else."""
    import snap_setpoint as sp
    F, G = sp.sec(O, "STOF"), sp.sec(O, "STORF"); H, hs = sp.stor(O, so)
    changed = lambda p: O[p[0]].split()[p[1]] != T[p[0]].split()[p[1]]
    ok, pairs, moved = set(), set(), 0
    for (lab, i, v), q in zip(so, hs):
        a, b = F[i - 1], H[q]
        if not changed(a) and not changed(b): continue
        if not (changed(a) and changed(b)): return f"{lab} {v}: only {'STOF' if changed(a) else 'STOR'} changed, both must", 0, 0
        if sp.val(T, a) != sp.val(T, b): return f"{lab} {v}: new STOR value {sp.val(T, b)} is not the new STOF value {sp.val(T, a)}", 0, 0
        ok |= {a, b}; pairs.add((sp.val(O, a), sp.val(T, a))); moved += 1
    copies = {p for p in G if changed(p) and (sp.val(O, p), sp.val(T, p)) in pairs}; ok |= copies
    if len(O) != len(T): return "other number of lines", 0, 0
    for i, (a, b) in enumerate(zip(O, T)):
        if a == b: continue
        x, y = a.split(), b.split()
        if len(x) != len(y): return f"line {i + 1} has another number of values", 0, 0
        for m in range(len(x)):
            if x[m] != y[m] and (i, m) not in ok: return f"changed value outside the set-point places: line {i + 1} value {m + 1} {x[m]} -> {y[m]}", 0, 0
    if not moved: return "no set-point changed", 0, 0
    return "", moved, len(copies)

def setpoints_only(R, snapshot, work, sha, no):
    """"Set-points only" (claude-main 2026-12-29, paper session, under the owner's screening exemption of 2026-12-28): the started case IS
    the snapshot's case and the snapshot differs from its original only in stored set-points that snap_setpoint.py took from another build.
    All must hold: started case = report old_case (case_diff: nothing); repeating snap_setpoint.py gives the same file with problems 0 and
    no stored ramp value moved; every changed value is a set-point slot of slots() or the STORF copy of one (same value before and after);
    sha256 values match; the started case folder carries the SCREENING_ONLY mark."""
    import hashlib, subprocess, tempfile
    here = os.path.dirname(os.path.abspath(__file__)); import snap_setpoint as sp
    I, S_ = R.get("inputs", {}), R.get("inputs_sha256", {})
    for k in ("snp", "donor_old", "donor_new"):
        if not I.get(k) or not os.path.exists(I[k]) or hashlib.sha256(open(I[k], "rb").read()).hexdigest() != S_.get(k): no(f"set-points only: input {k} is missing or not the file the report names")
    for k, c in (("case_old", R["old_case"]), ("case_new", R["new_case"])):
        if os.path.normcase(os.path.dirname(os.path.abspath(I.get(k, "")))) != os.path.normcase(os.path.abspath(c)): no(f"set-points only: input {k} is not the report's case {c}")
    if not screening(work): no("set-points only: the started case is not marked SCREENING_ONLY (run with --screening)")
    with tempfile.TemporaryDirectory() as tmp:
        again = os.path.join(tmp, "again.snp")
        c = subprocess.run([sys.executable, os.path.join(here, "snap_setpoint.py"), "--snp", I["snp"], "--donor-old", I["donor_old"], "--donor-new", I["donor_new"],
                            "--case-old", I["case_old"], "--case-new", I["case_new"], "--out", again], capture_output=True, text=True)
        if c.returncode or not os.path.exists(again) or not re.search(r"stored ramp values moved 0; setpoints moved \d+; problems 0", c.stdout): no(f"set-points only: snap_setpoint repeat: {((c.stdout + c.stderr).strip().splitlines() or ['no output'])[-1][:200]}")
        if hashlib.sha256(open(again, "rb").read()).hexdigest() != sha: no("set-points only: snap_setpoint repeat gives another file than the one to run")
    O, T = sp.R(I["snp"]), sp.R(snapshot)
    if len(O) != len(T): no("set-points only: other number of lines")
    why, moved, n = setpoint_changes(O, T, sp.slots(I["case_old"])[0])
    if why: no("set-points only: " + why)
    print(f"snap_gate: patched snapshot OK (snap_setpoint, set-points only, sha256 {sha[:16]}, {moved} set-points (STOF and STOR) and {n} STORF copies changed, nothing else): SCREENING ONLY")
    return sha

def patched(report, snapshot, work):
    """gate a restart of case `work` from a patched snapshot; returns the report's sha256, stops otherwise."""
    import hashlib, json, subprocess, tempfile
    here = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(report, encoding="utf-8"))
    def no(why): sys.exit(f"snap_gate: REFUSED (patched snapshot): {why}")
    sha = hashlib.sha256(open(snapshot, "rb").read()).hexdigest()
    if sha != R.get("sha256"): no(f"sha256 {sha[:16]} is not the report's {str(R.get('sha256'))[:16]}")
    old, new, tool = R["old_case"], R["new_case"], R.get("tool")
    if tool == "snap_setpoint" and same_case(old, work):
        return setpoints_only(R, snapshot, work, sha, no)
    one_sided(old, (new, work), no)
    D = diffs(old, new)
    bad = check(os.path.join(old, "v2.gf81_x86"), [f"{d}|{m}|" + ",".join(f"{k}={v}" for k, v in kv.items()) for d, m, kv, _, _ in D], os.path.join(old, "v2.pscx"))
    if tool == "patch_snapline":
        r = subprocess.run([sys.executable, os.path.join(here, "patch_snapline.py"), "--snp", snapshot, "--mainf", os.path.join(new, "v2.gf81_x86", "Main.f")], capture_output=True, text=True)
        n = re.search(r"^(\d+) pi-sections found, all match", r.stdout, re.M); want = sum(d == "master:pi_section" for d, _ in comps(new))
        if r.returncode or not n or int(n.group(1)) != want: no(f"patch_snapline check: {(r.stdout + r.stderr).strip().splitlines()[-1][:200]} (expected {want} sections)")
        o_ = R.get("orig")                                         # paper 2026-12-28 (RUNLOG sec 65): node conductances too, against the file rebuilt from the original
        if not o_ or not os.path.exists(o_) or hashlib.sha256(open(o_, "rb").read()).hexdigest() != R.get("orig_sha256"): no("patch_snapline report without the original snapshot (orig, orig_sha256)")
        c_ = subprocess.run([sys.executable, os.path.join(here, "check_snapline.py"), "--orig", o_, "--snp", snapshot, "--old-case", old, "--new-case", new], capture_output=True, text=True)
        if c_.returncode or "CHECK OK" not in c_.stdout: no(f"check_snapline: {((c_.stdout + c_.stderr).strip().splitlines() or ['no output'])[-1][:200]}")
        covered = lambda d, k: d == "master:pi_section" and k in LINE_KEYS
    elif tool == "snap_transplant":
        dn, dc = R["donors"], R["donor_cases"]
        if len(dn) != 4 or len(set(dn)) != 4: no("snap_transplant needs two donor pairs (four files)")
        for p, c in zip(dn[:2], dc):
            b = os.path.basename(c.rstrip("/\\"))
            if os.path.basename(p) not in (b + "a.snp", b + "t1.snp"): no(f"donor {p} is not a stage A or first-step snapshot of {c}")
        code = "import sys; sys.path.insert(0, sys.argv[1]); import snap_transplant as t; sys.exit(0 if t.verify(*sys.argv[2:]) else 1)"
        r = subprocess.run([sys.executable, "-c", code, here, snapshot, *dn], capture_output=True, text=True)
        if r.returncode or not re.search(r"VERIFY OK: [1-9]", r.stdout): no(f"snap_transplant.verify(): {(r.stdout + r.stderr).strip()[:200]}")
        covered = lambda d, k: k not in START_KEYS
    elif tool == "snap_setpoint":                                # paper 2026-12-28 (RUNLOG sec 69): set points captured at release, copied by the tool
        I, S_ = R.get("inputs", {}), R.get("inputs_sha256", {})
        for k_ in ("snp", "donor_old", "donor_new"):
            if not I.get(k_) or not os.path.exists(I[k_]) or hashlib.sha256(open(I[k_], "rb").read()).hexdigest() != S_.get(k_): no(f"input {k_} is missing or not the file the report names")
        for k_, c_ in (("case_old", old), ("case_new", new)):
            if os.path.normcase(os.path.dirname(os.path.abspath(I.get(k_, "")))) != os.path.normcase(os.path.abspath(c_)): no(f"input {k_} is not the report's case {c_}")
        with tempfile.TemporaryDirectory() as tmp:               # the check: the same tool on the same inputs must give the same file
            o_ = os.path.join(tmp, "again.snp")
            c_ = subprocess.run([sys.executable, os.path.join(here, "snap_setpoint.py"), "--snp", I["snp"], "--donor-old", I["donor_old"], "--donor-new", I["donor_new"],
                                 "--case-old", I["case_old"], "--case-new", I["case_new"], "--frac", str(R.get("frac", 1.0)), "--out", o_], capture_output=True, text=True)
            f_ = subprocess.run([sys.executable, os.path.join(here, "check_snapformat.py"), I["snp"], os.path.abspath(snapshot)], capture_output=True, text=True, cwd=here)   # paper 2026-12-28 (sec 88): EMTDC reads fixed columns
            if f_.returncode or "FORMAT OK" not in f_.stdout: no(f"check_snapformat: {((f_.stdout + f_.stderr).strip().splitlines() or ['no output'])[-1][:200]}")
            if c_.returncode or not os.path.exists(o_): no(f"snap_setpoint repeat: {((c_.stdout + c_.stderr).strip().splitlines() or ['no output'])[-1][:200]}")
            if hashlib.sha256(open(o_, "rb").read()).hexdigest() != sha: no("snap_setpoint repeat gives another file than the one to run")
        named = set(R.get("covers", ())) & SETPOINT_KEYS         # the report may name fewer keys than the rule allows, never more
        import live_diff                                          # paper 2026-12-28 (RUNLOG sec 70): Fortran says whether a signal block's value is frozen
        clean = True
        for c_ in {new, work}:                                    # the report's build and the case that is started
            _, fz, _p = live_diff.diff(old, c_, ("RAMP1_CFG",))
            def ramp_base(case):                                  # the tool moves a ramp's end value Y2 only: X1, X2, Y1 must be the same ramp for ramp
                return [tuple(x.split(",")[:3]) for x in re.findall(r"CALL RAMP1_CFG\(([^)]*)\)", open(os.path.join(case, "v2.gf81_x86", "Main.f"), encoding="latin1").read())]
            if fz or ramp_base(old) != ramp_base(c_): clean = False; print(f"snap_gate: live_diff {old} -> {c_}: {len(fz)} frozen lines" + "".join("\n  " + x[:160] for x in fz[:5]))
        # only control-signal blocks are taken from live_diff: electrical values sit in the .dta files, which it does not read
        covered = lambda d, k: f"{d.removeprefix('master:').removeprefix('v2:')}.{k}" in named or (clean and (d, k) in SIGNAL_KEYS)
    else: no(f"unknown tool {tool}")
    frozen = [(d, m, k, v, x, y) for d, m, kv, x, y in D for k, v in kv.items() if any(b.startswith(f"{d}|{m}.{k}={v}: ") for b in bad)]
    def held(parts, d, p, k):                                      # values of k on the instances with p's identity (not by position: stage patches add parts)
        return {num(q.get(k, "")) for dd, q in parts if dd.removeprefix("v2:") == d and all(q.get(n) == p.get(n) for n in ("P0", "Sbase", "Name") if n in p)}
    W = comps(work)
    out = {f"{d}|{m}.{k}={v}" for d, m, k, v, _, _ in frozen if not covered(d, k)}
    if tool == "snap_setpoint":                                    # units share P0 / Sbase but not Ph0 / V0: the run's case must hold, for that identity,
        N_ = comps(new)                                            # exactly the values of the new build, instance for instance
        def all_(parts, d, p, k): return sorted(str(num(q.get(k, ""))) for dd, q in parts if dd.removeprefix("v2:") == d and all(q.get(n) == p.get(n) for n in ("P0", "Sbase", "Name") if n in p))
        out |= {f"{d}|{m}.{k}={v} (the run's case holds another value)" for d, m, k, v, _, y in frozen if (d, k) not in SIGNAL_KEYS and not all_(W, d, y, k) or all_(W, d, y, k) != all_(N_, d, y, k)}
    else:
        out |= {f"{d}|{m}.{k}={v} (the run's case holds another value)" for d, m, k, v, _, y in frozen if held(W, d, y, k) != {num(v)}}
    if tool == "snap_transplant":                                  # the donors must really carry each key: old value in one, new in the other
        A_, B_ = (comps(c) for c in R["donor_cases"])
        out |= {f"{d}|{m}.{k}={v} (donor builds do not hold it)" for d, m, k, v, x, y in frozen if held(A_, d, x, k) != {num(x[k])} or held(B_, d, y, k) != {num(v)}}
    out = sorted(out)
    if out: no("not covered by the check:\n  " + "\n  ".join(out[:30]))
    print(f"snap_gate: patched snapshot OK ({tool}, sha256 {sha[:16]}, {len(frozen)} frozen values covered): SCREENING ONLY")
    return sha

def screening(*folders):
    """True if any of the run or case folders is marked screening only."""
    return any(os.path.exists(os.path.join(f, MARK)) for f in folders if f)

if __name__ == "__main__":
    b = check(sys.argv[1], sys.argv[2:], os.path.join(os.path.dirname(sys.argv[1].rstrip(r"\/")), "v2.pscx"))
    print("\n".join(b) if b else "all changes LIVE"); sys.exit(1 if b else 0)
