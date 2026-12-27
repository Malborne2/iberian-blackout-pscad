"""Independent audit: every trigger that depends on time only, per built case (.pscx): label, time (r = t - 12 s), what it does.
usage: python iberia_eq/audit/timers.py <case folder> [...]"""
import sys, re, os
for case in sys.argv[1:]:
    s = open(os.path.join(case, "v2.gf81_x86", "Main.f"), encoding="latin-1").read(); s = re.sub(r"&\s*\n\s*&", "", s); s = s[s.index("SUBROUTINE MainDyn()"):s.index("SUBROUTINE MainOut()")]
    print("==", os.path.basename(case)); L = [l.strip() for l in s.split("\n") if l.strip() and not l.strip().startswith("!")]
    un = {}; g = dict(re.findall(r"(\w+) = (-?[\d.E+-]+) \* (UN\d+|HVB|PTDGs)\b", s) and [(m[2], (m[0], float(m[1]))) for m in re.findall(r"(\w+) = (-?[\d.E+-]+) \* (UN\d+|HVB|PTDGs)\b", s)])
    for i, l in enumerate(L):
        m = re.match(r"CALL EMTDC_X2COMP\(0,0,([\d.E+]+),TR,", l)
        if m and float(m[1]) < 500 and float(m[1]) > 12:
            n = next(re.match(r"(\w+) =", x)[1] for x in L[i + 1:i + 3] if "RVD2_1(1)" in x and re.match(r"(\w+) =", x))
            un[n] = (float(m[1]) - 12, g.get(n))
    u = [(t, w[1]) for n, (t, w) in un.items() if n.startswith("UN") and w and w[1]]; print(f"  south RES cut on the clock: {len(u)} steps, r {min(t for t, _ in u) if u else 0:.2f} to {max(t for t, _ in u) if u else 0:.2f}, sum {sum(x for _, x in u):+.4f} of RF_S")
    print("  other:", {n: v for n, v in un.items() if not n.startswith("UN")})
    for x in re.findall(r"CALL SyncUnitDyn\((.*?)\)\s*\n", s):
        v = [y.strip() for y in x.split(",")]
        if float(v[19]) < 1e5: print(f"  unit S {v[1]} P0 {v[6]}: mechanical power {float(v[20]) * float(v[1]):+.0f} MW at r {float(v[19]) - 12:.2f}")
    for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", s):
        v = [y.strip() for y in x.split(",")]
        if len(v) == 28 and float(v[-2]) < 5e5: print(f"  plant {v[2]} forced at r {float(v[-2]) - 12:.2f}")
