r"""Which quantities move with Carmona over r 55-70 (RUNLOG sec 152, agent claude-paper): zone voltages, clock-driven inputs, machine P / Q / speed, renewable P / Q and tie flows of a stage B2 record.
usage: python dip2_trace.py <run> <build>
Columns: change from r 56.8 (0.2 s means). Last column: correlation with Carmona over r 59.5-66, straight line removed from both."""
import os, re, sys, numpy as np
from legacy_out import load
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rms")); import carmona_ref as CR
run, build = sys.argv[1:3]; T = [56.8, 57.6, 58.3, 59, 60.0, 60.5, 61.1, 61.6, 62.5, 63.5, 64.5, 66]
W = os.environ["PSCAD_WORK"]; t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t) - 12
bf = os.path.join(W, build, "v2.gf81_x86"); m = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
def inst(d):
    o = list(dict.fromkeys(re.findall(r"Path=\"Main.0..(%s.\d+.):" % d, m))); a = [[z.strip() for z in v.split(",")] for v in re.findall(r"CALL %sDyn.(.*?).\s*\n" % d, f, flags=re.S)]
    return list(zip(o, a))
SB = {}
for u in re.findall(r'<User [^>]*?defn="v2:SyncUnit".*?</User>', open(os.path.join(W, build, "v2.pscx"), encoding="utf-8", errors="ignore").read(), re.S):
    q = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); SB[f"{float(q['P0']):g}"] = float(q["Sbase"])
g = np.arange(56.4, 70, .05); dt = float(np.median(np.diff(r))); n = max(1, int(.2 / dt)); ker = np.ones(n) / n
S = lambda x: np.interp(g, r, np.convolve(np.asarray(x)[:len(r)], ker, "same")); A = lambda y: np.interp(T, g, y); mag = lambda k: np.sqrt(sum(np.asarray(c[f"{k}[{j}]"]) ** 2 for j in (1, 2, 3)))
car = S(mag("V_CAR")); w = (g > 59.5) & (g < 66); det = lambda y: y[w] - np.polyval(np.polyfit(g[w], y[w], 1), g[w])
def row(nm, y, fmt="{:+8.0f}"):
    a = det(y); b = det(car); k = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)); return f"{nm[:20]:20s} " + " ".join(fmt.format(x) for x in A(y) - A(y)[0]) + f"   {k:+.2f}"
print(f"{'r':20s} " + " ".join(f"{x:8.1f}" for x in T)); x = np.interp(T, *[np.asarray(v) for v in CR.fig18()]); print(f"{'report Fig 1-8':20s} " + " ".join(f"{v:+8.1f}" for v in x - x[0]), f"  start {x[0]:.1f}")
print(row("Carmona kV", car, "{:+8.1f}"), f" start {A(car)[0]:.1f}")
print("-- zone voltages [kV]")
for z in ("SE", "GRA", "SCE", "MAD", "BAD", "CAC", "VAL", "WAN", "CYL", "NW", "N", "ARA", "CAT", "FR", "PT_N", "PT_S", "MA"):
    if f"V_{z}[1]" in c: print(row(z, S(mag("V_" + z)), "{:+8.1f}"))
print("-- clock-driven and control inputs (absolute)")
for k in ("DR1", "DR2", "DRS", "DS1", "DS2", "RF_S", "RF_N", "MHV", "M_ES", "M_PT", "PVF_MAD", "PVr_MAD", "BRKMA"):
    if k in c: y = np.interp(T, r, np.asarray(c[k])[:len(r)]); print(f"{k:20s} " + " ".join(f"{v:8.4f}" for v in y))
P = {}; Q = {}; F = {}
for i, a in inst("SyncUnit"):
    p = next((f"{float(z):g}" for z in a if re.fullmatch(r"-?[\d.]+(E[+-]?\d+)?", z) and f"{float(z):g}" in SB), None)
    if p and i + ":POUT" in c: P["S " + p] = S(c[i + ":POUT"]) * SB[p]; Q["S " + p] = S(c[i + ":QOUT"]) * SB[p]; F["S " + p] = S(c[i + ":Wspd"]) / 2 / np.pi * 1000
for i, a in inst("RES_Plant"):
    k = [np.asarray(c[i + ":" + q]) for q in ("VD", "VQ", "ID", "IQ")]; sb = float(a[3]); P["R " + a[2][2:]] = S(k[0] * k[2] + k[1] * k[3]) * sb; Q["R " + a[2][2:]] = S(k[1] * k[2] - k[0] * k[3]) * sb
for i, a in inst("PumpUnit"):
    if i + ":POUT" in c: P["U " + i] = S(c[i + ":POUT"])
for ttl, D, u in (("active power [MW]", P, 14), ("reactive power [Mvar]", Q, 8), ("machine frequency [mHz]", F, 30)):
    print("--", ttl)
    for k, y in sorted(D.items(), key=lambda z: -np.abs(A(z[1]) - A(z[1])[0]).max())[:u]: print(row(k, y))
print("sum renewable P  " + row("", sum(v for k, v in P.items() if k[0] == "R"))[13:]); print("-- ties"); print(row("export AC PFR", S(c["PFR"]))); print(row("QFR", S(c["QFR"])))
