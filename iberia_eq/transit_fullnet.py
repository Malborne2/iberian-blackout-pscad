r"""Where does the pre-event transit error come from: the full OSM 400 kV network itself, or its zonal reduction?
(RUNLOG S34c, follow-up of sec 63; agent claude-main / subagent.)

usage: python iberia_eq/transit_fullnet.py [--net cal_s29/base_vk3_net.p] [--xfit corridor_x_fit_open.csv]
                                           [--spread equal degree points points_load] [--extra-open mezq]

Reads a solved pp_v2 net (DUMP_NET) and compares the inter-zone flows of
  AC   the pp_v2 AC load flow itself (corridor flows, midpoint of the two line ends);
  RED  a DC load flow of the reduced 15-zone network (one bus per zone, corridor X from --xfit) with the zone net injections of
       the AC state (zone net = sum of midpoint flows on its Iberian corridors, so FR / MA ties act as zone loads);
  FULL a DC load flow of the full OSM network (same construction as reduce_fullnet.py --open: lines_full_v2.csv, 0.253 ohm/km
       per circuit, PT split at 39.9 N, France dropped, Pierola-Sentmenat removed) with the same zone totals spread over the
       zone's substations by one of the rules below; inter-zone flows summed per zone pair.
Spread rules (zone totals identical in all of them, so they are area-preserving by construction):
  equal        zone net injection in equal shares over the zone's substations (reduce_fullnet.py --weights equal)
  degree       ... by node degree (reduce_fullnet.py --weights degree)
  points       gross elements of the AC state; units / ties / plants with a known substation placed there, the rest
               (demand, RES, embedded, pumps, DSP) in equal shares:
                 G1 Almaraz II -> Almaraz [FR T3-1, EXT-5]; G2+G3 Catalan nuclear -> Asco 2/3 ('?' way/145302700, the node
                 linking Vandellos and Aragon) and Vandellos 1/3 by MWe [EXT-5, inf]; Granada plant 355 MW (RESTS) -> Hueneja
                 [SOURCES 17.2, inf] (only with --granada); Morocco export -> Puerto de la Cruz (WAN) [SOURCES 8b];
                 France: N tie -> Itxaso (Hernani hangs only on Argia), CAT tie -> Vic, HVDC 1,000 MW -> Vic [SOURCES 8b; inf for HVDC]
  points_load  as points, but demand only on substations that are not generator / promoter collector nodes (names with
               'Promotor', 'SET ', 'Renovable', 'Central', 'Peaker', 'Generaci', '?') [inf]
--extra-open mezq: also opens one circuit of Fuendetodos-Muniesa, Muniesa-Mezquita, Mezquita-Mudejar and Mudejar-Morella,
  the OSM chains that the Table 2-12 lines Fuendetodos-Mezquita / Mezquita-Morella most likely follow [inf] (sensitivity only).
Nothing is written except stdout.
"""
import argparse, csv, os, collections, warnings
import numpy as np, networkx as nx
import pandapower as pp
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--net", default=os.path.join("cal_s29", "base_vk3_net.p"))
ap.add_argument("--xfit", default="corridor_x_fit_open.csv")
ap.add_argument("--spread", nargs="*", default=["equal", "degree", "points", "points_load"])
ap.add_argument("--extra-open", default="", help="mezq: see docstring")
ap.add_argument("--granada", action="store_true", help="points: place the Granada plant at Hueneja (GRA)")
ap.add_argument("--dump", default=None, help="write the per-pair table as csv to this path (optional)")
a = ap.parse_args()
X_KM = 0.253
OPEN = [("Pierola", "Sentmenat"), ("Cofrentes", "Muela"), ("Fuendetodos", "Mezquita"), ("Mezquita", "Morella")]
EXTRA = {"mezq": [("Fuendetodos", "Muniesa"), ("Muniesa", "Mezquita"), ("Mezquita", "Mud"), ("Mud", "Morella")]}.get(a.extra_open, [])

# ---------------- full network (as reduce_fullnet.py --open) ----------------
L = list(csv.DictReader(open(os.path.join(HERE, "lines_full_v2.csv"), encoding="utf-8")))
zone, name = {}, {}
for r in L:
    for e in "ab":
        z = r[f"zone_{e}"]
        if z == "PT": z = "PT-N" if float(r[f"lat_{e}"]) >= 39.9 else "PT-S"
        zone[r[e]] = z; name[r[e]] = r[f"name_{e}"]
G = nx.MultiGraph(); extra_done = []
for r in L:
    if "FR" in (zone[r["a"]], zone[r["b"]]) or r["a"] == r["b"]: continue
    match = lambda p, q: (p in r["name_a"] and q in r["name_b"]) or (q in r["name_a"] and p in r["name_b"])
    if any(match(p, q) for p, q in OPEN): continue
    nc = max(int(r["circuits"]), 1)
    if any(match(p, q) for p, q in EXTRA) and nc >= 2:
        nc -= 1; extra_done.append(f"{r['name_a']}-{r['name_b']}")
    elif any(match(p, q) for p, q in EXTRA):
        extra_done.append(f"{r['name_a']}-{r['name_b']} (removed)"); continue
    G.add_edge(r["a"], r["b"], x=X_KM * float(r["km"]) / nc)
main = max(nx.connected_components(G), key=len); G = G.subgraph(main).copy()
nodes = sorted(G); ix = {n: i for i, n in enumerate(nodes)}; N = len(nodes)
E = [(ix[u], ix[v], d["x"]) for u, v, d in G.edges(data=True)]
Bm = np.zeros((N, N))
for i, j, x in E: Bm[i, i] += 1 / x; Bm[j, j] += 1 / x; Bm[i, j] -= 1 / x; Bm[j, i] -= 1 / x
Binv = np.linalg.inv(Bm[1:, 1:])
ZONES = sorted({zone[n] for n in nodes})
zsubs = {z: [n for n in nodes if zone[n] == z] for z in ZONES}
print(f"full network: {N} substations, {G.number_of_edges()} lines; extra open: {extra_done or 'none'}")


def full_flows(P):
    th = np.zeros(N); th[1:] = Binv @ P[1:]
    F = collections.defaultdict(float)
    for i, j, x in E:
        za, zb = zone[nodes[i]], zone[nodes[j]]
        if za == zb: continue
        f = (th[i] - th[j]) / x; F[(za, zb)] += f; F[(zb, za)] -= f
    return F


def find(sub, z=None):
    c = [n for n in nodes if sub in name[n] and (z is None or zone[n] == z)]
    if not c: raise SystemExit(f"substation {sub!r} not in the main component")
    return c[0]


# ---------------- AC state ----------------
net = pp.from_pickle(a.net if os.path.isabs(a.net) else os.path.join(HERE, a.net)); pp.runpp(net)
BN = dict(zip(net.bus.index, net.bus.name))
EXT = {"FR", "MA", "MA-B", "Morocco term"}
bz = {}
for b, nm in BN.items():
    if nm in EXT: continue
    bz[b] = {"BAD-TS": "BAD", "WAN-TS": "WAN", "GRA-TS": "GRA", "PS-CYL": "CYL", "PS-ARA": "ARA", "PS-PT": "PT-N"}.get(nm, nm)
for _, t in net.trafo.iterrows():
    if BN[t.lv_bus] not in EXT and BN[t.lv_bus] not in ZONES: bz[t.lv_bus] = bz.get(t.hv_bus, BN[t.hv_bus])
AC = collections.defaultdict(float); TIE = collections.defaultdict(float)
for i, l in net.line.iterrows():
    fa, fb = BN[l.from_bus], BN[l.to_bus]
    m = (net.res_line.p_from_mw[i] - net.res_line.p_to_mw[i]) / 2
    if fa in EXT or fb in EXT:                                   # tie to FR / MA: a load at the Iberian end
        if fa in EXT and fb in EXT: continue
        z, s = (bz[l.from_bus], 1) if fb in EXT else (bz[l.to_bus], -1); TIE[(z, fb if fb in EXT else fa)] += s * m; continue
    za, zb = bz[l.from_bus], bz[l.to_bus]
    if za == zb: continue
    AC[(za, zb)] += m; AC[(zb, za)] -= m
Pz = {z: sum(v for (p, q), v in AC.items() if p == z) for z in ZONES}
print("zone net injection into the Iberian corridors (MW): " + "  ".join(f"{z} {Pz[z]:+.0f}" for z in ZONES)
      + f"  | sum {sum(Pz.values()):+.1f}")
print("ties (MW out of Iberia): " + "  ".join(f"{z}->{e} {v:+.0f}" for (z, e), v in TIE.items()))

# gross elements per zone (for the point spreads)
el = collections.defaultdict(list)          # zone -> [(kind, name, P_inj)]
for i, l in net.load.iterrows():
    if l.bus in bz: el[bz[l.bus]].append(("hvdc" if "HVDC" in l["name"] else ("pump" if l["name"].startswith("Pump") else "load"), l["name"], -net.res_load.p_mw[i]))
for i, s in net.sgen.iterrows():
    if s.bus in bz: el[bz[s.bus]].append(("res", s["name"], net.res_sgen.p_mw[i]))
for i, g in net.gen.iterrows():
    if g.bus in bz: el[bz[g.bus]].append(("unit", g["name"], net.res_gen.p_mw[i]))
for (z, e), v in TIE.items():
    if e != "FR" or z != "CAT": el[z].append(("tie", f"tie {z}->{e}", -v))
    else: el[z].append(("tie", "tie CAT->FR", -v))


def points(z, kind, nm):
    """substation(s) and shares for an element with a known location, else None"""
    if nm == "G1 Almaraz II": return [(find("Almaraz", "CAC"), 1.0)]
    if nm in ("G2 Cat nuclear A", "G3 Cat nuclear B"):
        return [("way/145302700", 2 / 3), (find("Vandell", "CAT"), 1 / 3)]
    if nm == "RESTS GRA" or (a.granada and nm == "RES GRA"):
        return None if nm == "RES GRA" else [(find("neja", "GRA"), 1.0)]
    if kind == "tie" and z == "WAN": return [(find("Puerto de la Cruz", "WAN"), 1.0)]
    if kind == "tie" and z == "N": return [(find("Itxaso", "N"), 1.0)]   # Hernani is radial to Argia (not in the main component)
    if kind in ("tie", "hvdc") and z == "CAT": return [(find("Vic", "CAT"), 1.0)]
    return None


NOLOAD = ("Promotor", "SET ", "Renovable", "Central", "Peaker", "Generaci", "?")


def spread(rule):
    P = np.zeros(N)
    for z in ZONES:
        S = zsubs[z]
        if rule in ("equal", "degree"):
            w = np.array([float(G.degree(n)) if rule == "degree" else 1.0 for n in S]); w /= w.sum()
            for n, ww in zip(S, w): P[ix[n]] += Pz[z] * ww
            continue
        tot = 0.0
        for kind, nm, p in el.get(z, []):
            pts = points(z, kind, nm)
            if a.granada and nm == "RES GRA": p -= 355.0; pts = None; P[ix[find("neja", "GRA")]] += 355.0; tot += 355.0
            if pts:
                for n, s in pts: P[ix[n]] += p * s
            else:
                T = [n for n in S if not any(k in name[n] for k in NOLOAD)] if (rule == "points_load" and kind in ("load", "pump")) else S
                for n in T: P[ix[n]] += p / len(T)
            tot += p
        # zone total = corridor net (internal losses of the AC state, ~0.5 % of throughput, spread equally)
        for n in S: P[ix[n]] += (Pz[z] - tot) / len(S)
    return P


# ---------------- reduced DC ----------------
XF = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(os.path.join(HERE, a.xfit), encoding="utf-8"))}
RZ = sorted({z for p in XF for z in p}); rzi = {z: k for k, z in enumerate(RZ)}
Br = np.zeros((len(RZ), len(RZ)))
for (p, q), x in XF.items():
    i, j = rzi[p], rzi[q]; Br[i, i] += 1 / x; Br[j, j] += 1 / x; Br[i, j] -= 1 / x; Br[j, i] -= 1 / x
th = np.zeros(len(RZ)); th[1:] = np.linalg.solve(Br[1:, 1:], np.array([Pz.get(z, 0.0) for z in RZ])[1:])
RED = collections.defaultdict(float)
for (p, q), x in XF.items():
    f = (th[rzi[p]] - th[rzi[q]]) / x; RED[(p, q)] += f; RED[(q, p)] -= f

FIG = {("CAC", "MAD"): 3227, ("BAD", "CAC"): 1850, ("GRA", "SE"): 791, ("CAC", "CYL"): 1200, ("VAL", "ARA"): 0}
cols = {"AC": AC, "RED": RED}
for rule in a.spread: cols[f"FULL {rule}"] = full_flows(spread(rule))
pairs = sorted({tuple(sorted(k)) for c in cols.values() for k, v in c.items() if abs(v) > 0.5})
order = [k for k in FIG] + [p for p in pairs if p not in {tuple(sorted(k)) for k in FIG}]
print(f"\n{'pair (MW, a->b)':16s}" + "".join(f"{c:>18s}" for c in cols) + f"{'Fig 2-4':>10s}")
rows = []
for k in order:
    k = k if k in FIG else k
    v = [cols[c].get(k, 0.0) for c in cols]
    rows.append((f"{k[0]}->{k[1]}", v, FIG.get(k)))
    print(f"{k[0] + '->' + k[1]:16s}" + "".join(f"{x:18.0f}" for x in v) + (f"{FIG[k]:10d}" if k in FIG else ""))
if a.dump:
    with open(a.dump, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["pair"] + list(cols) + ["fig2_4"])
        for p, v, t in rows: w.writerow([p] + [f"{x:.1f}" for x in v] + ["" if t is None else t])
