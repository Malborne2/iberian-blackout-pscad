r"""Readable cases of every stage of a chain, each verified against its source, plus a cross-stage structure check (claude-sld, S36).

usage: [SLD_NODEORDER=<node order file>] python make_stages.py <out root> <stage>=<source v2.pscx> [...]      e.g. a=..\v52A\v2.pscx b1=..\v67k\v2.pscx b2=.. c=..
Writes <out root>\sld_<stage>\v2.pscx. The stages restart from each other's snapshots, so their storage maps must agree: the
readable cases must have the same pages and the same components (ids, definitions, positions) as each other wherever their
sources do; only parameter values (and the definition swaps the sources themselves have) may differ. Exit 1 on any failure."""
import sys, os, re, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pscx as X, classify as CL
ROOT = sys.argv[1]; ST = [a.split("=", 1) for a in sys.argv[2:] if not a.startswith("--")]
# <stage>=<source>@<saved source> (S36-sld sec 7): the source case saved by PSCAD after a build (build_probe.py --save) gives the
# module pages its sequence numbers (gen.py SLD_SEQ, manual ordering); with SLD_EXACT=1 the stage reproduces the source step by step.
SEQF = {st: (src.split("@", 1)[1] if "@" in src else "") for st, src in ST}; ST = [(st, src.split("@", 1)[0]) for st, src in ST]
def genv(st, base):
    e = dict(base); e.pop("SLD_SEQ", None)
    if SEQF[st]: e["SLD_SEQ"] = SEQF[st]
    return e
# S36 speed fix: Main is written in the node order of the source build, so EMTDC numbers the nodes as in the source (the
# numbering sets the network-matrix fill-in; geographic order ran 1.65x slower). Default: node_order_v67.txt (from the v67Y6k3e build).
os.environ.setdefault("SLD_NODEORDER", os.path.join(HERE, "node_order_v67.txt"))
bad = 0
U_ = set()
LAYOUT_ONLY = "--layout-only" in sys.argv                   # only the cross-stage structure check (make_exact.py)
for st, src in ([] if LAYOUT_ONLY else ST):                 # pass 1: the links each stage needs
    o = os.path.join(ROOT, f"sld_{st}"); os.makedirs(o, exist_ok=True); o = os.path.join(o, "v2.pscx")
    env = {k: v for k, v in os.environ.items() if k != "SLD_LINKS"}
    r = subprocess.run([sys.executable, os.path.join(HERE, "gen.py"), src, o], capture_output=True, text=True, env=genv(st, env))
    if r.returncode: sys.exit(f"[{st}] gen failed: {r.stdout[-500:]} {r.stderr[-500:]}")
    U_ |= {tuple(x) for x in __import__("json").load(open(o + ".links.json"))}
if not LAYOUT_ONLY:
    UNION = os.path.join(ROOT, "links_union.json"); __import__("json").dump(sorted(U_), open(UNION, "w"))
    print("union of radio links over the stages:", len(U_)); os.environ["SLD_LINKS"] = UNION
for st, src in ([] if LAYOUT_ONLY else ST):
    out = os.path.join(ROOT, f"sld_{st}"); os.makedirs(out, exist_ok=True); o = os.path.join(out, "v2.pscx")
    r = subprocess.run([sys.executable, os.path.join(HERE, "gen.py"), src, o], capture_output=True, text=True, env=genv(st, os.environ))
    print(f"[{st}] gen:", (r.stdout.strip().splitlines() or ["?"])[-1][:120], r.stderr[-300:])
    r2 = subprocess.run([sys.executable, os.path.join(HERE, "verify.py"), src, o], capture_output=True, text=True)
    print(f"[{st}] verify:", r2.stdout.strip().splitlines()[-1]); bad += r2.returncode != 0 or r.returncode != 0
def layout(p):
    c = X.Case(p); L = {}
    for pg in ["Main"] + CL.MODULES:
        us, ws = c.items(pg)
        for u in us: L[(pg, u["id"])] = (u["defn"], u["x"], u["y"], u["orient"]) if u["defn"] not in ("master:datalabel", "master:ground", "master:annotation", "master:radiolink", "master:nodelabel") else (u["defn"], u["x"], u["y"], u["P"].get("Name", ""))
        L[(pg, "labels")] = tuple(sorted((u["defn"], u["x"], u["y"], u["P"].get("Name", "")) for u in us if u["defn"] in ("master:datalabel", "master:ground", "master:radiolink", "master:nodelabel")))
        L[(pg, "wires")] = tuple(sorted(tuple(w["v"]) for w in ws))
    return L
ref_st = ST[-1][0]; REF = layout(os.path.join(ROOT, f"sld_{ref_st}", "v2.pscx"))
for st, src in ST[:-1]:
    Lx = layout(os.path.join(ROOT, f"sld_{st}", "v2.pscx")); keys = set(Lx) | set(REF)
    diff = [k for k in keys if Lx.get(k) != REF.get(k)]
    same_pos = [k for k in diff if k in Lx and k in REF and Lx[k][1:3] == REF[k][1:3]]   # same place, other definition (source swap)
    other = [k for k in diff if k not in same_pos]
    print(f"[{st}] vs [{ref_st}]: {len(diff)} differences, {len(same_pos)} definition swaps in place, {len(other)} other",
          [(k, Lx.get(k), REF.get(k)) for k in other[:4]])
    bad += len(other) > 0
print("STAGES", "PASS" if not bad else f"FAIL ({bad})"); sys.exit(1 if bad else 0)
