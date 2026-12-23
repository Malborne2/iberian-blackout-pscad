r"""Where the change of the French exchange comes from before the cascade: active power of every SyncUnit and RES plant and the AC ties, change since the first time (RUNLOG S34 sec 223).
usage: python iberia_eq\pscad\p_balance.py <B1> <B2> <C>   (env PSCAD_RUNS, PSCAD_WORK). SyncUnit P = POUT x Sbase, RES P = (VD ID + VQ IQ) x Sbase; 1 s means (0.2 s in stage C). Residual = load + losses + embedded PV."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
runs = sys.argv[1:4]; T = [[2, 10, 20, 30, 40, 50, 54], [56.5, 60, 65, 70, 75], [76.2, 76.8, 77.4, 78, 78.5, 79, 79.4]]; R = {}
if os.environ.get("PB_T2"): T[1] = [float(x) for x in os.environ["PB_T2"].split(",")]; W = os.environ["PSCAD_WORK"]  # PB_T2: finer B2 times (S36)
def maps(bf):
    m = open(os.path.join(bf, "v2.gf81_x86", "v2.map"), encoding="latin-1").read(); f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "v2.gf81_x86", "Main.f"), encoding="latin-1").read()); out = {}
    for d in ("SyncUnit", "RES_Plant"):
        o = list(dict.fromkeys(re.findall(r'Path="Main.0..(%s.\d+.):' % d, m))); A = [[z.strip() for z in v.split(",")] for v in re.findall(r"CALL %sDyn.(.*?).\s*\n" % d, f, flags=re.S)]; out[d] = list(zip(o, A))
    return out
for run, TT in zip(runs, T):
    bf = next(p for p in (os.path.join(W, run[:-1]), os.path.join(W, run[:-2])) if os.path.exists(os.path.join(p, "v2.gf81_x86", "v2.map"))); M = maps(bf); t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; h = .1 if TT[0] > 76 else float(os.environ.get("PB_H2", .5))
    x = open(os.path.join(bf, "v2.pscx"), encoding="utf-8", errors="ignore").read(); SB = {}
    for u in re.findall(r'<User [^>]*?defn="v2:SyncUnit".*?</User>', x, re.S): q = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); SB[f"{float(q['P0']):g}"] = float(q["Sbase"])
    w = lambda y, a: float(np.mean(y[np.abs(r - a) < h])); n = {}
    for i, a in M["SyncUnit"]:
        p = next((f"{float(z):g}" for z in a if re.fullmatch(r"-?[\d.]+(E[+-]?\d+)?", z) and f"{float(z):g}" in SB), None)
        if p is None: continue
        n[p] = n.get(p, 0) + 1; R.setdefault(f"U {p}" + (f" b" if n[p] > 1 else ""), []).extend(w(c[i + ":POUT"], g) * SB[p] for g in TT)
    for i, a in M["RES_Plant"]: s = (c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * float(a[3]); R.setdefault(a[2][2:], []).extend(w(s, g) for g in TT)
    R.setdefault("PFR", []).extend(w(c["PFR"], g) for g in TT); R.setdefault("f mean", []).extend(w(np.mean([c[i + ":Wspd"] for i, _ in M["SyncUnit"]], axis=0), g) / 2 / np.pi for g in TT)
G = sum(T, []); print(f"{'r':18s}{'start':>8s}" + "".join(f"{g:7.1f}" for g in G))
sr = np.zeros(len(G)); su = np.zeros(len(G))
for k, v in R.items():
    v = np.array(v); d = v - v[0]
    if k.startswith("U "): su += d
    elif k not in ("PFR", "f mean"): sr += d
    if np.abs(d).max() > 25 or k == "f mean": print(f"{k:18s}{v[0]:8.1f}" + "".join(f"{y:7.2f}" if k == "f mean" else f"{y:7.0f}" for y in (v if k == "f mean" else d)))
print(f"{'sum units':26s}" + "".join(f"{y:7.0f}" for y in su)); print(f"{'sum RES':26s}" + "".join(f"{y:7.0f}" for y in sr)); d = np.array(R["PFR"]) - R["PFR"][0]; print(f"{'residual demand':26s}" + "".join(f"{y:7.0f}" for y in su + sr - d))
