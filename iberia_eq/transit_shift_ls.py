r"""What zone net injections would the Fig 2-4 corridor flows need? Linear DC least squares on the reduced network
(validated against the full OSM network by transit_fullnet.py: same transit within ~100-300 MW).

usage: python iberia_eq/transit_shift_ls.py [--net cal_s29/base_vk3_net.p] [--xfit corridor_x_fit_open.csv] [--valara 0|416]
                                            [--mode area|free] [--reg 0.02]

Starts from the AC state's zone net injections (as transit_fullnet.py). Unknowns: zone net-injection shifts d.
  mode area: zero-sum inside each Fig 2-41 area of pp_v2 (DGRP: SW = WAN GRA SCE BAD CAC MAD; E = VAL SE CAT; N = CYL NW N ARA),
             PT-N / PT-S fixed -> area totals and borders unchanged (the S29 rule);
  mode free: zero-sum over Spain only (borders fixed), areas may change.
Targets (DC, MW): CAC->MAD 3227, BAD->CAC 1850, GRA->SE 791, CAC->CYL 1200, VAL->ARA (--valara), weight 1 each; ridge
--reg (MW of flow error per MW of shift) keeps the shift small. Prints the shifts, flows before/after and the area changes.
"""
import argparse, csv, os, collections, warnings
import numpy as np, pandapower as pp
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--net", default=os.path.join("cal_s29", "base_vk3_net.p")); ap.add_argument("--xfit", default="corridor_x_fit_open.csv")
ap.add_argument("--valara", type=float, default=0.0); ap.add_argument("--mode", default="area", choices=["area", "free"])
ap.add_argument("--reg", type=float, default=0.02)
a = ap.parse_args()
net = pp.from_pickle(os.path.join(HERE, a.net)); pp.runpp(net)
BN = dict(zip(net.bus.index, net.bus.name)); EXT = {"FR", "MA", "MA-B", "Morocco term"}
MAP = {"BAD-TS": "BAD", "WAN-TS": "WAN", "GRA-TS": "GRA", "PS-CYL": "CYL", "PS-ARA": "ARA", "PS-PT": "PT-N"}
AC = collections.defaultdict(float)
for i, l in net.line.iterrows():
    fa, fb = BN[l.from_bus], BN[l.to_bus]
    if fa in EXT or fb in EXT: continue
    za, zb = MAP.get(fa, fa), MAP.get(fb, fb)
    if za == zb: continue
    m = (net.res_line.p_from_mw[i] - net.res_line.p_to_mw[i]) / 2; AC[(za, zb)] += m; AC[(zb, za)] -= m
XF = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(os.path.join(HERE, a.xfit), encoding="utf-8"))}
Z = sorted({z for p in XF for z in p}); zi = {z: k for k, z in enumerate(Z)}; nz = len(Z)
P0 = np.array([sum(v for (p, q), v in AC.items() if p == z) for z in Z])
Br = np.zeros((nz, nz))
for (p, q), x in XF.items():
    i, j = zi[p], zi[q]; Br[i, i] += 1 / x; Br[j, j] += 1 / x; Br[i, j] -= 1 / x; Br[j, i] -= 1 / x
Bi = np.zeros((nz, nz)); Bi[1:, 1:] = np.linalg.inv(Br[1:, 1:])
def fl(P, za, zb):
    th = Bi @ P; k = tuple(sorted((za, zb))); return (th[zi[za]] - th[zi[zb]]) / XF[k]
T = [("CAC", "MAD", 3227), ("BAD", "CAC", 1850), ("GRA", "SE", 791), ("CAC", "CYL", 1200), ("VAL", "ARA", a.valara)]
H = np.array([[fl(np.eye(nz)[k], za, zb) for k in range(nz)] for za, zb, _ in T])
f0 = np.array([fl(P0, za, zb) for za, zb, _ in T]); t = np.array([x for *_, x in T])
DGRP = [["WAN", "GRA", "SCE", "BAD", "CAC", "MAD"], ["VAL", "SE", "CAT"], ["CYL", "NW", "N", "ARA"]]
groups = DGRP if a.mode == "area" else [sum(DGRP, [])]
D = []                                                    # basis of zero-sum shifts: +1 at z, -1 at the group's last zone
for g in groups:
    for z in g[:-1]: v = np.zeros(nz); v[zi[z]] = 1; v[zi[g[-1]]] = -1; D.append(v)
D = np.array(D).T
A = np.vstack([H @ D, a.reg * np.eye(D.shape[1])]); b = np.concatenate([t - f0, np.zeros(D.shape[1])])
c = np.linalg.lstsq(A, b, rcond=None)[0]; d = D @ c; P1 = P0 + d
print(f"mode {a.mode}, VAL->ARA target {a.valara:.0f}, reg {a.reg}")
print(f"{'corridor':10s} {'target':>7s} {'base DC':>8s} {'shifted':>8s}")
for (za, zb, tt), x0 in zip(T, f0): print(f"{za}->{zb:6s} {tt:7.0f} {x0:8.0f} {fl(P1, za, zb):8.0f}")
print("zone shifts (MW, + = more net injection): " + "  ".join(f"{z} {d[zi[z]]:+.0f}" for z in Z if abs(d[zi[z]]) > 0.5))
print(f"sum |shift| / 2 = {np.abs(d).sum() / 2:.0f} MW; area net changes: " + "  ".join(
    f"{n} {sum(d[zi[z]] for z in g):+.0f}" for n, g in zip(("SW", "E", "N"), DGRP)))
print("other corridors (base -> shifted): " + "  ".join(f"{p}->{q} {fl(P0, p, q):.0f}->{fl(P1, p, q):.0f}" for p, q in XF
                                                         if (p, q) not in {(x, y) for x, y, _ in T} and (q, p) not in {(x, y) for x, y, _ in T}))
