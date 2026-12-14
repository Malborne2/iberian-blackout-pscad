r"""Granada TS node from the full 400 kV network: does a separate "TS1 Granada" bus explain Fig 4-10's level and extra rise?
(RUNLOG S34, agent claude-main; question from S34c sec 52)

usage:
  python iberia_eq/reduce_fullnet.py --open --split-sub "neja:GRA-TS"      # -> corridor_x_fit_open_grats.csv (needed first)
  python iberia_eq/granada_node.py [--xfit corridor_x_fit_open_grats.csv] [--net cal_s29/base_vk3_net.p]
                                   [--rec v33k1fxb1,v33k1fxb] [--fig pscad/figs_s34/granada_node.png]

Which substation is TS1-Granada [inf]: Huéneja 400 kV (Granada province, Marquesado del Zenete).
  - Fig 2-4 ([FR] p.37, 12:32:00) shows Huéneja with ONE generation infeed of 363 MW (Table 3-3 event 3: 355 MW at 12:32:57) and
    reads ~403 kV (blurred label; Caparacena 409, Tabernas 404). Fig 4-10 TS1 Granada at r -4 / 12: 399.2 / 400.2 kV.
  - Mix "PV, wind, thermo-solar" (Table 3-3) fits the Marquesado plants (thermo-solar + wind + PV) that evacuate at Huéneja [inf].
  - Alternative: Caparacena / Promotores Caparacena (PV collector, 2 x 42 MW infeeds in Fig 2-4, 409 kV: 9 kV above Fig 4-10).
Network position: Huéneja is a pass-through node in the eastward chain Archidona -> Caparacena -> Huéneja -> Tabernas -> Litoral
(Fig 2-4 flows 300 -> 428 -> 791 -> 917 MW). In the zonal model it is the middle of the GRA-SE corridor, not a radial stub.

Parts:
  A. Full-network facts: GRA-zone substations, the chain lines (OSM km, x 0.253 ohm/km [EXT-3]), effective reactances
     (Laplacian pseudo-inverse) Huéneja <-> GRA-zone mean / SE-zone mean.
  B. Fig 2-4 chain check (physical lines, end voltages Caparacena 409 / Tabernas 404 fixed): V at Huéneja with the plant at
     355 MW / -165 Mvar ([CA] p.42) and the Fig 2-4 flows; dV(Huéneja) per 100 MW less through-flow.
  C. pandapower: base_vk3_net.p copy with GRA-SE replaced by GRA - GRA-TS - SE (X from --xfit, charging = OSM circuit-km,
     Caparacena-Huéneja charging moved out of 'Cint GRA'), Granada plant 355 MW / -165 Mvar at GRA-TS (from 'RES GRA'),
     all corridor X from --xfit; exponential loads (alpha 0.8, beta 4.1) by fixed point; GRA / SE hubs held at base V by their
     Qdso shunts. Then quasi-static sweeps: (i) south->north transfer cut, (ii) system-wide voltage rise, (iii) both.
  D. Record-driven: the PSCAD hub phasors GRA, SE (PMU, 3 cycles) of --rec drive a T-node GRA - TS - SE with the plant at TS;
     open loop (hubs as recorded). Gives the TS path the PSCAD model would show over r 0-56 to first order.
Logs to stdout; figure to --fig.
"""
import argparse, csv, os, sys, copy
import numpy as np
import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument("--xfit", default="corridor_x_fit_open_grats.csv")
ap.add_argument("--net", default=os.path.join("cal_s29", "base_vk3_net.p"))
ap.add_argument("--rec", default="v33k1fxb1,v33k1fxb", help="PSCAD records (B1 r 0-55, B2 r 55-76); empty = skip part D")
ap.add_argument("--runs", default=os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"))
ap.add_argument("--p", type=float, default=355.0, help="Granada plant MW (Table 3-3 event 3)")
ap.add_argument("--q", type=float, default=-165.0, help="Granada plant Mvar, injected ([CA] p.42: absorbing 165 Mvar)")
ap.add_argument("--fig", default=os.path.join("pscad", "figs_s34", "granada_node.png"))
a = ap.parse_args()
X_KM, R_KM, C_NF_KM = 0.253, 0.03, 11.0                       # [EXT-3]; r [inf]
BKM = 2 * np.pi * 50 * C_NF_KM * 1e-9                         # S per km per circuit
RX = R_KM / X_KM
RT = {12: 400.2, 32: 404.4, 45: 411.4, 50: 414.1, 54: 416.3, 56: 417.4}   # Fig 4-10 (r 45-54 = linear between SCADA points)
F410 = [(float(r["t_sim_s"]), float(r["V_granada_kV"])) for r in csv.DictReader(open(os.path.join(REPO, "data", "targets_fig4-10.csv")))]
hr = lambda s: print("\n" + "=" * 8 + " " + s)

# ---------------------------------------------------------------- A. full network
hr("A. full 400 kV network (lines_full_v2.csv, Table 2-12 Pierola-Sentmenat open)")
L = list(csv.DictReader(open(os.path.join(HERE, "lines_full_v2.csv"), encoding="utf-8")))
nm, zone = {}, {}
for r in L:
    for e in "ab":
        z = r[f"zone_{e}"]; z = ("PT-N" if float(r[f"lat_{e}"]) >= 39.9 else "PT-S") if z == "PT" else z
        nm[r[e]] = r[f"name_{e}"].replace("Subestación ", "").replace("de ", ""); zone[r[e]] = z
G = nx.MultiGraph()
for r in L:
    if "FR" in (zone[r["a"]], zone[r["b"]]) or r["a"] == r["b"]: continue
    if "Pierola" in r["name_a"] + r["name_b"] and "Sentmenat" in r["name_a"] + r["name_b"]: continue
    G.add_edge(r["a"], r["b"], x=X_KM * float(r["km"]) / max(int(r["circuits"]), 1), km=float(r["km"]), nc=int(r["circuits"]))
G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
find = lambda s: next(n for n in G if s in nm[n])
HUE, CAP, TAB = find("neja"), find("Caparacena"), find("Tabernas")
gra = sorted(n for n in G if zone[n] == "GRA"); se = sorted(n for n in G if zone[n] == "SE")
print("GRA zone:", ", ".join(f"{nm[n]}(deg {G.degree(n)})" for n in gra))
for u, v, d in G.edges(HUE, data=True):
    print(f"  {nm[u]} - {nm[v]} [{zone[v]}]: {d['km']:.1f} km x{d['nc']}, X {d['x']:.1f} ohm, charging {d['km'] * d['nc'] * BKM * 400 ** 2:.0f} Mvar")
nodes = sorted(G); ix = {n: i for i, n in enumerate(nodes)}; N = len(nodes)
Lap = np.zeros((N, N))
for u, v, d in G.edges(data=True):
    i, j = ix[u], ix[v]; y = 1 / d["x"]; Lap[i, i] += y; Lap[j, j] += y; Lap[i, j] -= y; Lap[j, i] -= y
Lp = np.linalg.pinv(Lap)
def xeff(pa, pb):
    w = np.zeros(N)
    for n, f in pa.items(): w[ix[n]] += f
    for n, f in pb.items(): w[ix[n]] -= f
    return float(w @ Lp @ w)
mean = lambda ns: {n: 1 / len(ns) for n in ns}
graX = [n for n in gra if n != HUE]
print(f"effective X (ohm): Huéneja-GRA mean {xeff({HUE: 1}, mean(graX)):.1f} | Huéneja-SE mean {xeff({HUE: 1}, mean(se)):.1f} | "
      f"Caparacena-GRA mean {xeff({CAP: 1}, mean(graX)):.1f} | GRA mean-SE mean {xeff(mean(graX), mean(se)):.1f} | "
      f"Huéneja-Caparacena {xeff({HUE: 1}, {CAP: 1}):.1f} | Huéneja-Tabernas {xeff({HUE: 1}, {TAB: 1}):.1f}")
XF = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(os.path.join(HERE, a.xfit), encoding="utf-8"))}
X1, X2 = XF[("GRA", "GRA-TS")], XF[("GRA-TS", "SE")]
KM1 = next(d["km"] for u, v, d in G.edges(HUE, data=True) if v == CAP or u == CAP)
KM2 = next(d["km"] for u, v, d in G.edges(HUE, data=True) if v == TAB or u == TAB)
print(f"zonal fit ({a.xfit}): GRA - GRA-TS {X1:.1f} ohm, GRA-TS - SE {X2:.1f} ohm (sum {X1 + X2:.1f}; unsplit GRA-SE 54.2)")


# ---------------------------------------------------------------- helpers: T-node solve
def tnode(V1, V2, Z1, Z2, Bts, S):
    """V (complex kV LL) at a node joined to V1 by Z1, to V2 by Z2, shunt Bts (S, charging at the node), injection S (MVA)."""
    from scipy.optimize import fsolve
    Y1, Y2 = 1 / Z1, 1 / Z2
    def f(x):
        V = x[0] + 1j * x[1]; m = V * np.conj(Y1 * (V - V1) + Y2 * (V - V2) - 1j * Bts * V) - S
        return [m.real, m.imag]
    v0 = (V1 * Y1 + V2 * Y2) / (Y1 + Y2); x = fsolve(f, [v0.real, v0.imag], xtol=1e-12)
    return x[0] + 1j * x[1]


# ---------------------------------------------------------------- B. Fig 2-4 chain check
hr("B. Fig 2-4 chain, physical lines: Caparacena 409 kV - Huéneja - Tabernas 404 kV (end voltages fixed)")
Z1p, Z2p = complex(RX, 1) * X_KM * KM1, complex(RX, 1) * X_KM * KM2
Bp = BKM * (KM1 + KM2) / 2
S0 = complex(a.p, a.q)
def chain(Pthru):
    """Through-flow Caparacena->Huéneja = Pthru; angle of Tabernas found so that P is met; returns V_hue, P out to Tabernas."""
    from scipy.optimize import brentq
    V1 = 409.0
    def g(d):
        V2 = 404.0 * np.exp(-1j * np.radians(d)); V = tnode(V1, V2, Z1p, Z2p, Bp, S0)
        return (V1 * np.conj((V1 - V) / Z1p)).real - Pthru
    d = brentq(g, -10, 40); V2 = 404.0 * np.exp(-1j * np.radians(d)); V = tnode(V1, V2, Z1p, Z2p, Bp, S0)
    return abs(V), (V * np.conj((V - V2) / Z2p)).real, d
for pt in (428, 328, 228, 128):
    v, po, d = chain(pt)
    print(f"  in {pt:4.0f} MW (Fig 2-4: 428) -> Huéneja {v:6.1f} kV, out to Tabernas {po:5.0f} MW (Fig 2-4: 791), Cap-Tab angle {d:5.2f} deg")
vq0 = abs(tnode(409.0, 404.0 * np.exp(-1j * np.radians(chain(428)[2])), Z1p, Z2p, Bp, complex(a.p, 0)))
print(f"  same flows, plant at Q = 0: Huéneja {vq0:.1f} kV (so the plant's -165 Mvar alone pulls it {vq0 - chain(428)[0]:.1f} kV down)")

# ---------------------------------------------------------------- C. pandapower
hr("C. pandapower: base_vk3_net.p + GRA-TS node")
import pandapower as pp
import warnings; warnings.filterwarnings("ignore")
net0 = pp.from_pickle(os.path.join(HERE, a.net)); pp.runpp(net0)
ALPHA, BETA = 0.8, 4.1
vm0 = net0.res_bus.vm_pu
P0 = net0.load.p_mw / vm0[net0.load.bus].values ** ALPHA; Q0 = net0.load.q_mvar / vm0[net0.load.bus].values ** BETA


def solve(n):
    pp.runpp(n, init="results" if len(n.res_bus) == len(n.bus) else "auto")
    for _ in range(30):
        pp.runpp(n, init="results")
        v = n.res_bus.vm_pu[n.load.bus].values
        p, q = P0 * v ** ALPHA, Q0 * v ** BETA
        if np.max(np.abs(p - n.load.p_mw)) < 0.05 and np.max(np.abs(q - n.load.q_mvar)) < 0.05: break
        n.load.p_mw, n.load.q_mvar = p, q
    pp.runpp(n, init="results")


bi = lambda n, s: int(n.bus.index[n.bus.name == s][0])
li = lambda n, s: int(n.line.index[n.line.name == s][0])
si = lambda n, t, s: int(getattr(n, t).index[getattr(n, t).name == s][0])


def build(x1=X1, x2=X2, plant=True, allx=True):
    n = copy.deepcopy(net0)
    if allx:                                                   # all corridor X from the split fit
        for i in n.line.index:
            s_ = n.line.at[i, "name"]
            ks = [tuple(sorted((s_[:j], s_[j + 1:]))) for j in range(len(s_)) if s_[j] == "-"]
            k = next((k_ for k_ in ks if k_ in XF), None)
            if k is not None:
                n.line.at[i, "x_ohm_per_km"] = XF[k] * n.line.at[i, "parallel"] / n.line.at[i, "length_km"]
    i_se = li(n, "GRA-SE"); n.line.at[i_se, "in_service"] = False
    ts = pp.create_bus(n, vn_kv=400, name="GRA-TS")
    for (fa, fb, x, km) in ((bi(n, "GRA"), ts, x1, KM1), (ts, bi(n, "SE"), x2, KM2)):
        pp.create_line_from_parameters(n, fa, fb, length_km=km, r_ohm_per_km=RX * x / km, x_ohm_per_km=x / km, c_nf_per_km=C_NF_KM,
                                       max_i_ka=2.0, parallel=1, name=f"{n.bus.name[fa]}-{n.bus.name[fb]}")
    ic = si(n, "shunt", "Cint GRA"); n.shunt.at[ic, "q_mvar"] += BKM * KM1 * 400 ** 2      # Cap-Hue now explicit
    if plant:
        ir = si(n, "sgen", "RES GRA"); p = n.sgen.at[ir, "p_mw"]; kq = n.sgen.at[ir, "q_mvar"] / p
        n.sgen.at[ir, "p_mw"] = p - a.p; n.sgen.at[ir, "q_mvar"] = kq * (p - a.p)
        pp.create_sgen(n, ts, p_mw=a.p, q_mvar=a.q, name="R1 Granada TS")
    return n


def hold(n, targets=("GRA", "SE")):
    """re-tune the Qdso shunts of the given hubs so their V equals the base (calibration variables of the base)."""
    sh = [si(n, "shunt", f"Qdso {z}") for z in targets]; b = [bi(n, z) for z in targets]; vt = vm0[[bi(net0, z) for z in targets]].values
    for _ in range(8):
        solve(n); e = n.res_bus.vm_pu[b].values - vt
        if np.abs(e).max() < 2e-5: break
        J = np.zeros((len(b), len(b)))
        for k, s in enumerate(sh):
            n.shunt.at[s, "q_mvar"] += 20.0; solve(n); J[:, k] = (n.res_bus.vm_pu[b].values - vt - e) / 20.0; n.shunt.at[s, "q_mvar"] -= 20.0
        dq = np.linalg.solve(J, -e)
        for k, s in enumerate(sh): n.shunt.at[s, "q_mvar"] += dq[k]
    solve(n)


def rep(n, tag, quiet=False):
    B_ = {z: bi(n, z) for z in ("GRA", "SE", "MAD", "SCE", "WAN")}; v = n.res_bus.vm_pu * 400; an = n.res_bus.va_degree
    ts = bi(n, "GRA-TS") if "GRA-TS" in set(n.bus.name) else None
    f1 = n.res_line.p_from_mw[li(n, "GRA-GRA-TS")] if ts is not None else n.res_line.p_from_mw[li(n, "GRA-SE")]
    f2 = n.res_line.p_from_mw[li(n, "GRA-TS-SE")] if ts is not None else np.nan
    s = (f"{tag:34s} GRA {v[B_['GRA']]:6.1f}  TS {v[ts] if ts is not None else np.nan:6.1f}  TS-GRA {v[ts] - v[B_['GRA']] if ts is not None else np.nan:+5.1f}  "
         f"SE {v[B_['SE']]:6.1f}  MAD {v[B_['MAD']]:6.1f} | GRA->TS {f1:6.0f}  TS->SE {f2:6.0f} MW | ang GRA-MAD {an[B_['GRA']] - an[B_['MAD']]:5.2f}")
    if not quiet: print(s)
    return dict(gra=v[B_["GRA"]], ts=v[ts] if ts is not None else np.nan, f2=f2, ang=an[B_["GRA"]] - an[B_["MAD"]])


solve(net0); print("base (unsplit, exponential loads):"); rep(net0, "  base_vk3 (no TS)")
print(f"  GRA-SE {net0.res_line.p_from_mw[li(net0, 'GRA-SE')]:.0f} MW (Fig 2-4 Huéneja->Tabernas 791, Tabernas->Litoral 917)")
nA = build(); solve(nA); r_free = rep(nA, "  +TS, hubs free")
nB = build(); hold(nB); r_base = rep(nB, "  +TS, GRA/SE hubs held at base")
nC = build(x1=X_KM * KM1, x2=X_KM * KM2); hold(nC); rep(nC, "  +TS physical X 18.4/14.9, held")
nD = build(plant=False); hold(nD); rep(nD, "  +TS, Granada plant left at hub")
# Thevenin view: dV/dQ at TS and at the GRA hub
def xth(n, bus):
    s = pp.create_shunt(n, bi(n, bus), q_mvar=0.0, name="probe"); solve(n); v0_ = n.res_bus.vm_pu[bi(n, bus)] * 400
    n.shunt.at[s, "q_mvar"] = 50.0; solve(n); v1_ = n.res_bus.vm_pu[bi(n, bus)] * 400; n.shunt.drop(s, inplace=True); solve(n)
    return (v0_ - v1_) * 400 / 50.0
print(f"  Thevenin X (dV/dQ, 50 Mvar probe, loads + units as solved): GRA hub {xth(copy.deepcopy(nB), 'GRA'):.1f} ohm, GRA-TS {xth(copy.deepcopy(nB), 'GRA-TS'):.1f} ohm")

# Note: trimming the chain flow to Fig 2-4 (791 MW) by moving RES out of the GRA hub needs ~2.9 GW (more than the hub holds):
# the GRA->SE excess comes from SE's import over this corridor, a system dispatch matter. The flow level is scanned in part D.

# ---- sweeps (quasi-static r 12 -> 56 emulation)
SOUTH = ["GRA", "WAN", "SCE", "BAD", "CAC"]; NORTH = ["MAD", "CYL", "NW", "N", "ARA", "CAT", "VAL"]
def sweep(n0, dP, dQ, P0b, Q0b):
    """dP MW less south RES (pro rata, Granada plant fixed) and dP MW less north/east load (pro rata, P0); dQ Mvar more
    absorbing in every Spanish Qdso shunt sign-flipped (dQ < 0 = less absorption = voltage up)."""
    global P0, Q0
    n = copy.deepcopy(n0); P0, Q0 = P0b.copy(), Q0b.copy()
    rs = [si(n, "sgen", f"RES {z}") for z in SOUTH]; tot = n.sgen.p_mw[rs].sum()
    for s in rs:
        k = n.sgen.at[s, "q_mvar"] / n.sgen.at[s, "p_mw"]; n.sgen.at[s, "p_mw"] *= 1 - dP / tot; n.sgen.at[s, "q_mvar"] = k * n.sgen.at[s, "p_mw"]
    ln = [si(n, "load", f"Load {z}") for z in NORTH]; tl = P0[ln].sum()
    for l_ in ln: P0[l_] *= 1 - dP / tl; Q0[l_] *= 1 - dP / tl
    for z in ["GRA", "WAN", "BAD", "CAC", "SCE", "MAD", "CYL", "NW", "N", "ARA", "CAT", "VAL", "SE"]:
        n.shunt.at[si(n, "shunt", f"Qdso {z}"), "q_mvar"] += dQ
    solve(n); return n


print("\nquasi-static sweeps from '+TS, held' (r 12 state); PSCAD k1 r 12 -> 56: GRA +11.9 kV, GRA-MAD angle -4.6 deg, GRA-SE angle -3.4 deg")
rows = []; P0b0, Q0b0 = P0.copy(), Q0.copy()
for dP in (0, 500, 1000, 1500):
    n = sweep(nB, dP, 0.0, P0b0, Q0b0); rows.append(("transfer", dP, 0.0, rep(n, f"  (i) transfer cut {dP:5.0f} MW")))
for dQ in (-100, -200, -300):
    n = sweep(nB, 0, dQ, P0b0, Q0b0); rows.append(("voltage", 0, dQ, rep(n, f"  (ii) Qdso {dQ:+5.0f} Mvar/zone")))
# (iii) combined: transfer cut that matches the PSCAD angle drop (-4.6 deg GRA-MAD), then a uniform Q to reach GRA +11.9 kV
from scipy.optimize import brentq
def ang_of(dP): return rep(sweep(nB, dP, 0, P0b0, Q0b0), "", True).get("ang") - r_base["ang"] + 4.6
dPm = brentq(ang_of, 0, 3000, xtol=20)
def gra_of(dQ): return rep(sweep(nB, dPm, dQ, P0b0, Q0b0), "", True)["gra"] - r_base["gra"] - 11.9
dQm = brentq(gra_of, -600, 100, xtol=2)
nE = sweep(nB, dPm, dQm, P0b0, Q0b0); r_end = rep(nE, f"  (iii) r56 emulation: cut {dPm:.0f} MW, Qdso {dQm:+.0f}")
print(f"  -> (iii): hub +{r_end['gra'] - r_base['gra']:.1f} kV, TS +{r_end['ts'] - r_base['ts']:.1f} kV: extra rise of the TS node "
      f"{(r_end['ts'] - r_base['ts']) - (r_end['gra'] - r_base['gra']):+.1f} kV (report needs Granada +17.2 vs model hub +11..13: ~+5)")

# ---------------------------------------------------------------- D. record-driven T-node
recD = None
if a.rec:
    hr(f"D. PSCAD record-driven T-node ({a.rec}): hubs as recorded, plant {a.p:.0f} MW / {a.q:+.0f} Mvar at TS")
    sys.path.insert(0, os.path.join(HERE, "pscad"))
    from legacy_out import load
    from pmu import pmu
    R_, VG, VS, AG, AS = [], [], [], [], []
    for rec in a.rec.split(","):
        t, c = load(os.path.join(a.runs, rec), "v2"); q = {}
        for b in ("GRA", "SE"):
            ph = [np.asarray(c[f"V_{b}[{k}]"]) for k in (1, 2, 3)]; m = min(len(t), *map(len, ph)); q[b] = pmu(t[:m], *(p[:m] for p in ph), cycles=3)
        r = q["GRA"]["t"] - 12; k = r <= (55.0 if rec.endswith("b1") else 999)
        if R_ and len(r): k &= r > R_[-1][-1]
        R_.append(r[k]); VG.append(q["GRA"]["V"][k]); VS.append(q["SE"]["V"][k]); AG.append(q["GRA"]["ang"][k]); AS.append(q["SE"]["ang"][k])
    r = np.concatenate(R_); vg = np.concatenate(VG); vs = np.concatenate(VS); dg = np.concatenate(AG) - np.concatenate(AS)
    sel = np.arange(0, len(r), 25)                                # 0.5 s steps
    def path(x1, x2):
        Z1, Z2, Bt = complex(RX, 1) * x1, complex(RX, 1) * x2, BKM * (KM1 + KM2) / 2
        return np.array([abs(tnode(vg[i] * np.exp(1j * dg[i]), complex(vs[i], 0), Z1, Z2, Bt, S0)) for i in sel])
    rs, vgs = r[sel], vg[sel]
    recD = {"r": rs, "hub": vgs, "fit": path(X1, X2), "phys": path(X_KM * KM1, X_KM * KM2)}
    # through-flow on the single GRA-SE line of the PSCAD case (54.2 ohm): P ~ Vg Vs sin(d) / X
    pse = vg * vs * np.sin(dg) / 54.2
    at = lambda y, rr: float(np.interp(rr, rs, y))
    print(f"{'r':>4s} {'hub':>7s} {'TS fit':>7s} {'TS phys':>7s} {'Fig4-10':>7s} | {'GRA-SE MW (54 ohm)':>18s}")
    for rr in RT:
        print(f"{rr:4d} {at(vgs, rr):7.1f} {at(recD['fit'], rr):7.1f} {at(recD['phys'], rr):7.1f} {RT[rr]:7.1f} | {float(np.interp(rr, r, pse)):18.0f}")
    # chain-flow level: shift the recorded GRA-SE angle by a constant so the r 12 flow through the TS node is F0; the recorded
    # angle change (r 12 -> 56: the model's transfer reduction) is kept
    i12 = int(np.argmin(np.abs(r - 12)))
    def flow_ts(dd, x1, x2):
        Z1, Z2, Bt = complex(RX, 1) * x1, complex(RX, 1) * x2, BKM * (KM1 + KM2) / 2
        V1 = vg[i12] * np.exp(1j * (dg[i12] + dd)); V = tnode(V1, complex(vs[i12], 0), Z1, Z2, Bt, S0)
        return (V * np.conj((V - vs[i12]) / Z2)).real
    from scipy.optimize import brentq as _bq
    print("  chain-flow level (TS->SE at r 12), recorded angle change kept:")
    for x1, x2, lab in ((X1, X2, "fit"), (X_KM * KM1, X_KM * KM2, "phys")):
        for F0 in (791.0, 1000.0, None):
            dd = 0.0 if F0 is None else _bq(lambda d: flow_ts(d, x1, x2) - F0, -0.5, 0.5)
            Z1, Z2, Bt = complex(RX, 1) * x1, complex(RX, 1) * x2, BKM * (KM1 + KM2) / 2
            ts_ = np.array([abs(tnode(vg[i] * np.exp(1j * (dg[i] + dd)), complex(vs[i], 0), Z1, Z2, Bt, S0)) for i in sel])
            f12 = flow_ts(dd, x1, x2); i56 = int(np.argmin(np.abs(r - 56)))
            V1 = vg[i56] * np.exp(1j * (dg[i56] + dd)); V = tnode(V1, complex(vs[i56], 0), Z1, Z2, Bt, S0); f56 = (V * np.conj((V - vs[i56]) / Z2)).real
            print(f"    X {lab:4s} TS->SE r12 {f12:5.0f} -> r56 {f56:5.0f} MW: TS r12 {at(ts_, 12):6.1f} (Fig 4-10 400.2), offset to hub {at(ts_, 12) - at(vgs, 12):+5.1f}; "
                  f"rise r12->56 {at(ts_, 56) - at(ts_, 12):+5.1f} (hub {at(vgs, 56) - at(vgs, 12):+.1f}, report +17.2); r56 {at(ts_, 56):6.1f} (417.4)")
            if lab == "fit" and F0 == 791.0: recD["fit791"] = ts_
    for k_ in ("fit", "phys"):
        print(f"  rise r12->56: hub {at(vgs, 56) - at(vgs, 12):+.1f}, TS({k_}) {at(recD[k_], 56) - at(recD[k_], 12):+.1f}, report +17.2 kV; "
              f"offset TS-hub r12 {at(recD[k_], 12) - at(vgs, 12):+.1f}, r56 {at(recD[k_], 56) - at(vgs, 56):+.1f}")

# ---------------------------------------------------------------- figure
if a.fig and recD is not None:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    fr = np.array(F410); m = (fr[:, 0] > -10) & (fr[:, 0] < 60)
    ax[0].plot(fr[m, 0], fr[m, 1], "ko-", label="report Fig 4-10 TS1 Granada (SCADA)")
    ax[0].plot(recD["r"], recD["fit791"], "C1", label=f"model: TS node X {X1:.0f}/{X2:.0f} ohm, chain 791 MW at r 12, PSCAD k1 hubs")
    ax[0].plot(recD["r"], recD["hub"], "C0", lw=0.8, alpha=0.6, label="model: GRA hub (PSCAD v33k1fx)")
    ax[0].set(xlim=(-2, 57), xlabel="r (s after 12:32:00)", ylabel="kV", title="level"); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
    i12 = lambda y, x: y - np.interp(12, x, y)
    ax[1].plot(fr[m, 0], i12(fr[m, 1], fr[m, 0]), "ko-", label="report Granada")
    ax[1].plot(recD["r"], i12(recD["fit791"], recD["r"]), "C1", label="model TS node")
    ax[1].plot(recD["r"], i12(recD["hub"], recD["r"]), "C0", lw=0.8, alpha=0.6, label="model GRA hub")
    ax[1].set(xlim=(10, 57), xlabel="r (s)", ylabel="kV rise from r 12", title="rise from r 12"); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3)
    fig.tight_layout(); fp = os.path.join(HERE, a.fig); os.makedirs(os.path.dirname(fp), exist_ok=True); fig.savefig(fp, dpi=130)
    print("figure:", os.path.relpath(fp, REPO))
