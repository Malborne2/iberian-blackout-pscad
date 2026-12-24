r"""Readable cases of a chain that reproduce the source step by step (claude-sld, S36-sld sec 7).

usage: python make_exact.py <out root> <stage>=<source v2.pscx>@<source saved after a build (build_probe.py --save)> [...]
Per stage, in <out root>\sld_<stage>:
  1. gen.py, SLD_EXACT=1 (DSOUT pass-throughs fed by radio links) and SLD_SEQ (module pages in the source's sequence) -> pass1
  2. PSCAD build of pass1, saved: PSCAD's automatic sequence numbers of the readable Main
  3. gen.py again with SLD_MAINSEQ (Main in manual sequence, each DSOUT radio transmitter right after its meter)
  4. exact_order.py: Main items so that EMTDC numbers the nodes and lists the branches as in the source build
  5. verify.py against the source, PSCAD build, seq_compare.py (data flow) and Main.dta against the source build
The source build is the saved source's own build folder (<saved source dir>\v2.gf81_x86). Exit 1 on a failed check.
Also checks that the stages have the same pages, components and layout (they restart from each other's snapshots).
"""
import sys, os, subprocess, json, filecmp, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1]; ST = [a.split("=", 1) for a in sys.argv[2:]]
NODEORD = os.path.join(HERE, "node_order_v67.txt")
def run(args, env=None, log=None):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True, env=env)
    if log: open(log, "w", encoding="utf-8").write(r.stdout + r.stderr)
    return r
bad = 0; links = set()
for st, spec in ST:                                          # links of every stage first (the radio feeds are page-local)
    src, saved = spec.split("@")
    d = os.path.join(ROOT, f"sld_{st}"); os.makedirs(d, exist_ok=True)
    env = dict(os.environ, SLD_EXACT="1", SLD_SEQ=saved, SLD_NODEORDER=NODEORD); env.pop("SLD_LINKS", None); env.pop("SLD_MAINSEQ", None)
    r = run([os.path.join(HERE, "gen.py"), src, os.path.join(d, "links_probe.pscx")], env)
    if r.returncode: sys.exit(f"[{st}] gen failed: {r.stdout[-400:]} {r.stderr[-400:]}")
    links |= {tuple(x) for x in json.load(open(os.path.join(d, "links_probe.pscx.links.json")))}
UNION = os.path.join(ROOT, "links_union.json"); json.dump(sorted(links), open(UNION, "w"))
for st, spec in ST:
    src, saved = spec.split("@"); sbuild = os.path.join(os.path.dirname(saved), "v2.gf81_x86")
    d = os.path.join(ROOT, f"sld_{st}"); p1 = os.path.join(d, "pass1"); os.makedirs(p1, exist_ok=True)
    env = dict(os.environ, SLD_EXACT="1", SLD_SEQ=saved, SLD_NODEORDER=NODEORD, SLD_LINKS=UNION); env.pop("SLD_MAINSEQ", None)
    r = run([os.path.join(HERE, "gen.py"), src, os.path.join(p1, "v2.pscx")], env, os.path.join(d, "gen_pass1.log"))
    if r.returncode: sys.exit(f"[{st}] gen pass 1 failed")
    r = run([os.path.join(HERE, "build_probe.py"), p1, "--save"], None, os.path.join(d, "build_pass1.log"))
    if "errors 0" not in r.stdout: sys.exit(f"[{st}] build of pass 1 failed: {r.stdout[-300:]}")
    env["SLD_MAINSEQ"] = os.path.join(p1, "v2.pscx"); g2 = os.path.join(d, "gen_pass2.pscx")
    r = run([os.path.join(HERE, "gen.py"), src, g2], env, os.path.join(d, "gen_pass2.log"))
    if r.returncode: sys.exit(f"[{st}] gen pass 2 failed")
    case = os.path.join(d, "v2.pscx")
    r = run([os.path.join(HERE, "exact_order.py"), src, g2, NODEORD, sbuild, case], None, os.path.join(d, "exact_order.log"))
    if r.returncode: sys.exit(f"[{st}] exact_order failed: {r.stdout[-300:]} {r.stderr[-300:]}")
    r = run([os.path.join(HERE, "verify.py"), src, case], None, os.path.join(d, "verify.log")); v = r.stdout.strip().splitlines()[-1]
    shutil.rmtree(os.path.join(d, "v2.gf81_x86"), ignore_errors=True)
    r = run([os.path.join(HERE, "build_probe.py"), d], None, os.path.join(d, "build.log")); b = r.stdout.strip().splitlines()[-1]
    r = run([os.path.join(HERE, "seq_compare.py"), sbuild, os.path.join(d, "v2.gf81_x86")], None, os.path.join(d, "seq_compare.log"))
    s = r.stdout.splitlines()[1] if len(r.stdout.splitlines()) > 1 else r.stdout
    dta = {f: filecmp.cmp(os.path.join(sbuild, f), os.path.join(d, "v2.gf81_x86", f), shallow=False)
           for f in ("Main.dta", "RES_Plant.dta", "SyncUnit.dta", "PumpUnit.dta", "DS.dta")}
    ok = v == "VERIFY PASS" and "errors 0" in b and r.returncode == 0 and all(dta[f] for f in dta if f != "Main.dta")
    print(f"[{st}] {v} | build: {b[9:]} | data flow: {s.strip()} | dta identical: {dta}", "OK" if ok else "FAIL")
    bad += not ok
r = run([os.path.join(HERE, "make_stages.py"), ROOT, "--layout-only"] + [f"{st}=x" for st, spec in ST])
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:]); bad += r.returncode != 0
print("EXACT STAGES", "PASS" if not bad else f"FAIL ({bad})"); sys.exit(1 if bad else 0)
