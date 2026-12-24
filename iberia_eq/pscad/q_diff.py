r"""Reactive power and zone voltages of a variant minus its base, source by source (S36 sec 28): where does the variant's Carmona
gain come from?

usage: python iberia_eq\pscad\q_diff.py <base rec:build> <variant rec:build> [--at 58.3,60.5,61.5,62.5,63.5,64.5] [--top 14]
Q as q_balance.py (generated > 0; RES sign fixed in sec 28): SyncUnit QOUT x Sbase, RES -(VQ ID - VD IQ) x Sbase, PumpUnit QOUT,
France tie QFR. 0.2 s means before each time. Rows: zone 400 kV voltages (kV), then the --top Q sources by max |difference| (Mvar).
Units are matched by P0, RES plants by name; zone of each source in brackets (P0 table below, RES name suffix).
"""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ZONE = {"4033.4": "MA", "-795": "FR", "0": "CEE", "660": "CAC", "1045": "CAT", "1692": "CAT", "570": "N", "290": "CYL", "320": "GRA",
        "330": "VAL", "600": "PT"}                                     # V2_BUS_UNIT_LIST G1-G10 (embedded E units: zone not mapped)
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("var"); ap.add_argument("--at", default="58.3,60.5,61.5,62.5,63.5,64.5")
ap.add_argument("--top", type=int, default=14); A = ap.parse_args(); T = [float(x) for x in A.at.split(",")]
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def read(rb):
    rec, bld = rb.split(":"); bf = os.path.join(W, bld, "v2.gf81_x86")
    m = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    def inst(d):
        o = list(dict.fromkeys(re.findall(r'Path="Main.0..(%s.\d+.):' % d, m))); a = [[z.strip() for z in v.split(",")] for v in re.findall(r"CALL %sDyn.(.*?).\s*\n" % d, f, flags=re.S)]
        return list(zip(o, a))
    p = os.path.join(RUNS, rec); t, c = load(p if os.path.isdir(p) else rec, "v2"); r = np.asarray(t) - 12
    def mean(x, q): k = (r > q - 0.2) & (r <= q); return float(np.mean(np.asarray(x)[:len(r)][k]))
    SB = {}; x_ = open(os.path.join(W, bld, "v2.pscx"), encoding="utf-8", errors="ignore").read()
    for u in re.findall(r'<User [^>]*?defn="v2:SyncUnit".*?</User>', x_, re.S): q_ = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); SB[f"{float(q_['P0']):g}"] = float(q_["Sbase"])
    out = {}
    for i, a in inst("SyncUnit"):
        if i + ":QOUT" not in c: continue
        p0 = next((f"{float(z):g}" for z in a if re.fullmatch(r"-?[\d.]+(E[+-]?\d+)?", z) and f"{float(z):g}" in SB), None)
        if p0 is not None: out[f"Sync {p0} [{ZONE.get(p0, 'emb')}]"] = np.array([mean(c[i + ":QOUT"], q) for q in T]) * SB[p0]
    for i, a in inst("RES_Plant"):
        k = [i + ":" + q for q in ("VD", "VQ", "ID", "IQ")]
        if not all(x in c for x in k) or len(a) <= 3: continue
        q = -(np.asarray(c[k[1]]) * np.asarray(c[k[2]]) - np.asarray(c[k[0]]) * np.asarray(c[k[3]])) * float(a[3])
        out[f"RES {a[2][2:]}"] = np.array([mean(q, x) for x in T])
    if "QFR" in c: out["France tie QFR"] = np.array([mean(c["QFR"], q) for q in T])
    V = {b: np.array([mean(np.sqrt(sum(np.asarray(c[f"V_{b}[{j}]"]) ** 2 for j in (1, 2, 3))), q) for q in T])
         for b in sorted({k[2:k.index("[")] for k in c if k.startswith("V_") and k.endswith("[1]")}) if not b.startswith(("PS_", "Morocco"))}
    return out, V
B, VB = read(A.base); X, VX = read(A.var)
print(f"{A.var} minus {A.base}"); print(f"{'r':24s} " + " ".join(f"{q:7.1f}" for q in T))
print("zone voltage difference [kV]")
for b in VB:
    if b in VX: print(f"  V_{b:20s} " + " ".join(f"{v:+7.2f}" for v in VX[b] - VB[b]))
print("Q difference [Mvar, generated > 0]")
d = [(k, X[k] - B[k]) for k in B if k in X]; d.sort(key=lambda z: -np.max(np.abs(z[1])))
for k, v in d[:A.top]: print(f"  {k:22s} " + " ".join(f"{x:+7.0f}" for x in v))
print(f"  {'sum Sync':22s} " + " ".join(f"{x:+7.0f}" for x in sum(v for k, v in d if k.startswith("Sync"))))
print(f"  {'sum RES':22s} " + " ".join(f"{x:+7.0f}" for x in sum(v for k, v in d if k.startswith("RES"))))
