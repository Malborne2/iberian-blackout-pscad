r"""Reference-chain gate (RUNLOG S34 sec 153, owner, strict; AGENTS.md sec 7).

Diffs a staged variant's written case against the best run's build of the same stage (best_chain.json) with verify_case --ref.
Only the chain's declared levers and the per-build relay levels (derived) may differ. This is the check that would have refused
the v4x B2 cases, built without the stage-C Kpf / PSS / Krt values the best chain (v38k3fb1 / v38g0300) carried from r 0 (sec 152).

For any chain other than the best run's own, a pre-launch twin benchmark against the best run must also exist and pass
(replay chains; prevention-measure chains follow measure_gate.py instead; stages A / B1 / B2 only; stage-C snapshot runs are exempt, owner sec 182):
logs_s34/bench_<chain>.txt with the line 'BENCH PASS' (bench_twin.py).

usage: python iberia_eq\pscad\ref_check.py --name <variant> --stage b1|b2|c|c1|c2 [--pscx <case>]
exit 0 = pass, 1 = refused.
"""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--stage", required=True); ap.add_argument("--pscx")
A = ap.parse_args()
J = json.load(open(os.path.join(HERE, "best_chain.json"), encoding="utf-8"))
ROOT = os.environ.get("PSCAD_RUNROOT") or sys.exit("ref_check: PSCAD_RUNROOT not set")
keys = [k for k in J["chains"] if A.name.startswith(k)]
if not keys: sys.exit(f"ref_check: REFUSED: chain of {A.name} not declared in best_chain.json (levers + twin keys)")
ch = max(keys, key=len); C = J["chains"][ch]
if A.stage == "cr": A.stage = "c"                                # S36 sec 62: a continuation from the r 100 snapshot is checked as stage C
if "measure" in C:                                              # owner 2026-12-25: prevention measures have their own rule set (AGENTS.md sec 7.9)
    sys.path.insert(0, HERE); from measure_gate import gate
    e = gate(ch, C, A.stage, A.pscx or os.path.join(ROOT, A.name, "v2.pscx"), ROOT)
    if e: sys.exit(f"ref_check: REFUSED: measure chain {ch}: {e}")
    print("ref_check: PASS"); sys.exit(0)
stg = "c_forced" if A.stage == "c" and A.name.endswith("k3f") else A.stage                 # approach B step 1 (forced relays)
ref = os.path.join(ROOT, J["stage_build"][stg], "v2.pscx")
if not os.path.exists(ref): sys.exit(f"ref_check: REFUSED: reference build {ref} missing")
px = A.pscx or os.path.join(ROOT, A.name, "v2.pscx")
sys.path.insert(0, HERE); import snap_gate                       # owner 2026-12-28: a screening-only run is never a reference or best run
RUNS = os.environ.get("PSCAD_RUNS", os.path.join(ROOT, "v2_runs"))
for n_ in (J["best"], J["stage_build"][stg]):
    if snap_gate.screening(os.path.join(RUNS, n_), os.path.join(ROOT, n_)): sys.exit(f"ref_check: REFUSED: {n_} is screening only (patched snapshot): not a reference or best run")
r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", px, "--ref", ref, "--allow", ",".join(J["derived"] + C["allow"])],
                   capture_output=True, text=True)
print(f"reference chain: {A.name} (chain {ch}, stage {A.stage}) vs {J['stage_build'][stg]} (best {J['best']})")
print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("FAIL", "full diff", "verify_case"))))
if r.returncode: sys.exit(f"ref_check: REFUSED: {A.name} differs from the best chain beyond the declared levers of {ch}")
if ch != J["best"][:len(ch)] or not J["best"].startswith(ch):
    if A.stage.startswith("c"):                                  # owner 2026-12-18 (sec 182): stage-C snapshot runs (~1 h) are exempt from the
        print("twin benchmark: not required for stage C (snapshot run; owner sec 182)"); print("ref_check: PASS"); sys.exit(0)   # twin bench; cold / B stages keep it
    if ch in J.get("bench_override", {}): print(f"twin benchmark: OVERRIDDEN by the owner: {J['bench_override'][ch]}"); print("ref_check: PASS"); sys.exit(0)
    bf = os.path.join(HERE, "logs_s34", f"bench_{ch}.txt")
    if not os.path.exists(bf) or "BENCH PASS" not in open(bf, encoding="utf-8").read():
        sys.exit(f"ref_check: REFUSED: no passing twin benchmark {bf} (python iberia_eq/pscad/bench_twin.py {ch})")
    sys.path.insert(0, HERE); from twin_cfg import BASE0, CL, RT; import hashlib
    cfg = hashlib.sha1((f"{BASE0},{CL},{RT}" + C["twin"] + json.dumps(J["best_twin"])).encode()).hexdigest()[:12]
    if f"twin-config {cfg}" not in open(bf, encoding="utf-8").read(): sys.exit(f"ref_check: REFUSED: {bf} was made with another twin set-up (rerun bench_twin.py {ch})")
    print(f"twin benchmark: {bf} BENCH PASS")
print("ref_check: PASS")
