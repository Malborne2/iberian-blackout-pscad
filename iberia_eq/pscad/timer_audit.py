"""List what still acts on a clock in a built stage-C case (paper 2026-12-31, run E): the timed unnamed losses, the relays'
forced times, the units' scheduled trips and every time compare left in Main.f. usage: python timer_audit.py <case dir> (t0 = 12)"""
import re, sys, collections
d = sys.argv[1]; P = open(d + "/v2.pscx", encoding="utf-8", errors="ignore").read()
F = re.sub(r"\n\s{5}&", "", open(d + "/v2.gf81_x86/Main.f", errors="ignore").read()); L = [l.strip() for l in F.split("\n") if l.strip() and l.strip()[0] != "!"]
gain = {int(j): float(g) for g, j in re.findall(r"UNw(\d+)\s*=", "") } or {int(m.group(1)): float(m.group(2)) for l in L for m in [re.match(r"UNw(\d+) = (\S+) \* UN\d+$", l)] if m}
flag, at = {}, collections.OrderedDict()
for i, l in enumerate(L):
    m = re.match(r"CALL EMTDC_X2COMP\([^,]+,[^,]+,([\d.]+),TR,", l)
    if m: at.setdefault(float(m.group(1)), []).append(L[i + 1].split("=")[0].strip())
tot = 0.0
print("timed unnamed Table 3-1 losses with a non-zero gain (MW = -gain x 12943):")
for t, names in sorted(at.items()):
    for n in names:
        m = re.match(r"UN(\d+)$", n)
        if m and gain.get(int(m.group(1)), 0): mw = -gain[int(m.group(1))] * 12943; tot += mw; print(f"  {n:>5} r {t - 12:7.3f}  {mw:6.0f} MW")
print(f"  total {tot:.0f} MW")
print("other time compares (output, r):", ", ".join(f"{n} {t - 12:.3f}" for t, ns in sorted(at.items()) for n in ns if not re.match(r"UN\d+$", n)))
print("relay forced times below 1e5 s:", [v for v in re.findall(r'name="Tforce" value="([^"]*)"', P) if float(v) < 1e5] or "none")
print("unit scheduled trips below 1e5 s:", [v for v in re.findall(r'name="Ttrip" value="([^"]*)"', P) if float(v) < 1e5] or "none")
