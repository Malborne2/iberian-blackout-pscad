r"""Network-element diff of two PSCAD cases (S36 sec 26): every Main-page electrical component that is not a machine / RES / relay,
with the parameters that differ (lines, sources, transformers, shunts).

usage: python iberia_eq\pscad\net_diff.py A.pscx B.pscx
Components are matched by definition + Name parameter (else by position).
"""
import sys, xml.etree.ElementTree as ET
SKIP = ("SyncUnit", "RES_Plant", "PumpUnit", "pgb", "datalabel", "const", "sumjct", "gain", "realpole", "comparator", "nodelabel", "import", "export")
def comps(p):
    r = ET.parse(p).getroot(); m = [d for d in r.iter("Definition") if d.get("name") == "Main"][0].find("schematic"); out = {}
    for c in m.iter("User"):
        dn = c.get("name", ""); 
        if any(s in dn for s in SKIP): continue
        ps = {q.get("name"): q.get("value") for q in c.iter("param")}
        key = f'{dn}|{ps.get("Name") or ps.get("Name1") or ps.get("NAME") or (c.get("x"), c.get("y"))}'
        out[key] = ps
    return out
A, B = comps(sys.argv[1]), comps(sys.argv[2])
for k in sorted(set(A) | set(B)):
    if k not in A: print("only B:", k); continue
    if k not in B: print("only A:", k); continue
    d = {q: (A[k].get(q), B[k].get(q)) for q in set(A[k]) | set(B[k]) if A[k].get(q) != B[k].get(q)}
    if d: print(k, "  ".join(f"{q}: {a} -> {b}" for q, (a, b) in sorted(d.items())))
