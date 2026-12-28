"""Changes line reactances INSIDE an EMTDC snapshot (RUNLOG sec 57, agent claude-paper). Experimental: use only after the PSCAD tests of sec 57 have passed.
usage: python iberia_eq/pscad/patch_snapline.py --snp <in.snp> --mainf <Main.f of the build that wrote it> --out <out.snp> --scale L8=1.26,L_CEW=0.9167   (--scale "" only checks)
Layout (PSCAD 5.1, text): "!*** TRANSFORMER DATA", one record per transformer in the order IXFMR+n of Main.f. A pi-section is a 3-winding record: branch numbers, three rows per phase
[history current, current, current], zeros, then per phase A(3) G(3) X(3) R(3) with X = 2L/h, G = inv(X + R), A = G (X - R).
R and L are scaled together (as patch_linex.py): A stays, G is divided by the factor, X and R are multiplied. The currents stay (no jump of the magnetic energy per ohm-law: a line current cannot jump);
history = A i + G v is rebuilt with the same line voltage v. The rows of branch numbers are the end nodes: the node conductances [GM] (sparse, order of the 0/1 sparsity rows; diagonal = Y, off-diagonal = -Y) change by the same amount. Each line is identified by its number in Main.f AND by its values: any mismatch stops the patch."""
import argparse, re, sys, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--snp", required=True); ap.add_argument("--mainf", required=True); ap.add_argument("--out"); ap.add_argument("--scale", default=""); a = ap.parse_args()
raw = open(a.snp, "rb").read(); eol = b"\r\n"; T = raw.split(eol); L = [x.decode("latin1") for x in T]
h = float(next(x for x in L if "TIME_STEP" in x).split("=")[1].replace("D", "E"))
f = re.sub(r"&\s*\n\s*&", "", open(a.mainf, encoding="latin1").read()); P = {}                                       # name -> (record number, R1, L1, R0, L0)
for b in re.split(r"\n! \d+:\[", f):
    m = re.match(r"pi_section\][^']*'([^']+)'", b); c = re.search(r"PI3_SECTION_CFG\(([^)]*?)RVD1_1", b); x = re.search(r"COUPLED_PI3_TF_CFG\(\(IXFMR \+ (\d+)\)", b)
    if m and c and x: v = [float(z) for z in c.group(1).replace(" ", "").strip(",").split(",")]; P[m.group(1)] = (int(x.group(1)), v[7], v[8], v[10], v[11])
s = next(i for i, x in enumerate(L) if "*** TRANSFORMER DATA" in x); e = next(i for i, x in enumerate(L) if "*** HARMONIC SOLUTION DATA" in x and i > s)
ints = lambda i: [int(z) for z in L[i].split()] if re.fullmatch(r"[\s\d-]+", L[i]) else []
I = []; i = s + 1
while i < e:                                                                                                        # header "windings type" followed by two rows of branch numbers, one per winding
    q = ints(i)
    if len(q) == 2 and q[0] in (2, 3) and len(ints(i + 1)) == q[0] == len(ints(i + 2)) and min(ints(i + 1)) > 0: I.append(i); i += 3
    else: i += 1
REC = [(i, j) for i, j in zip(I, I[1:] + [e])]
F = lambda i: np.array([float(z) for z in L[i].replace("D", "E").split()])
fmt = lambda v: "".join(f"{z:.16E}".rjust(24) for z in v)                                                             # list-directed reading: width is free
gm = next(i for i, x in enumerate(L) if "Node conductances [GM]" in x); B = [i for i in range(gm) if re.fullmatch(r"\s*[01]{100,}\s*", L[i])]; pos, c0 = {}, 0
for u, i in enumerate(B):
    for w, z in enumerate(L[i].strip()):
        if z == "1": pos[u + 1, w + 1] = gm + 1 + c0; c0 += 1
if L[gm + c0].split() == [] or not L[gm + c0 + 1].strip().startswith("!"): sys.exit("GM layout not as expected")
def addY(u, w, d): q = pos[u, w]; L[q] = fmt([F(q)[0] + (d if u == w else -d)])
sc = {k: float(v) for k, v in (z.split("=") for z in a.scale.split(",") if z)}; miss = set(sc) - set(P)
if miss: sys.exit(f"unknown lines {miss}")
n = 0; worst = 0.0
for name, (k, R1, L1, R0, L0) in sorted(P.items(), key=lambda t: t[1][0]):
    i, j = REC[k - 1]
    X = np.full((3, 3), (L0 - L1) / 3 * 2 / h) + np.eye(3) * L1 * 2 / h; R = np.full((3, 3), (R0 - R1) / 3) + np.eye(3) * R1; G = np.linalg.inv(X + R); A = G @ (X - R); q = next(t for t in range(i + 3, j) if len(F(t)) == 3 and abs(F(t)[0] - A[0, 0]) < 1e-3 and abs(F(t)[1]) < 1e-3)     # first of the 12 matrix rows
    x = np.array([F(q + 4 * p + 2) for p in range(3)]); r = np.array([F(q + 4 * p + 3) for p in range(3)]); g = np.array([F(q + 4 * p + 1) for p in range(3)]); aa = np.array([F(q + 4 * p) for p in range(3)])
    err = max(abs(x / X - 1).max(), abs(r / R - 1).max(), abs(g / G - 1).max(), abs(aa - A).max()); worst = max(worst, err)
    if err > 1e-4: sys.exit(f"{name}: record {k} does not match Main.f (deviation {err:.2e})")
    H = np.array([F(i + 3 + p) for p in range(3)]); n += 1
    if name in sc:
        z = sc[name]; c = H[1]; hn = aa @ c + (H[0] - aa @ c) / z
        print(f"{name}: record {k}, X {2 * np.pi * 50 * L1:.2f} -> {2 * np.pi * 50 * L1 * z:.2f} ohm; line voltage from the history {np.round(np.linalg.solve(g, H[0] - aa @ c), 2)} kV, |i| {abs(c).max():.3f} kA")
        L[i + 3] = fmt(hn)
        na, nb = ints(i + 1), ints(i + 2); D = g * (1 / z - 1)
        for p in range(3):
            for w in range(3): addY(na[p], na[w], D[p, w]); addY(nb[p], nb[w], D[p, w]); addY(na[p], nb[w], -D[p, w]); addY(nb[p], na[w], -D[p, w])
        for p in range(3): L[q + 4 * p + 1] = fmt(g[p] / z); L[q + 4 * p + 2] = fmt(x[p] * z); L[q + 4 * p + 3] = fmt(r[p] * z)
print(f"{n} pi-sections found, all match Main.f (largest deviation {worst:.1e}); {len(sc)} changed")
if a.out: open(a.out, "wb").write(eol.join(x.encode("latin1") for x in L)); print("written", a.out)
