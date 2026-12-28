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
            if match not in ("patch_unscale.py", "patch_alpha.py", "patch_core.py", "patch_hyst.py", "patch_tsoq.py", "patch_macable.py", "patch_psstw.py", "patch_psslim.py", "patch_pvfig480.py", "patch_auto_shunt.py", "patch_no_shed.py", "patch_trip_gate.py", "patch_hvdc_q.py", "patch_hvdc_p.py", "patch_statcom.py", "patch_delay_apply.py", "patch_holdreset.py", "patch_pvm.py", "patch_perfect_shed.py", "patch_gateon.py"): bad.append(f"{s}: unknown patch script, not checked")   # (signal blocks act after a restore); patch_tsoq.py (S34 sec 216): CSH_<zone> C is written inline in the per-step E_VARRLC1_EXE call (Main.f); patch_core.py (S34 sec 194): code in varrlc0 Dsdyn, evaluated per step; v2.map and the STOF / STOL / STOI map identical to v38g0300 (tst_core); patch_gateon.py (paper 2026-12-27): v68gw4S1Y6k3e RES_Plant.f computes g1..g6 = h * EN (lines 1126-1141) and ONE (line 393) every step in RES_PlantDyn, not only in Begin; EN stays used by TRIP0 (line 945), so no signal disappears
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

if __name__ == "__main__":
    b = check(sys.argv[1], sys.argv[2:], os.path.join(os.path.dirname(sys.argv[1].rstrip(r"\/")), "v2.pscx"))
    print("\n".join(b) if b else "all changes LIVE"); sys.exit(1 if b else 0)
