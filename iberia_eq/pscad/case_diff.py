"""Parameter differences between two built cases, matched by component definition and order (RUNLOG sec 160, agent claude-paper).
usage: python case_diff.py <case A folder> <case B folder>"""
import re, sys, collections
def rd(d):
    x = open(d + "/v2.pscx", encoding="utf-8", errors="ignore").read(); o = collections.defaultdict(list)
    for u in re.finditer(r'<User [^>]*?defn="([^"]+)"[^>]*>.*?</User>', x, re.S): o[u[1]].append(re.findall(r'<param name="([^"]*)" value="([^"]*)"', u[0]))
    return o
a, b = rd(sys.argv[1]), rd(sys.argv[2]); n = 0
for k in sorted(set(a) | set(b)):
    if len(a[k]) != len(b[k]): print("COUNT", k, len(a[k]), len(b[k])); continue
    for i, (p, q) in enumerate(zip(a[k], b[k])):
        P, Q = dict(p), dict(q)
        for z in sorted(set(P) | set(Q)):
            if P.get(z) != Q.get(z): n += 1; print(k, i, P.get("Name") or f"P0 {P.get(chr(80) + chr(48), chr(32))}", z, P.get(z), "->", Q.get(z))
print("differences", n)
