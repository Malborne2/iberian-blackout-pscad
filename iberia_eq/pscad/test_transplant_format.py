"""Test of the snapshot writer of snap_transplant.py on a real snapshot (RUNLOG sec 152, agent claude-paper).
usage: python test_transplant_format.py <snapshot.snp> <Main.f> <tmp dir>
1 rewriting every history row of the line / transformer records and every node conductance with its own values returns the row character by character;
2 a synthetic donor pair that differs only in the Moroccan inertia H (4 -> 16 s) in every place where the unit's data hold it: only these fields change, columns kept;
3 a state equal to its donors comes back unchanged."""
import collections, os, sys
from snap_transplant import R, records, gmpos, putrow, flt, head, run, verify
from snap_setpoint import put
p, mf, tmp = sys.argv[1:4]; L = R(p); bad = n = 0
rows = [i + 3 + k for i, j, w in records(L) for k in (0,)] + sorted(set(gmpos(L).values()))
for i in rows:
    n += 1; q = putrow(L[i], [flt(z) for z in L[i].split()])
    if q != L[i]: bad += 1; bad < 4 and print("differs", i + 1, repr(L[i][:80]), repr(q[:80]))
print(f"1: {n} rows rewritten, {bad} differ")
off = collections.Counter(); k = ""
import re
for x in L:
    if head(x): k = re.sub(r"[:\s\d]+$", "", x.strip(" !*"))[:30]; continue
    if "." in x: off[k] += any(not (25 * m <= z.start() and z.end() <= 25 * m + 24) for m, z in enumerate(re.finditer(r"\S+", x)))
print("rows off the 25-column grid:", {a: b for a, b in off.items() if b})
D = list(L); h = [i for i, x in enumerate(L) if x.split()[:1] == ["5556.000000000000"] and "4.000000000000000" in x.split()]; print("Moroccan data rows", [i + 1 for i in h])
for i in h: put(D, (i, L[i].split().index("4.000000000000000")), 16.0)
don = os.path.join(tmp, "don.snp"); out = os.path.join(tmp, "out.snp"); open(don, "wb").write("\r\n".join(D).encode("latin1"))
run(p, p, don, mf, mf, out, old2=p, new2=don); T = R(out); c = [(i + 1, m, a, b) for i, (x, y) in enumerate(zip(L, T)) if x != y for m, (a, b) in enumerate(zip(x.split(), y.split())) if a != b]
print("2: changed", c, "file as the donor:", T == D, "| verify", verify(out, p, don, p, don)); run(p, p, p, mf, mf, out, verbose=False); print("3: unchanged", open(out, "rb").read() == open(p, "rb").read())
