r"""Reactive absorption lost with the tripping RES, report vs PSCAD record, and its voltage effect (RUNLOG S34c, agent claude-main).

usage: python iberia_eq/pscad/res_q_loss.py <stage-C run> [<run> ...] [--at 76.5 77 ...] [--solve 79.3 79.8 80.2 80.5]
                                           [--fig <png>]
Part 1 (report, r = s after 12:32:00): every RES generation loss of [FR] Table 3-1 / 3-3 from r 76.0 (12:33:16.0) to 81.6 with
  its Q at trip where [FR] sec 3.2.1.3 gives it ("loss of ... Mvar in reactive power absorption"); the others at a ratio Q/P:
  low 0.135 ([FR] Fig 4-2 realised South-Spain aggregate, SOURCES sec 3), central 0.20 (RD 413/2014 0.98 inductive limit, the
  TSO instruction "absorb as much as possible", [FR] p.91, and the [FR] Fig 4-2 reference), high 0.30 (named transmission-
  interface trips, [FR] sec 3.2.1.3, Granada excluded: 484.8 Mvar / 1,637.3 MW). Synchronous (CCGT, nuclear), pump and load
  events are left out (not fixed-PF plants).
Part 2 (model): RES_Plant absorption (VQ ID - VD IQ) x Sbase (> 0 = absorbing; 20-sample mean, 1 kHz record), P (VD ID + VQ IQ)
  x Sbase, TRIP / STGSH; plant identity by CALL order (v2.map + Main.f, as res_budget.py), names / buses from build_<run>.out.
  Absorption lost since r 76.0 per plant / zone; the tripped plants' filter (Cf stays connected) shows as Q produced.
Part 3 (network solve, first run only): slip_centre_op.state at the recorded state (EMFs behind --xd, lf2 loads) and the
  400 kV voltage change at MAD and WAN (Carmona's zone; CAR is not a network bus) for (a) 1 Gvar of lost absorption at each RES
  bus (constant reactive current) and (b) the report-minus-model absorption deficit at each time, placed at the zone buses.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); os.environ.setdefault("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+")
ap.add_argument("--at", type=float, nargs="+", default=[76.5, 77.0, 77.5, 78.0, 78.5, 79.0, 79.3, 79.5, 79.8, 80.0, 80.2, 80.5, 81.0, 81.5])
ap.add_argument("--solve", type=float, nargs="+", default=[79.3, 79.8, 80.2, 80.5]); ap.add_argument("--xd", type=float, default=0.25)
ap.add_argument("--fig"); ap.add_argument("--nosolve", action="store_true")
A = ap.parse_args(); T = A.at; R0 = 76.0
from legacy_out import load, WORK

# ---------------- Part 1: report events (r, id, MW, Mvar or None, zone)
# zones: model plant buses. SW = Badajoz / Sevilla / Huelva / Cadiz / Caceres (BAD, BAD-TS, WAN, WAN-TS, CAC); GRA = Granada / Malaga;
# SE = Murcia; CYL = Segovia; VAL = Cuenca. Unnamed clusters by [FR] Fig 3-1 colour groups [inf]: 8b, 12b, 19, 32 with 4a / 5 (SW);
# 8a, 21 with 6a (SW + GRA, split as 6a: SW); 12a with 6b (VAL); 6a9 unknown (SW).
EV = [  # Table 3-3 / sec 3.2.1.3 ([FR] p.144-169); Q = "loss of ... Mvar in reactive power absorption"
    (76.443, "4a Badajoz TS1", 582.0, 165.0, "SW"), (76.820, "4b Badajoz TS2", 145.0, 37.0, "SW"),
    (77.368, "5a1 Segovia", 22.87, 12.3, "CYL"), (77.520, "5b1 Badajoz TS1", 118.0, 22.0, "SW"),
    (77.547, "5b2 Huelva 220", 33.73, None, "SW"), (77.780, "5a2 Sevilla TS1", 550.0, 195.0, "SW"),
    (77.940, "5a3 Segovia", 94.0, 26.5, "CYL"), (77.975, "5b3 Caceres 220", 37.5, 7.0, "SW"),
    (78.020, "5b4 Badajoz TS3 220", 71.9, 16.0, "SW"), (78.102, "6a1 Sevilla 220", 3.0, None, "SW"),
    (78.220, "6a2 Badajoz TS3 220", 20.0, None, "SW"), (78.360, "6a3 Badajoz TS3", 16.0, 4.0, "SW"),
    (78.410, "6a4 Caceres TS2", 41.0, None, "SW"), (78.540, "6a5 Murcia (132 kV DSO)", 63.0, None, "SE"),
    (78.630, "6a6 Cadiz 220", 25.7, None, "SW"), (78.680, "6a7 Cadiz 220", 127.5, None, "SW"),
    (78.846, "6a8 Malaga TS1", 154.0, None, "GRA"), (78.951, "6b Cuenca TS1", 530.0, None, "VAL"),
    (79.000, "6a9 PV", 16.0, None, "SW"),
    # Table 3-1, unnamed RES (PV / wind), [FR] p.117-119
    (79.095, "8a PV", 150.0, None, "SW"), (79.320, "8a PV", 0.71, None, "SW"), (79.339, "8a wind", 11.17, None, "SW"),
    (79.380, "8a wind", 6.21, None, "SW"), (79.252, "8b wind", 364.0, None, "SW"), (79.260, "8b PV", 70.0, None, "SW"),
    (79.396, "8b PV", 509.0, None, "SW"), (79.407, "8b PV", 63.3, None, "SW"), (79.920, "8b PV", 72.0, None, "SW"),
    (79.951, "8b PV", 12.0, None, "SW"), (79.960, "8b PV", 22.3, None, "SW"), (79.973, "8b PV", 24.6, None, "SW"),
    (80.020, "12a PV", 313.0, None, "VAL"), (80.040, "12a PV+thermosolar", 50.3, None, "VAL"), (80.100, "12a wind", 48.9, None, "VAL"),
    (80.175, "12b PV", 75.8, None, "SW"), (80.200, "12b PV", 305.0, None, "SW"), (80.235, "12b PV", 139.5, None, "SW"),
    (80.300, "12b PV+thermosolar", 35.0, None, "SW"), (80.420, "12b PV", 131.0, None, "SW"), (80.476, "12b PV", 212.4, None, "SW"),
    (80.650, "19 PV", 167.7, None, "SW"), (80.740, "21 PV", 89.0, None, "SW"), (81.080, "21 PV", 170.67, None, "SW"),
    (81.254, "21 PV", 129.0, None, "SW"), (81.440, "32 PV", 26.0, None, "SW"), (81.503, "32 PV", 140.0, None, "SW")]
RATIO = {"low": 0.135, "central": 0.20, "high": 0.30}
named = [e for e in EV if e[3] is not None]
print("Part 1. Report: RES absorption lost with the trips from r 76.0 ([FR] Table 3-1 / 3-3, sec 3.2.1.3)")
print(f"  named trips with Q: {sum(e[3] for e in named):.1f} Mvar / {sum(e[2] for e in named):.1f} MW = {sum(e[3] for e in named) / sum(e[2] for e in named):.3f}"
      f" (+ event 3 Granada r 57.22: 165 / 355 = 0.465)")
for e in named: print(f"    r {e[0]:7.3f}  {e[1]:22s} {e[2]:7.1f} MW {e[3]:6.1f} Mvar  Q/P {e[3] / e[2]:.3f}")
def rep_cum(x, ratio, zone=None):
    """cumulative (P MW, Q Mvar) lost from r 76.0 up to r x; ratio for events without a reported Q"""
    p = q = 0.0
    for r_, nm, P, Qv, z in EV:
        if r_ <= x and (zone is None or z == zone): p += P; q += Qv if Qv is not None else ratio * P
    return p, q
print(f"\n  cumulative lost from r 76.0 (MW / Mvar; unreported Q at {RATIO['low']} / {RATIO['central']} / {RATIO['high']} Mvar/MW [inf])")
print(f"  {'r':>6s} {'P MW':>7s} {'Q low':>7s} {'Q cen':>7s} {'Q high':>7s}   {'of which sourced Q':>18s}")
for x in T:
    p, ql = rep_cum(x, RATIO["low"]); _, qc = rep_cum(x, RATIO["central"]); _, qh = rep_cum(x, RATIO["high"])
    qs = sum(e[3] for e in named if e[0] <= x)
    print(f"  {x:6.2f} {p:7.0f} {ql:7.0f} {qc:7.0f} {qh:7.0f}   {qs:18.0f}")

# ---------------- Part 2: model
def m20(x, n=20): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
ZONE = {"BAD": "SW", "BAD-TS": "SW", "WAN": "SW", "WAN-TS": "SW", "CAC": "SW", "GRA": "GRA", "SE": "SE", "CYL": "CYL", "VAL": "VAL",
        "SCE": "SCE", "ARA": "ARA", "PT-S": "PT-S"}
def plants(run):
    bf = os.path.join(WORK, re.sub(r"c$", "", run), "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    blog = open(os.path.join(HERE, f"build_{run}.out"), encoding="utf-8", errors="replace").read()
    PL = {m.group(1): m.group(2) for m in re.finditer(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)", blog)}
    return [(i, v[2][2:], PL[v[2][2:]], float(v[3]), float(v[10])) for i, v in zip(order, cl)]
MODEL = {}
for run in A.runs:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12.0
    PLS = plants(run); D = {}
    for i, nm, bus, sb, kpf in PLS:
        VD, VQ, ID, IQ = (np.asarray(c[f"{i}:{q}"]) for q in ("VD", "VQ", "ID", "IQ"))
        D[nm] = dict(bus=bus, sb=sb, kpf=kpf, P=m20((VD * ID + VQ * IQ) * sb), Qa=m20((VQ * ID - VD * IQ) * sb),
                     TRIP=np.asarray(c[f"{i}:TRIP"]), STG=np.asarray(c[f"{i}:STGSH"]))
    MODEL[run] = (r, D)
    k0 = int(np.searchsorted(r, R0 + 0.01)); KK = [int(np.searchsorted(r, x)) for x in T]
    print(f"\nPart 2. Model {run}: RES_Plant absorption (Mvar, > 0 absorbing) and P (MW); r 76.0 -> times")
    print(f"  {'plant':16s} {'bus':6s} {'Kpf':>6s} {'P76':>6s} {'Q76':>6s} {'Q/P':>5s} {'trip r':>7s} {'Qtripped':>8s}  abs lost from r 76 at " + " ".join(f"{x:6.2f}" for x in T))
    for nm, d in D.items():
        jt = np.argmax(d["TRIP"][k0:] > 0.5) + k0 if np.any(d["TRIP"][k0:] > 0.5) else None
        rt = f"{r[jt]:7.2f}" if jt is not None else "      -"
        qres = f"{-d['Qa'][min(jt + 300, len(r) - 1)]:8.0f}" if jt is not None else "       -"
        print(f"  {nm:16s} {d['bus']:6s} {d['kpf']:6.3f} {d['P'][k0]:6.0f} {d['Qa'][k0]:6.0f} {d['Qa'][k0] / max(d['P'][k0], 1):5.2f} {rt} {qres}  "
              + " ".join(f"{d['Qa'][k0] - d['Qa'][kk]:6.0f}" for kk in KK))
    print("  (Qtripped = Q produced by the tripped plant 0.3 s after its trip: the filter Cf left on the grid)")
    print(f"\n  zone totals, lost from r 76.0: P MW / absorption Mvar (model) vs report central [low-high]")
    for z in ("SW", "GRA", "SE", "CYL", "VAL", "SCE", "ARA", "PT-S", None):
        ks = [nm for nm, d in D.items() if z is None or ZONE[d["bus"]] == z]
        if not ks: continue
        print(f"  {'ALL' if z is None else z:5s} P  model " + " ".join(f"{sum(D[n]['P'][k0] - D[n]['P'][kk] for n in ks):6.0f}" for kk in KK)
              + "\n        P  report" + " ".join(f"{rep_cum(x, 0.2, z)[0]:6.0f}" for x in T)
              + "\n        Q  model " + " ".join(f"{sum(D[n]['Qa'][k0] - D[n]['Qa'][kk] for n in ks):6.0f}" for kk in KK)
              + "\n        Q  rep c " + " ".join(f"{rep_cum(x, 0.2, z)[1]:6.0f}" for x in T)
              + "\n        Q  rep lo" + " ".join(f"{rep_cum(x, 0.135, z)[1]:6.0f}" for x in T)
              + "\n        Q  rep hi" + " ".join(f"{rep_cum(x, 0.30, z)[1]:6.0f}" for x in T))
    print("  total RES absorption (all plants, Mvar): " + " ".join(f"{sum(d['Qa'][kk] for d in D.values()):6.0f}" for kk in [k0] + KK)
          + "\n  total RES P (MW):                         " + " ".join(f"{sum(d['P'][kk] for d in D.values()):6.0f}" for kk in [k0] + KK))

def deficit(run, x, ratio):
    """report minus model absorption lost from r 76 to r x, per zone (Mvar)"""
    r, D = MODEL[run]; k0 = int(np.searchsorted(r, R0 + 0.01)); kk = int(np.searchsorted(r, x)); out = {}
    for z in ("SW", "GRA", "SE", "CYL", "VAL"):
        qm = sum(d["Qa"][k0] - d["Qa"][kk] for d in D.values() if ZONE[d["bus"]] == z); out[z] = rep_cum(x, ratio, z)[1] - qm
    return out

# ---------------- Part 3: voltage effect (network solve at the recorded state of the first run)
if not A.nosolve:
    run = A.runs[0]
    sys.argv = [sys.argv[0], run, "--work", os.path.join(WORK, re.sub(r"(c|c1|c2|b|b1)$", "", run)), "--at", str(min(A.solve)), "--xd", str(A.xd)]
    import slip_centre_op as S
    S.RESMAP_CALLS = True; S.resmap(); S.centre_phasors(min(A.solve) - 0.2, max(A.solve) + 0.2)
    VAR = {"lf2": 1.0, "mz": 1.0, "poff": 0.02, "vtx": 1.0}; SB, VB = S.SB, S.VB
    ZB = {}
    for i, nm, bus, sb_ in S.resmap(): ZB.setdefault(ZONE.get(bus, "x"), {}).setdefault(bus, 0.0); ZB[ZONE.get(bus, "x")][bus] += sb_
    SEL = ("MAD", "WAN", "BAD", "GRA", "VAL", "CAT", "N")
    print(f"\nPart 3. Network solve on {run} (slip_centre_op.state, EMFs behind xd {A.xd:g}, lf2 loads); kV at 400 kV buses")
    for x in A.solve:
        kk = int(np.searchsorted(S.r, x)); S.k = kk
        net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, rs = S.state(VAR, kk=kk); inj = ice + iib + ires
        V = np.linalg.solve(Ya, inj); Z = np.linalg.inv(Ya)
        def dv(Qb):                                                # Qb: {bus: Mvar of extra production (= absorption lost)}
            dI = np.zeros(len(Ya), complex)
            for b, q in Qb.items(): dI[idx(b)] += np.conj(1j * q / SB / V[idx(b)])
            V2 = V + Z @ dI; return {b: (abs(V2[idx(b)]) - abs(V[idx(b)])) * VB for b in SEL}
        print(f"  r {x:g}: recorded " + " ".join(f"{b} {abs(Vm[b]) * VB:5.0f}" for b in SEL) + "\n          solved   " + " ".join(f"{b} {abs(V[idx(b)]) * VB:5.0f}" for b in SEL))
        for b in sorted({bus for _, _, bus, _ in S.resmap()}):
            d = dv({b: 1000.0}); print(f"    1 Gvar lost absorption at {b:7s}: " + " ".join(f"{k_} {v:+5.1f}" for k_, v in d.items()))
        for nmr, ratio in RATIO.items():
            df = deficit(run, x, ratio); Qb = {}
            for z, q in df.items():                                # deficit spread over the zone's RES buses by Sbase
                tot = sum(ZB.get(z, {}).values())
                for b, s_ in ZB.get(z, {}).items(): Qb[b] = Qb.get(b, 0.0) + q * s_ / tot
            d = dv(Qb)
            print(f"    report-model deficit ({nmr:7s}) {sum(df.values()):6.0f} Mvar [" + ", ".join(f"{z} {q:.0f}" for z, q in df.items()) + "]: "
                  + " ".join(f"{k_} {v:+5.1f}" for k_, v in d.items()))

if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    xs = np.arange(76.0, 81.6, 0.01); fig, ax = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    for nmr, ratio in RATIO.items():
        ax[0].plot(xs, [rep_cum(x, ratio)[1] for x in xs], "k" + {"low": ":", "central": "-", "high": "--"}[nmr], lw=2 if nmr == "central" else 1.2,
                   label=f"report, unreported Q at {ratio} Mvar/MW")
    ax[0].plot(xs, [sum(e[3] for e in named if e[0] <= x) for x in xs], color="grey", lw=1, label="report, sourced Q only")
    for run, (r, D) in MODEL.items():
        k0 = int(np.searchsorted(r, R0 + 0.01)); m = (r >= 76.0) & (r <= 81.6)
        ax[0].plot(r[m], sum(d["Qa"][k0] - d["Qa"] for d in D.values())[m], lw=1.4, label=f"model {run}")
        ax[1].plot(r[m], sum(d["P"][k0] - d["P"] for d in D.values())[m], lw=1.4, label=f"model {run}")
    ax[1].plot(xs, [rep_cum(x, 0.2)[0] for x in xs], "k", lw=2, label="report RES P lost (Table 3-1)")
    ax[0].set_ylabel("RES absorption lost since r 76 (Mvar)"); ax[1].set_ylabel("RES P lost since r 76 (MW)"); ax[1].set_xlabel("r (s after 12:32:00)")
    for a in ax: a.legend(fontsize=8); a.grid(alpha=0.3)
    ax[0].set_title("RES reactive absorption lost with the trips: report vs PSCAD"); fig.tight_layout(); fig.savefig(A.fig, dpi=120); print("figure", A.fig)
