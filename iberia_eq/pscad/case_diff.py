"""Parameter differences between two built cases, matched by component definition and order (RUNLOG sec 160, agent claude-paper).
usage: python case_diff.py <case A folder> <case B folder> [--allow REGEX ...]
With --allow (claude-main, paper 2026-12-29): exit 1 if any difference line matches none of the patterns, or a component count differs."""
import re, sys, collections
def rd(d):
    x = open(d + "/v2.pscx", encoding="utf-8", errors="ignore").read(); o = collections.defaultdict(list)
    for u in re.finditer(r'<User [^>]*?defn="([^"]+)"[^>]*>.*?</User>', x, re.S): o[u[1]].append(re.findall(r'<param name="([^"]*)" value="([^"]*)"', u[0]))
    return o
a, b = rd(sys.argv[1]), rd(sys.argv[2]); n = 0; bad = []
allow = sys.argv[sys.argv.index("--allow") + 1:] if "--allow" in sys.argv else None
def out(*s):
    l = " ".join(str(z) for z in s); print(l)
    if allow is not None and not any(re.search(r, l) for r in allow): bad.append(l)
for k in sorted(set(a) | set(b)):
    if len(a[k]) != len(b[k]): out("COUNT", k, len(a[k]), len(b[k])); continue
    for i, (p, q) in enumerate(zip(a[k], b[k])):
        P, Q = dict(p), dict(q)
        for z in sorted(set(P) | set(Q)):
            if P.get(z) != Q.get(z): n += 1; out(k, i, P.get("Name") or f"P0 {P.get('P0', '')}", z, P.get(z), "->", Q.get(z))
print("differences", n)
if bad: print(f"case_diff: REFUSED, {len(bad)} difference(s) outside the order:"); print("\n".join(bad[:20])); sys.exit(1)
