r"""Compare PSCAD's compiled electrical network of two builds (claude-sld, S36): the Main.dta branch data with node numbers
replaced by the node names PSCAD writes in each line's comment; order-free (multiset) comparison. Also the unit .dta files
and the NODES / BRANCHES counts of v2.map. Exit 1 on any difference.
usage: python dta_compare.py <build folder A (v2.gf81_x86)> <build folder B>"""
import sys, os, re, collections
os.environ.setdefault('PYTHONHASHSEED', '0')
A, B = sys.argv[1:3]
def canon(path):
    L = open(path, encoding="utf-8", errors="replace").read().splitlines(); num = {"0": "GND"}; out = collections.Counter(); sec = ""
    for l in L:
        if "//" in l:
            body, com = l.split("//", 1); t = body.split(); c = com.split()
            ints = [x for x in t if re.fullmatch(r"-?\d+", x)]
            names = c[1:]
            for k, n in enumerate(names[:len(t)]):
                if k < len(t) and re.fullmatch(r"\d+", t[k]): num[t[k]] = n
    blk = ""
    for l in L:
        s = l.strip()
        if not s: continue
        if s.startswith("!"): blk = s; continue                  # block title (e.g. '! 3 phase PI Section - L_CAR')
        if s.endswith(":"): sec = s; blk = ""; continue
        body = s.split("//")[0].split()
        if sec == "BRANCHES:": nlead = 2
        elif sec == "TRANSFORMERS:" and len(body) == 3 and body[2] == "/" and all(re.fullmatch(r"\d+", x) for x in body[:2]): nlead = 2
        elif sec == "TRANSFORMERS:" and "Winding Transformer" in blk and len(body) >= 4 and body[-1] == "/" and all(re.fullmatch(r"\d+", x) for x in body[:2]): nlead = 2
        else: nlead = 0
        lead = tuple(num.get(x, "?" + x) for x in body[:nlead])
        out[(sec, blk if sec != "BRANCHES:" else "", lead, tuple(body[nlead:]))] += 1
    # PSCAD names unnamed nodes NT_<k>(<phase>) in creation order: replace each NT base name by its connections to named nodes
    def base(n): m = re.match(r"(NT_\d+)(\(\d+\))?$", n); return (m.group(1), m.group(2) or "") if m else None
    sig = collections.defaultdict(list)
    for (sec_, bl_, lead, rest), k in out.items():
        for i, n in enumerate(lead):
            b = base(n)
            if b: sig[b[0]].append((sec_, bl_, tuple(x if not base(x) else "NT" + base(x)[1] for x in lead), i, rest, k))
    ren = {nt: "NT<" + str(hash(tuple(sorted(v)))) + ">" for nt, v in sig.items()}
    if len(set(ren.values())) != len(ren): print("note: NT nodes with equal signatures in", path)
    out2 = collections.Counter()
    for (sec_, bl_, lead, rest), k in out.items():
        out2[(sec_, bl_, tuple(ren[base(n)[0]] + base(n)[1] if base(n) else n for n in lead), rest)] += k
    return out2
bad = 0
for f in ("Main.dta", "RES_Plant.dta", "SyncUnit.dta", "PumpUnit.dta", "DS.dta"):
    a, b = canon(os.path.join(A, f)), canon(os.path.join(B, f))
    if a != b:
        bad += 1; d1, d2 = a - b, b - a
        print(f"FAIL {f}: {sum(d1.values())} lines only in A, {sum(d2.values())} only in B"); [print("   A", k) for k in list(d1)[:5]]; [print("   B", k) for k in list(d2)[:5]]
    else: print(f"OK   {f}: {sum(a.values())} lines identical after node renumbering")
def mp(d): return {k: v for k, v in re.findall(r"(\w+)\s*=\s*(\d+)", open(os.path.join(d, "v2.map"), errors="replace").read())}
ma, mb = mp(A), mp(B)
for k in ("NODES", "NBRANCH", "BRANCHES", "NSUBS", "NTRANS"):
    if k in ma or k in mb:
        print(("OK  " if ma.get(k) == mb.get(k) else "DIFF"), k, ma.get(k), mb.get(k)); bad += ma.get(k) != mb.get(k)
print("NPAGES", ma.get("NPAGES"), "->", mb.get("NPAGES"))
sys.exit(1 if bad else 0)
