"""Independent audit: three-phase fault level of every 400 kV bus of a built case (series reactances from the solver input Main.dta,
machines behind X''d, converters as 1.2 pu current sources added arithmetically, no loads) against Table 4-26 of the Final Report,
and the reactance from each bus to the Continental equivalent alone. usage: python iberia_eq/audit/fault_levels.py <case folder> [...]"""
import re, sys, math, numpy as np, xml.etree.ElementTree as ET
REP = {"MAD": 10555, "VAL": 11167, "N": 10158, "CAT": 9967, "NW": 9665, "WAN_TS": 12271, "BAD_TS": 8386}
UB = {"RT_4": "NW", "RT_10": "NW", "RT_11": "N", "RT_12": "CYL", "RT_5": "CYL", "RT_2": "CAT", "RT_3": "CAT", "BRKE3": "CAT", "RT_1": "CAC", "RT_7": "VAL", "RT_16": "VAL",
      "RT_14": "BAD", "RT_13": "SCE", "RT_15": "WAN", "RT_6": "GRA", "RT_8": "PT_N", "RT_9": "Morocco_term", "RT_17": "CEW", "RT_18": "CEE"}
P0B = {570: "NW", 1520: "NW", 290: "CYL", 1045: "CAT", 1692: "CAT", 660: "CAC", 330: "VAL", 1035: "SCE", 621: "BAD", 414: "WAN"}; SEEN = []
def unit_bus(v):                                                             # labels differ between builds: design power first, old label table second
    P = round(float(v[6]))
    if P in P0B: return P0B[P]
    if P == 760: SEEN.append(P); return "CYL" if len(SEEN) % 2 == 0 else "N"
    if P == 535: return "CAT" if v[0] == "BRKE3" else "VAL"
    return {600: "PT_N", 320: "GRA", -795: "CEW", 0: "CEE"}.get(P) or UB[v[0]]

RB = {"SCE": "SCE", "Granada": "GRA_TS", "GRA": "GRA", "Malaga": "GRA", "Sevilla": "WAN_TS", "Cadiz": "WAN_TS", "WAN": "WAN", "Badajoz": "BAD_TS", "BAD": "BAD", "Caceres": "CAC", "CAC": "CAC", "SE_R12": "SE", "VAL": "VAL", "Cuenca": "VAL", "ARA": "ARA", "CYL": "CYL", "Segovia": "CYL", "PTS": "PT_S"}
for case in sys.argv[1:]:
    d = open(case + "/v2.gf81_x86/Main.dta", encoding="latin-1").read(); fs = re.sub(r"&\s*\n\s*&", "", open(case + "/v2.gf81_x86/Main.f", encoding="latin-1").read())
    X = {}
    for u in ET.parse(case + "/v2.pscx").getroot().iter("User"):
        p = {q.get("name"): q.get("value") for q in u.iter("param")}
        if (u.get("defn") or "").endswith("pi_section"): X[p["Name"]] = 100 * math.pi * float(p["Lp1"].split()[0])
    nam = {int(n): b for n, b in re.findall(r"^\s*(\d+)\s+0\s+\S+.*?//\s*\d+\s+(\S+?)\(1\)\s+GND", d, flags=re.M)}
    E = [(int(a), int(b), X[n]) for n, a, b in re.findall(r"3 phase PI Section - (\S+)\s*\n[^\n]*\n\s*(\d+)\s+(\d+)\s*/", d)]
    sec = d[d.index("TRANSFORMERS:"):]; par = {}
    find = lambda n: n if par.get(n, n) == n else find(par[n])
    first = {}                                                               # nodes carrying the same bus name are one node
    for n, b in nam.items(): first.setdefault(b, n); par[find(n)] = find(first[b])
    ns = sorted({find(x) for e in E for x in e[:2]}); ix = {n: i for i, n in enumerate(ns)}; bus = {nam[n].replace("B_", "", 1): ix[find(n)] for n in nam if find(n) in ix}
    M, RS = [], []                                                           # machines: (bus, X''d ohm), converters: (bus, MVA)
    for u in ET.parse(case + "/v2.pscx").getroot().iter("User"):
        p = {q.get("name"): q.get("value") for q in u.iter("param")}; k = (u.get("defn") or "").split(":")[-1]
        if k in ("SyncUnit", "PumpUnit") and p.get("Sbase"): M.append((k, float(p["Sbase"].split()[0]), round(float(p["P0"].split()[0]), 0), float((p.get("XmD2") or "0.135").split()[0])))
    XD = {(a, round(b), c): x for a, b, c, x in M}; mach = []
    for x in re.findall(r"CALL SyncUnitDyn\((.*?)\)\s*\n", fs, flags=re.S):
        v = [y.strip() for y in x.split(",")]; S = float(v[1]); xx = XD[("SyncUnit", round(S), round(float(v[6]), 0))] * 160000 / S + (.15 * 160000 / 5555.6 if round(float(v[6])) == 4033 else 0); mach.append(("MA" if round(float(v[6])) == 4033 else unit_bus(v), xx, v[0]))
    for (k, S, P), x in XD.items():
        if k == "PumpUnit": mach.append(("CYL" if P == -1049 else "ARA" if P == -1017 else "PT_N", x * 160000 / S + .05 * 160000 / 2500, "pump"))
    for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S):
        v = [y.strip() for y in x.split(",")]; RS.append((next(b for q, b in RB.items() if q in v[2]), float(v[3])))
    def ybus(ms, lines=E):
        Y = np.zeros((len(ns), len(ns)))
        for a, b, x in lines + [(first["FR_S"], first["B_FR"], 1e-3)] + ([(first["MA_TIE"], first["B_MA_B"], 1e-3)] if "MA_TIE" in first else []):
            i, j = ix[find(a)], ix[find(b)]; Y[i, i] += 1 / x; Y[j, j] += 1 / x; Y[i, j] -= 1 / x; Y[j, i] -= 1 / x
        for b, x, _ in ms: Y[bus[b], bus[b]] += 1 / x
        return np.linalg.inv(Y)
    Z, Zc = ybus(mach), ybus([m for m in mach if m[0] in ("CEW", "CEE")])
    print("==", case.rstrip("/").split("/")[-1], "| bus: fault level MVA (machines + converters), report, difference; X to Continental equivalent [ohm]")
    for b in ("NW", "N", "CYL", "ARA", "CAT", "MAD", "VAL", "SCE", "WAN_TS", "BAD_TS", "GRA_TS", "SE", "FR"):
        sm = 160000 / Z[bus[b], bus[b]]; sr = sum(1.2 * S * Z[bus[b], bus[q]] / Z[bus[b], bus[b]] for q, S in RS); sk = sm + sr
        print(f"   {b:7s} {sm:7.0f} + {sr:5.0f} = {sk:7.0f} " + (f"{REP[b]:7.0f} {100 * (sk / REP[b] - 1):+5.0f} %" if b in REP else " " * 15) + f"  X {Zc[bus[b], bus[b]]:5.1f}")
