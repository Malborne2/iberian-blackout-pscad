r"""Calculation order of two PSCAD builds: which assignments moved, apart from added ones (RUNLOG sec 209, claude-paper). usage: order_diff.py <Main.f A> <Main.f B>"""
import re, sys, difflib
def seq(f):
    s = re.sub(r"&\n\s+&", "", open(f, encoding="utf8", errors="replace").read()); o = []; sub = ""; n = {}
    for l in s.split("\n"):
        if l[:1] in "!Cc" and l[:1]: continue
        m = re.match(r"\s+SUBROUTINE (\w+)", l); sub = m.group(1) if m else sub
        m = re.match(r"\s+(?:IF ?\(.*\) ?)?([A-Za-z_]\w*)(\([^=]*\))? *= *(.*)", l)
        if m and not re.search(r"STO[FILC]\(|^(RVD|IVD|RTC|ITC|NSTO|NRT|ICALL|ISTO|IT_|RT_|NSTORF)", m.group(1) + " " + m.group(3)) and not m.group(1).startswith(("RVD", "IVD", "NSTO")):
            k = (sub, m.group(1), re.sub(r"\s|\d{6,}", "", m.group(3))[:60]); n[k] = n.get(k, 0) + 1; o.append(k + (n[k],))
    return o
a, b = seq(sys.argv[1]), seq(sys.argv[2]); A, B = set(a), set(b); print("assignments", len(a), len(b), "| only in A", len(A - B), "| only in B", len(B - A)); print("   only in A:", [x[:3] for x in a if x not in B][:20])
x, y = [k for k in a if k in B], [k for k in b if k in A]; sm = difflib.SequenceMatcher(None, x, y, autojunk=False); mv = [o for o in sm.get_opcodes() if o[0] != "equal"]
print("common", len(x), "| same order:", x == y, "| moved blocks", len(mv), "| moved", sum(i2 - i1 for _, i1, i2, _, _ in mv)); [print("  ", o[0], [k[:2] for k in x[o[1]:o[2]]][:6], "->", [k[:2] for k in y[o[3]:o[4]]][:6]) for o in mv[:14]]
# moved assignments that swapped sides with one of their inputs: only these change a result (one-step delay)
X = {k: i for i, k in enumerate(x)}; Y = {k: i for i, k in enumerate(y)}; D = {}
for k in x: D.setdefault((k[0], k[1]), []).append(k)
sw = [(k[1], u[1], "input now later (one step older)" if Y[u] > Y[k] else "input now earlier (one step newer)") for k in x for v in set(re.findall(r"[A-Za-z_]\w*", k[2])) - {k[1]} for u in D.get((k[0], v), []) if (X[u] < X[k]) != (Y[u] < Y[k])]
print("names moved:", sorted({k[1] for o in mv for k in x[o[1]:o[2]] if k[1] not in ("STORL",)})); print("input order swapped:", len(sw)); [print("  ", s) for s in sw[:30]]
