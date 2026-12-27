"""Transfer reactances between places: full OSM 400 kV network against the reduced model (France swing study, RUNLOG sec 37).
usage: PYTHONUTF8=1 python iberia_eq/pscad/network_x_check.py [--fit corridor_x_fit_open_cs_grats.csv] [--net PICKLE]
DC, series reactance only, 0.253 ohm/km per circuit ([EXT-3]). 400 kV only: the real network also has 220 kV in parallel, so the
full-network values are upper limits. Zone value = mean over the zone's substations (as in reduce_fullnet.py): it contains the
spreading reactance inside the zone, which a hub-to-hub line of the model does not separate. Read-only.
"""
import argparse, csv, itertools, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--fit", default="corridor_x_fit_open_cs_grats.csv"); ap.add_argument("--basque", default="Itxaso", help="substation used for the Basque border end"); a = ap.parse_args()
OPEN = [("Pierola", "Sentmenat"), ("Cofrentes", "Muela"), ("Fuendetodos", "Mezquita"), ("Mezquita", "Morella")]
L = list(csv.DictReader(open(os.path.join(IEQ, "lines_full_v2.csv"), encoding="utf-8")))
nm, zone, adj, E = {}, {}, {}, []
for r in L:
    if "FR" in (r["zone_a"], r["zone_b"]) or r["a"] == r["b"]: continue
    if any((p in r["name_a"] and q in r["name_b"]) or (q in r["name_a"] and p in r["name_b"]) for p, q in OPEN): continue
    for e in "ab":
        z = r[f"zone_{e}"]
        if z == "PT": z = "PT-N" if float(r[f"lat_{e}"]) >= 39.9 else "PT-S"
        nm[r[e]] = r[f"name_{e}"]; zone[r[e]] = z; adj.setdefault(r[e], set())
    adj[r["a"]].add(r["b"]); adj[r["b"]].add(r["a"]); E.append((r["a"], r["b"], 0.253 * float(r["km"]) / max(int(r["circuits"]), 1)))
best = set()                                                            # main connected component
for s in adj:
    if s in best: continue
    seen, st = {s}, [s]
    while st:
        for v in adj[st.pop()]:
            if v not in seen: seen.add(v); st.append(v)
    if len(seen) > len(best): best = seen
ns = sorted(best); ix = {n: i for i, n in enumerate(ns)}
def pinvB(n, edges):
    B = np.zeros((n, n))
    for i, j, x in edges: B[i, i] += 1 / x; B[j, j] += 1 / x; B[i, j] -= 1 / x; B[j, i] -= 1 / x
    return np.linalg.pinv(B)
Z = pinvB(len(ns), [(ix[u], ix[v], x) for u, v, x in E if u in ix])
def pt(s): h = [n for n in ns if s.lower() in nm[n].lower()]; return h[0] if h else None
def X(p, q): return Z[p, p] + Z[q, q] - 2 * Z[p, q]
P = {"VIC (border CAT)": "Subestació de Vic", "HER (border N)": a.basque, "VAND (CAT-S)": "Vandell", "RUBI": "Rub", "ALM (CAC)": "Almaraz",
     "DRO (Seville)": "Don Rodrigo", "GUILL": "Guillena", "TRI (MAD)": "Trillo", "SSR (MAD)": "San Sebasti", "FUEN (ARA)": "Fuendetodos"}
P = {k: pt(v) for k, v in P.items()}; print("substations:", {k: nm.get(v) for k, v in P.items()})
K = [k for k in P if P[k]]
M = {}                                                                  # reduced model
rows = [r for r in csv.DictReader(open(os.path.join(IEQ, a.fit), encoding="utf-8"))]
zz = sorted({r[c] for r in rows for c in ("zone_a", "zone_b")}); zi = {z: i for i, z in enumerate(zz)}
Zm = pinvB(len(zz), [(zi[r["zone_a"]], zi[r["zone_b"]], float(r["x_fit_ohm"])) for r in rows])
def Xm(p, q): i, j = zi[p], zi[q]; return Zm[i, i] + Zm[j, j] - 2 * Zm[i, j]
print("\nfull network, place to place (ohm), 400 kV only")
for p, q in itertools.combinations(K, 2):
    if p.startswith(("VIC", "HER", "VAND", "RUBI")): print(f"  {p:18s} {q:18s} {X(ix[P[p]], ix[P[q]]):6.1f}")
print("\nmodel, hub to hub (ohm)")
for p, q in (("CAT", "CAT-S"), ("CAT", "ARA"), ("CAT", "MAD"), ("CAT", "CAC"), ("CAT", "WAN"), ("CAT", "N"), ("CAT-S", "ARA"), ("CAT-S", "MAD"), ("CAT-S", "CAC"),
             ("CAT-S", "WAN"), ("N", "MAD"), ("N", "CAC"), ("N", "WAN"), ("N", "ARA")):
    print(f"  {p:6s} {q:6s} {Xm(p, q):6.1f}")
print("\nspread inside each zone: mean reactance from a substation to the zone's average point (ohm)")
for z in sorted({zone[n] for n in ns}):
    k = [ix[n] for n in ns if zone[n] == z]; w = np.zeros(len(ns)); w[k] = 1 / len(k)
    print(f"  {z:5s} n={len(k):3d}  {np.mean([(np.eye(len(ns))[i] - w) @ Z @ (np.eye(len(ns))[i] - w) for i in k]):5.1f}")
# both border points joined through the parallel France ties: the reactance seen from the French hub
def border(Zx, i, j, xi, xj, tgt):
    n = len(Zx); e = lambda q: np.eye(n)[q]
    B = np.linalg.pinv(Zx); B2 = np.zeros((n + 1, n + 1)); B2[:n, :n] = B
    for q, x in ((i, xi), (j, xj)): B2[q, q] += 1 / x; B2[n, n] += 1 / x; B2[q, n] -= 1 / x; B2[n, q] -= 1 / x
    Z2 = np.linalg.pinv(B2); return Z2[n, n] + Z2[tgt, tgt] - 2 * Z2[n, tgt]
print("\nfrom the French hub (Vic tie 23.3 ohm = 92 km, Basque tie 6.5 ohm) to:")
for k in ("ALM (CAC)", "TRI (MAD)", "SSR (MAD)", "DRO (Seville)", "VAND (CAT-S)", "FUEN (ARA)"):
    if P.get(k): print(f"  real  {k:16s} {border(Z, ix[P['VIC (border CAT)']], ix[P['HER (border N)']], 23.3, 6.5, ix[P[k]]):6.1f}")
for xi, xj, t in ((30.4, 33.3, "best run ties x1"), (15.2, 16.65, "best run ties x0.5"), (23.3, 6.5, "real tie lengths")):
    print("  model", t, {z: round(float(border(Zm, zi["CAT"], zi["N"], xi, xj, zi[z])), 1) for z in ("CAC", "MAD", "WAN", "CAT-S", "ARA")})
