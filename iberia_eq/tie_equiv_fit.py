r"""Physical tie / northern equivalents from the full 400 kV network (RUNLOG S34c sec 115, claude-main).

The reduction (reduce_fullnet.py) fits the corridors to zone PTDFs; the France ties come from pp_v2's hub-to-hub length
(1.2 x centroid km), not from the network. The offline dip optimizers (sec 110-113) found CAT-FR x2.5 / FR-N x1.75 / N-NW x0.5 /
CAT-CAT_S x0.3 needed for the slip dip. This script checks that against physics:
 full  = lines_full_v2.csv (X 0.253 ohm/km / circuits, as reduce_fullnet), CAT-S west of 1.5 E, PT split at 39.9 N, plus ONE French
         node joined to the Spanish border substations by the physical tie lines in the same file (Vic-Baixas, Itxaso-Argia);
 reduced = pp_v2 net (cal_grats/base_grats_net.p), DC, 400 kV hubs only.
For every Spanish zone z: transfer reactance X(z -> FR) (zone injection spread equally over its substations). Then the tie
equivalents (CAT-FR, FR-N) and optionally CAT-CAT_S / N-NW are fitted so the reduced X(z -> FR) match the full ones (log LSQ).
Prints full vs reduced per zone and the fitted scales vs the optimizer's.
"""
import csv, os, numpy as np, pandapower as pp
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); X_KM = 0.253
L = list(csv.DictReader(open(os.path.join(HERE, "lines_full_v2.csv"), encoding="utf-8")))
zone = {}
def zof(r, e):
    z = r[f"zone_{e}"]
    if z == "PT": z = "PT-N" if float(r[f"lat_{e}"]) >= 39.9 else "PT-S"
    if z == "CAT" and float(r[f"lon_{e}"]) < 1.5: z = "CAT-S"
    return z
edges = []
for r in L:
    za, zb = zof(r, "a"), zof(r, "b"); a, b = r["a"], r["b"]
    if a == b: continue
    if za == "FR": a = "FRNODE"
    if zb == "FR": b = "FRNODE"
    zone[a] = za if a != "FRNODE" else "FR"; zone[b] = zb if b != "FRNODE" else "FR"
    edges.append((a, b, X_KM * float(r["km"]) / max(int(r["circuits"]), 1)))
nodes = sorted(zone); ix = {n: i for i, n in enumerate(nodes)}; N = len(nodes)
B = np.zeros((N, N))
for a, b, x in edges: i, j = ix[a], ix[b]; B[i, i] += 1 / x; B[j, j] += 1 / x; B[i, j] -= 1 / x; B[j, i] -= 1 / x
# main connected component that holds FRNODE
import scipy.sparse.csgraph as cg
_, lab = cg.connected_components(np.abs(B) > 0); keep = np.where(lab == lab[ix["FRNODE"]])[0]
B = B[np.ix_(keep, keep)]; nodes = [nodes[k] for k in keep]; ix = {n: i for i, n in enumerate(nodes)}
g = ix["FRNODE"]; idx = [i for i in range(len(nodes)) if i != g]; Z = np.zeros_like(B); Z[np.ix_(idx, idx)] = np.linalg.inv(B[np.ix_(idx, idx)])
def xfull(z):                                                    # zone z (equal spread) -> FR node (grounded)
    w = np.zeros(len(nodes)); m = [i for i, n in enumerate(nodes) if zone[n] == z]
    if not m: return np.nan
    w[m] = 1 / len(m); return float(w @ Z @ w)
net = pp.from_pickle(os.path.join(HERE, "cal_grats", "base_grats_net.p")); NB = dict(zip(net.bus.index, net.bus.name))
HUB = {i: n for i, n in NB.items() if net.bus.vn_kv[i] > 300 and not n.endswith("term") and "Morocco" not in n}
LN = [(NB[r.from_bus], NB[r.to_bus], r.x_ohm_per_km * r.length_km / max(r.parallel, 1), r["name"]) for _, r in net.line.iterrows()
      if r.from_bus in HUB and r.to_bus in HUB]
RB = sorted({a for a, *_ in LN} | {b for _, b, *_ in LN}); rix = {n: i for i, n in enumerate(RB)}
def xred(scale):
    Bm = np.zeros((len(RB),) * 2)
    for a, b, x, nm in LN:
        x = x * scale.get(nm, 1.0); i, j = rix[a], rix[b]; Bm[i, i] += 1 / x; Bm[j, j] += 1 / x; Bm[i, j] -= 1 / x; Bm[j, i] -= 1 / x
    gr = rix["FR"]; ii = [i for i in range(len(RB)) if i != gr]; Zr = np.zeros_like(Bm); Zr[np.ix_(ii, ii)] = np.linalg.inv(Bm[np.ix_(ii, ii)])
    return {z: float(Zr[rix[z], rix[z]]) for z in RB if z != "FR"}
ZS = [z for z in ("CAT", "CAT-S", "N", "ARA", "NW", "CYL", "MAD", "VAL", "CAC", "BAD", "WAN", "GRA", "SCE", "SE") if z in RB]
xf = {z: xfull(z) for z in ZS}; x0 = xred({})
OPT = {"CAT-FR": 2.5, "FR-N": 1.75, "N-NW": 0.5, "CAT-CAT-S": 0.3}
xo = xred(OPT)
def fit(keys):
    f = lambda p: [np.log(xred(dict(zip(keys, np.exp(p))))[z] / xf[z]) for z in ZS if np.isfinite(xf[z])]
    s = least_squares(f, np.zeros(len(keys))); return dict(zip(keys, np.exp(s.x))), np.sqrt(np.mean(np.square(s.fun)))
f2, e2 = fit(["CAT-FR", "FR-N"]); f4, e4 = fit(["CAT-FR", "FR-N", "N-NW", "CAT-CAT-S"])
print("zone    full  reduced  optimizer  fit2   (X zone -> FR, ohm)"); x2 = xred(f2)
for z in ZS: print(f"{z:6s} {xf[z]:6.1f} {x0[z]:7.1f} {xo[z]:9.1f} {x2[z]:6.1f}")
print("line names in the reduced net:", sorted({nm for *_, nm in LN if 'FR' in nm or 'CAT' in nm or 'NW' in nm}))
print(f"fit ties only     : { {k: round(v, 2) for k, v in f2.items()} }  rms log err {e2:.3f}")
print(f"fit ties + N-NW + CAT-CAT_S: { {k: round(v, 2) for k, v in f4.items()} }  rms log err {e4:.3f}")
print(f"optimizer scales: {OPT}; unscaled rms log err {np.sqrt(np.mean([np.log(x0[z] / xf[z]) ** 2 for z in ZS])):.3f}, optimizer {np.sqrt(np.mean([np.log(xo[z] / xf[z]) ** 2 for z in ZS])):.3f}")
