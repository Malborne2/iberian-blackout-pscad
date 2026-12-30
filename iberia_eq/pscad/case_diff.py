"""Parameter differences between two built cases, matched by component definition and order (RUNLOG sec 160, agent claude-paper).
usage: python case_diff.py <case A folder> <case B folder> [--allow REGEX ...]
With --allow (claude-main, paper 2026-12-29): exit 1 if any difference line matches none of the patterns, or a component count differs."""
import os, re, sys, collections
def rd(d):
    x = open(d + "/v2.pscx", encoding="utf-8", errors="ignore").read(); o = collections.defaultdict(list)
    for u in re.finditer(r'<User [^>]*?defn="([^"]+)"[^>]*>.*?</User>', x, re.S): o[u[1]].append(re.findall(r'<param name="([^"]*)" value="([^"]*)"', u[0]))
    return o
a, b = rd(sys.argv[1]), rd(sys.argv[2]); n = 0; bad = []
allow = sys.argv[sys.argv.index("--allow") + 1:] if "--allow" in sys.argv else None
exact = set()                                            # claude-main 2026-12-30: "@file" = exact allowed lines, one per line (too long for a command line)
for f in (x[1:] for x in allow or [] if x.startswith("@")):
    exact |= set(open(f if os.path.isabs(f) else os.path.join(os.path.dirname(os.path.abspath(__file__)), f), encoding="utf-8").read().split("\n"))
def out(*s):
    l = " ".join(str(z) for z in s); print(l)
    if allow is not None and l not in exact and not any(re.search(r, l) for r in allow if not r.startswith("@")): bad.append(l)
for k in sorted(set(a) | set(b)):
    if len(a[k]) != len(b[k]): out("COUNT", k, len(a[k]), len(b[k])); continue
    for i, (p, q) in enumerate(zip(a[k], b[k])):
        P, Q = dict(p), dict(q)
        for z in sorted(set(P) | set(Q)):
            if P.get(z) != Q.get(z): n += 1; out(k, i, P.get("Name") or f"P0 {P.get('P0', '')}", z, P.get(z), "->", Q.get(z))
print("differences", n)
if bad: print(f"case_diff: REFUSED, {len(bad)} difference(s) outside the order:"); print("\n".join(bad[:20])); sys.exit(1)
