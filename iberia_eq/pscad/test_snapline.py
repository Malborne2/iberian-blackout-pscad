"""Test of patch_snapline.py on old runs (RUNLOG sec 57): patch the snapshot of run A to the line values of run B, then compare every line of the file with the snapshot PSCAD wrote for run B, per section.
usage: test_snapline.py <work root> <A> <A build> <B> <B build>      (snapshots v2_runs/<A>/<A>.snp and v2_runs/<B>/<B>.snp)"""
import sys, re, subprocess, os, collections, numpy as np
W, A, AB, B, BB = sys.argv[1:6]; H = os.path.dirname(os.path.abspath(__file__)); snp = lambda r: f"{W}/v2_runs/{r}/{r}.snp"; mf = lambda b: f"{W}/{b}/v2.gf81_x86/Main.f"; out = os.environ["TMP_SNP"] + f"/{A}_to_{B}.snp"
def lines(p):
    f = re.sub(r"&\s*\n\s*&", "", open(p, encoding="latin1").read()); r = {}
    for b in re.split(r"\n! \d+:\[", f):
        m = re.match(r"pi_section\][^']*'([^']+)'", b); c = re.search(r"PI3_SECTION_CFG\(([^)]*?)RVD1_1", b)
        if m and c: r[m.group(1)] = [float(z) for z in c.group(1).replace(" ", "").strip(",").split(",")]
    return r
a, b = lines(mf(AB)), lines(mf(BB)); sc = {k: b[k][8] / a[k][8] for k in a if k in b and abs(b[k][8] / a[k][8] - 1) > 1e-9}; rr = {k: b[k][7] / a[k][7] for k in sc}
print(f"{A} -> {B}: lines that differ", {k: round(v, 4) for k, v in sc.items()}, "| R factor differs:", [k for k in sc if abs(rr[k] - sc[k]) > 1e-4], "| only in one build:", set(a) ^ set(b))
r = subprocess.run([sys.executable, H + "/patch_snapline.py", "--snp", snp(A), "--mainf", mf(AB), "--out", out, "--scale", ",".join(f"{k}={v!r}" for k, v in sc.items())], capture_output=True, text=True); print(r.stdout.splitlines()[-2] if r.returncode == 0 else r.stdout[-400:] + r.stderr[-400:])
def sect(p):
    o = collections.OrderedDict(); k = "head"
    for x in open(p, encoding="latin1").read().split("\n"):
        if re.match(r"\s*!\s*\*{0,3}\s*[A-Z_]", x) and "=" not in x: k = re.sub(r"[:\s\d]+$", "", x.strip(" !*\r"))[:28]
        o.setdefault(k, []).append(x)
    return o
def num(x):
    try: return np.array([float(z.replace("D", "E")) for z in x.split()])
    except ValueError: return None
def cmp(p, q):
    P, Q = sect(p), sect(q); c = {}
    for k in P:
        if k not in Q or len(P[k]) != len(Q[k]): c[k] = "size differs"; continue
        d = n = 0
        for x, y in zip(P[k], Q[k]):
            u, v = num(x), num(y)
            if u is None or v is None or len(u) != len(v): continue
            n += len(u); d += int((abs(u - v) > 2e-5 * np.maximum(abs(v), 1e-12)).sum())
        c[k] = (d, n)
    return c
before, after = cmp(snp(A), snp(B)), cmp(out, snp(B))
for k in before: print(f"  {k:30s} differing values before {before[k]}  after {after[k]}") if before[k] != after[k] or any(z in k for z in ("GM", "GEQ", "BRANCH", "G2L")) else None
