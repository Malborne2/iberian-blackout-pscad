"""Full check of a line-patched snapshot, node conductances included, and the report for the snapshot gate (RUNLOG sec 65, agent claude-paper).
It takes the line values of both builds from Main.f, patches the ORIGINAL snapshot again and compares every number with the file under test: nothing but the lines may differ.
usage: check_snapline.py --orig <unpatched .snp> --snp <patched .snp> --old-case <case dir> --new-case <case dir, same parts, new line values> [--report <file.json>]     exit 0 = OK"""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
ap = argparse.ArgumentParser(); [ap.add_argument(x, required=True) for x in ("--orig", "--snp", "--old-case", "--new-case")]; ap.add_argument("--report"); a = ap.parse_args(); TOL = 2e-5    # Main.f holds six digits
H = os.path.dirname(os.path.abspath(__file__)); mf = lambda c: os.path.join(c, "v2.gf81_x86", "Main.f")
def pis(f):
    P = {}
    for b in re.split(r"\n! \d+:\[", re.sub(r"&\s*\n\s*&", "", open(f, encoding="latin1").read())):
        m = re.match(r"pi_section\][^']*'([^']+)'", b); c = re.search(r"PI3_SECTION_CFG\(([^)]*?)RVD1_1", b)
        if m and c: v = [float(z) for z in c.group(1).replace(" ", "").strip(",").split(",")]; P[m.group(1)] = (v[7], v[8], v[10], v[11])
    return P
A, B = pis(mf(a.old_case)), pis(mf(a.new_case)); sc = {}
if not A or set(A) != set(B): sys.exit("REFUSED: the two builds do not have the same lines")
for n in A:
    q = [y / x for x, y in zip(A[n], B[n]) if x]
    if max(q) - min(q) > TOL: sys.exit(f"REFUSED: {n}: R and L are not scaled by one factor {q}")
    if abs(q[1] - 1) > 1e-6: sc[n] = q[1]
d = tempfile.mkdtemp(); t = os.path.join(d, "t.snp")
r = subprocess.run([sys.executable, os.path.join(H, "patch_snapline.py"), "--snp", a.orig, "--mainf", mf(a.old_case), "--out", t, "--scale", ",".join(f"{k}={v:.12g}" for k, v in sc.items())], capture_output=True, text=True)
if r.returncode: sys.exit("REFUSED: " + (r.stdout + r.stderr)[-300:])
X, Y, Z = (open(f, "rb").read().split(b"\r\n") for f in (t, a.snp, a.orig)); os.remove(t); os.rmdir(d); bad = []; ch = 0
if len(X) != len(Y): sys.exit(f"REFUSED: {len(Y)} rows, expected {len(X)}")
def num(s):
    try: return [float(z.replace("D", "E")) for z in s.decode("latin1").split()]
    except ValueError: return None
for i, (x, y) in enumerate(zip(X, Y)):
    if y != Z[i]: ch += 1
    if x == y: continue
    p, q = num(x), num(y)
    if x == Z[i] or p is None or q is None or len(p) != len(q) or any(abs(u - v) > TOL * max(abs(u), abs(v), 1e-9) for u, v in zip(p, q)): bad.append(i + 1)
gm = next(i for i, x in enumerate(Z) if b"Node conductances [GM]" in x)
if bad: sys.exit(f"REFUSED: {len(bad)} rows differ from the rebuilt file, first at row {bad[:5]}")
if not sc or not ch: sys.exit("REFUSED: no line differs")
print(f"CHECK OK: lines {sc}; {ch} rows changed, all equal to the rebuilt file (node conductances included, section starts at row {gm + 1})")
if a.report:
    json.dump(dict(tool="patch_snapline", sha256=hashlib.sha256(open(a.snp, "rb").read()).hexdigest(), old_case=a.old_case, new_case=a.new_case, orig=a.orig, orig_sha256=hashlib.sha256(open(a.orig, "rb").read()).hexdigest()), open(a.report, "w"), indent=1); print("report", a.report)
