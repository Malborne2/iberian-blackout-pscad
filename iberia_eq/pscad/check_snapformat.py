"""Column-format check of a patched EMTDC snapshot (RUNLOG sec 88, agent claude-paper). EMTDC reads fixed columns, so equal values are not enough.
usage: check_snapformat.py <original.snp> <patched.snp>
1 the writer g24 reproduces every STOF / STORF / RTCF value of the original character by character; 2 every changed line keeps its length, and changes only inside whole 24-character fields that hold one number."""
import re, sys
from snap_setpoint import R, sec, val, g24
A, P = R(sys.argv[1]), R(sys.argv[2]); n = bad = 0
for s in ("STOF", "STORF", "RTCF"):
    for i, m in sec(A, s):
        n += 1; q = A[i][25 * m:25 * m + 24]
        if g24(val(A, (i, m))) != q: bad += 1; bad <= 5 and print("writer differs", s, i + 1, m, repr(q), repr(g24(val(A, (i, m)))))
print(f"writer: {n} values, {bad} differ"); ch = fb = 0
if len(A) != len(P): sys.exit("FORMAT BAD: line count")
num = re.compile(r"\s*-?\d*\.\d+(E[+-]\d{3})?\s*$")
for i, (a, p) in enumerate(zip(A, P)):
    if a == p: continue
    ch += 1; k = range(0, len(a), 25)
    if len(a) != len(p) or any(a[b + 24:b + 25] != p[b + 24:b + 25] or not num.match(p[b:b + 24]) for b in k): fb += 1; fb <= 5 and print("bad line", i + 1, repr(p[:80]))
print(f"changed lines {ch}, bad {fb}"); sys.exit("FORMAT BAD" if bad or fb else print("FORMAT OK"))
