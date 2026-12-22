# S35 sec 9 (claude-mac): every module parameter that differs between two builds (pscx), grouped by definition; usage stage_diff.py A.pscx B.pscx
import sys, xml.etree.ElementTree as ET
from collections import defaultdict
def params(p):
    out = {}
    for u in ET.parse(p).getroot().iter("User"):
        d = u.get("defn") or u.get("name")
        pr = {q.get("name"): q.get("value") for q in u.iter("param")}
        key = f'{d}|{pr.get("Name") or pr.get("Sbase") or pr.get("P0") or u.get("id")}|{u.get("id")}'
        out[key] = pr
    return out
A, B = params(sys.argv[1]), params(sys.argv[2])
diff = defaultdict(list)
for k in sorted(set(A) | set(B)):
    a, b = A.get(k, {}), B.get(k, {})
    for n in sorted(set(a) | set(b)):
        if a.get(n) != b.get(n): diff[k.split("|")[0]].append((k.split("|")[1], n, a.get(n), b.get(n)))
for d, rows in diff.items():
    names = defaultdict(list)
    for who, n, x, y in rows: names[n].append((who, x, y))
    for n, l in names.items():
        print(f"{d:22s} {n:8s} x{len(l):2d}: " + "; ".join(f"{w}: {x} -> {y}" for w, x, y in l[:6]) + (" ..." if len(l) > 6 else ""))
