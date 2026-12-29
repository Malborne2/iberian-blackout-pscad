"""Moves changed FROZEN values (lines, transformers, machine and exciter data, ramps, ...) into an existing EMTDC snapshot (RUNLOG sec 58, agent claude-paper). Experimental until the PSCAD test has passed.
usage: python iberia_eq/pscad/snap_transplant.py --snp <state.snp> --old <donor of the old build> --new <donor of the new build> --mainf-old <Main.f> --mainf-new <Main.f> --out <out.snp> [--list]
Donor = snapshot PSCAD itself writes for a build at the same early time (best: after the first time step). PSCAD so computes every fixed value, whatever the component.
Rule per value:  donor old = donor new -> kept from the state;  donors differ and state = donor old -> frozen value, taken from donor new;  donors differ and state differs too -> running state, kept and counted.
--old2 / --new2: donors of the same builds at a second time. Only values constant between both times move, which keeps switch flags and limiters that happen to coincide out (use them).
Special: line / transformer records (history rebuilt for the new values with unchanged currents) and node conductances [GM] (only the change of the records and of fixed branches is added).
Refused: other dimensions, or another order of the units in Main.f."""
import argparse, collections, re, sys, numpy as np
from snap_setpoint import put
R = lambda p: open(p, "rb").read().decode("latin1").split("\r\n")
def head(x): return bool(re.match(r"\s*!\s*\*{0,3}\s*[A-Z_]", x))
def order(p):
    f = re.sub(r"&\s*\n\s*&", "", open(p, encoding="latin1").read()); return [(n, a.replace(" ", "")) for n, a in re.findall(r"CALL (SyncUnitDyn|PumpUnitDyn|RES_PlantDyn|DSDyn)\(([^,]*,[^,]*,[^,]*)", f)]
def flt(t): return float(t.replace("D", "E"))
def putrow(x, v):
    """row x with its numbers replaced by v: EMTDC reads fixed columns, G24.16E3 with one blank between (RUNLOG sec 88 / 152)"""
    L = [x]; n = len(x.split())
    if n != len(v): sys.exit("REFUSED: row with another count of values")
    for m in range(n): put(L, (0, m), v[m])
    return L[0]
def putraw(s, n, ms):
    """row s with the fields ms taken as PSCAD's own text from row n; the fields must stand in the same columns"""
    a, b = ([z.span() for z in re.finditer(r"\S+", x)] for x in (s, n)); f24 = len(s) == len(n) and all(e <= 25 * m + 24 and b_ >= 25 * m for m, (b_, e) in enumerate(a)) and all(e <= 25 * m + 24 and b_ >= 25 * m for m, (b_, e) in enumerate(b))
    if f24:
        for m in ms: s = s[:25 * m] + n[25 * m:25 * m + 24] + s[25 * m + 24:]
        return s
    if len(s) != len(n) or any(a[m][1] != b[m][1] for m in ms): sys.exit("REFUSED: fields in other columns")
    for m in ms: q = min(a[m][0], b[m][0]); s = s[:q] + n[q:b[m][1]] + s[b[m][1]:]
    return s
def ints(L, i): return [int(z) for z in L[i].split()] if re.fullmatch(r"[\s\d-]+", L[i]) else []
def records(L):
    s = next(i for i, x in enumerate(L) if "*** TRANSFORMER DATA" in x); e = next(i for i, x in enumerate(L) if "*** HARMONIC SOLUTION DATA" in x and i > s); I = []; i = s + 1
    while i < e:
        q = ints(L, i)
        if len(q) == 2 and q[0] in (2, 3) and len(ints(L, i + 1)) == q[0] == len(ints(L, i + 2)) and min(ints(L, i + 1)) > 0: I.append(i); i += 3
        else: i += 1
    return [(i, j, len(ints(L, i + 1))) for i, j in zip(I, I[1:] + [e])]
def mats(L, i, j, w):
    """first of the 4 w matrix rows: A = G (X - R) with G = inv(X + R) checked"""
    for t in range(i + 3 + 3, j - 4 * w + 1):
        try: B = [np.array([flt(z) for z in L[t + k].split()]) for k in range(4 * w)]
        except ValueError: continue
        if any(len(b) != w for b in B): continue
        A, G, X, Rr = (np.array([B[4 * p + k] for p in range(w)]) for k in range(4))
        if abs(X).max() > 0 and np.allclose(G @ (X + Rr), np.eye(w), atol=1e-6): return t, A, G, X, Rr
    return None
def gmpos(L):
    g = next(i for i, x in enumerate(L) if "Node conductances [GM]" in x); B = [i for i in range(g) if re.fullmatch(r"\s*[01]{100,}\s*", L[i])]; P, c = {}, 0
    for u, i in enumerate(B):
        for w, z in enumerate(L[i].strip()):
            if z == "1": P[u + 1, w + 1] = g + 1 + c; c += 1
    return P
def section(L, n):
    i = next(i for i, x in enumerate(L) if x.strip() == "!" + n); o = []
    for k in range(i + 1, len(L)):
        if L[k].strip().startswith("!"): break
        o += [(k, m) for m in range(len(L[k].split()))]
    return o
def switches(*Ls):
    """positions of the switching branches (converters, breakers) in GEQ, GEQD, OPENBR and IORV: on / off is running state, never moved"""
    IO = [section(L, "IORV") for L in Ls]; v = [[int(L[z[0]].split()[z[1]]) for z in io] for L, io in zip(Ls, IO)]; sw = [b for b in range(len(v[0])) if len({x[b] for x in v}) > 1 or v[0][b] < 0]
    return {section(Ls[0], n)[b] for n in ("GEQ", "GEQD", "OPENBR", "IORV") for b in sw}
def run(state, old, new, mo, mn, out=None, verbose=True, old2=None, new2=None):
    S, O, N = R(state), R(old), R(new); O2, N2 = R(old2) if old2 else O, R(new2) if new2 else N; rep = collections.OrderedDict()
    if not len(S) == len(O) == len(N) == len(O2) == len(N2): sys.exit("REFUSED: different snapshot dimensions (nodes, branches or storage)")
    if order(mo) != order(mn): sys.exit("REFUSED: the units are in another order in the two builds")
    Rs, Ro, Rn = records(S), records(O), records(N); sk = set()
    if [r[:3] for r in Rs] != [r[:3] for r in Rn]: sys.exit("REFUSED: other transformer records")
    P = gmpos(S); D = collections.defaultdict(float); T = list(S); nrec = 0
    def add(na, nb, d):
        for a in range(len(na)):
            for b in range(len(na)):
                for u, v, s in ((na[a], na[b], 1), (nb[a], nb[b], 1), (na[a], nb[b], -1), (nb[a], na[b], -1)):
                    if u > 0 and v > 0 and d[a, b]: D[u, v] += s * d[a, b]
    for i, j, w in Rs:
        a, b, c = mats(S, i, j, w), mats(O, i, j, w), mats(N, i, j, w)
        if not (a and b and c) or np.allclose(b[2], c[2], rtol=1e-9, atol=0): continue
        if not np.allclose(a[2], b[2], rtol=1e-9, atol=0): sys.exit(f"REFUSED: record at row {i} of the state does not belong to the old build")
        t, A0, G0, _, _ = a; _, A1, G1, X1, R1 = c; H = [np.array([flt(z) for z in S[i + 3 + k].split()]) for k in range(3)]
        cur = H[1]; T[i + 3] = putrow(S[i + 3], A1 @ cur + G1 @ np.linalg.solve(G0, H[0] - A0 @ cur)); nrec += 1; add(ints(S, i + 1), ints(S, i + 2), G1 - G0)
        for k in range(4 * w): T[t + k] = N[t + k]
        sk.update(range(i, j))
    skip = switches(S, O, N, O2, N2)
    F, E, Gs = section(S, "IEF"), section(S, "IET"), section(S, "GEQ"); tok = lambda L, z: L[z[0]].split()[z[1]]
    k = "head"; gm = set(P.values())
    for i, (s, o, n) in enumerate(zip(S, O, N)):
        if head(s): k = re.sub(r"[:\s\d]+$", "", s.strip(" !*"))[:28]; continue
        if i in sk or i in gm or k.startswith("PGB") or k in ("MAP", "head"): continue
        if o == n: continue
        a, b, c = s.split(), o.split(), n.split(); b2, c2 = O2[i].split(), N2[i].split(); q = rep.setdefault(k, [0, 0])
        if not len(a) == len(b) == len(c): sys.exit(f"REFUSED: row {i} ({k}) has another length")
        ch = []
        for m in range(len(a)):
            if b[m] == c[m] or (i, m) in skip: continue
            if a[m] == b[m] == b2[m] and c[m] == c2[m]: a[m] = c[m]; ch.append(m); q[0] += 1
            else: q[1] += 1
        if ch: T[i] = putraw(s, n, ch)
    for z, zf, zt in zip(Gs, F, E):                                                                                  # fixed branches whose equivalent conductance changed
        g0, g1 = flt(tok(S, z)), flt(tok(T, z))
        if g0 != g1: add([int(tok(S, zf))], [int(tok(S, zt))], np.array([[g1 - g0]]))
    for (u, v), d in D.items(): r = P[u, v]; T[r] = putrow(S[r], [flt(S[r]) + (d if u == v else -d)])
    if verbose:
        print(f"{nrec} line / transformer records changed, {len(D)} node conductances"); print("section: frozen values moved, differing running values kept"); [print(f"  {k:28s} {a:6d} {b:6d}") for k, (a, b) in rep.items() if a or b]
    if out: open(out, "wb").write("\r\n".join(T).encode("latin1")); print("written", out)
    return S, T
def verify(patched, old, new, old2, new2):
    """every value that is constant in both builds and differs between them must hold the value of the new build; for the snapshot gate"""
    T, O, N, O2, N2 = (R(p) for p in (patched, old, new, old2, new2)); k = ""; ok = 0; bad = []
    if len({len(z) for z in (T, O, N, O2, N2)}) > 1: sys.exit("VERIFY FAILED: different dimensions")
    sk = switches(T, O, N, O2, N2)
    for i, (t, o, n, p, q) in enumerate(zip(T, O, N, O2, N2)):
        if head(t): k = re.sub(r"[:\s\d]+$", "", t.strip(" !*"))[:28]; continue
        if o == n or k.startswith("PGB") or k == "Node conductances [GM]": continue
        for m, z in enumerate(zip(t.split(), o.split(), n.split(), p.split(), q.split())):
            if (i, m) not in sk and z[1] == z[3] and z[2] == z[4] and z[1] != z[2]:
                try: g = abs(flt(z[0]) - flt(z[2])) <= 1e-9 * max(abs(flt(z[2])), 1e-12)
                except ValueError: g = z[0] == z[2]
                if g: ok += 1
                else: bad.append((k, i, m, z[0], z[2]))
    a, b = (dict(((i, 0), mats(L, i, j, w)) for i, j, w in records(L)) for L in (T, N)); r = [i[0] for i in a if a[i] and b[i] and not np.allclose(a[i][2], b[i][2], rtol=1e-9, atol=0)]
    print(f"VERIFY {'OK' if not bad and not r else 'FAILED'}: {ok} fixed values as in the new build, {len(bad)} not, {len(r)} line / transformer records not"); [print("  ", *x) for x in bad[:12]]; return not bad and not r
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); [ap.add_argument("--" + x, required=x != "out") for x in ("snp", "old", "new", "mainf-old", "mainf-new", "out")]; ap.add_argument("--old2"); ap.add_argument("--new2"); a = ap.parse_args(); run(a.snp, a.old, a.new, a.mainf_old, a.mainf_new, a.out, old2=a.old2, new2=a.new2)
    if a.out and a.old2 and a.new2: sys.exit(0 if verify(a.out, a.old, a.new, a.old2, a.new2) else 3)
