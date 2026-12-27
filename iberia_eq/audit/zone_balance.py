"""Independent audit: active power balance per report area (Fig 2-41) at a given time, from the built case and its record.
Load P from the load resistance at 400 kV and V^0.8 (times the area multiplier M_ES / M_PT and the pre-event profile is ignored);
flows by balance. usage: python iberia_eq/audit/zone_balance.py <record dir> <case folder> <r>"""
import os, re, sys, numpy as np, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pscad")); from legacy_out import load
rec, case, r0 = sys.argv[1], sys.argv[2], float(sys.argv[3])
t, c = load(rec, "v2"); r = t - 12; m = (r >= r0) & (r < r0 + .1)
AREA = {"N": "N", "NW": "N", "CYL": "N", "ARA": "N", "SCE": "SW", "MAD": "SW", "GRA": "SW", "GRA_TS": "SW", "WAN": "SW", "WAN_TS": "SW", "CAR": "SW", "BAD": "SW", "BAD_TS": "SW", "CAC": "SW",
        "CAT": "E", "CATs": "E", "CATm": "E", "CAT_S": "E", "VAL": "E", "SE": "E", "PT_N": "PT", "PT_S": "PT", "MA": "MA", "PS_CYL": "N", "PS_ARA": "N", "PS_PT": "PT"}
def V(b):
    b = {"CATs": "CAT_S", "CATm": "CAT"}.get(b, b); return float(np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"][m], float) ** 2 for i in (1, 2, 3)).mean()))
root = ET.parse(case + "/v2.pscx").getroot(); main = next(d for d in root.iter("Definition") if d.get("name") == "Main")
A = {}
def add(area, k, p): A.setdefault(area, {}); A[area][k] = A[area].get(k, 0) + p
for u in main.iter("User"):
    p = {q.get("name"): q.get("value") for q in u.iter("param")}
    if (u.get("defn") or "").endswith("varrlc0") and p["RLC"] == "0" and p["R"].startswith("RLoad_"):
        b = p["R"][6:]; b0 = "CATm" if b == "CATm" else b; v = V(b0); add(AREA[b0], "load", 160000 / float(p["X0"]) * (v / 400) ** .8 if p["X0"] != "0.0" else 0)
fs = re.sub(r"&\s*\n\s*&", "", open(case + "/v2.gf81_x86/Main.f", encoding="latin-1").read()); mp = open(case + "/v2.gf81_x86/v2.map", encoding="latin-1").read()
def calls(n, d): return [[v.strip() for v in x.split(",")] for x in re.findall(rf"CALL {n}\((.*?)\)\s*\n", fs, flags=re.S)], list(dict.fromkeys(re.findall(rf'Path="Main\(0\)\\({d}\(\d+\)):', mp)))
UN = {"RT_4": "N", "RT_10": "N", "RT_11": "N", "RT_8": "PT", "RT_5": "N", "RT_12": "N", "RT_2": "E", "RT_3": "E", "BRKE3": "E", "RT_1": "SW", "RT_7": "E", "RT_16": "E", "RT_14": "SW", "RT_13": "SW", "RT_15": "SW", "RT_6": "SW"}
for x, u in zip(*calls("SyncUnitDyn", "SyncUnit")):
    if x[0] in UN: add(UN[x[0]], "sync", float(c[u + ":POUT"][m].mean()) * float(x[1])); add(UN[x[0]], "sync design", float(x[6]))
for i, (x, u) in enumerate(zip(*calls("PumpUnitDyn", "PumpUnit"))): add("PT" if i < 5 else "N", "pump", float(c[u + ":POUT"][m].mean()) * float(x[1]))
RA = {"SCE": "SW", "GRA": "SW", "Granada": "SW", "Malaga": "SW", "WAN": "SW", "Sevilla": "SW", "Cadiz": "SW", "BAD": "SW", "Badajoz": "SW", "CAC": "SW", "Caceres": "SW", "SE_R12": "E", "VAL": "E", "Cuenca": "E", "ARA": "N", "CYL": "N", "Segovia": "N", "PTS": "PT"}
for x, u in zip(*calls("RES_PlantDyn", "RES_Plant")):
    a = next(v for k, v in RA.items() if k in x[2]); vd, vq, i_d, iq = (c[u + ":" + k][m] for k in ("VD", "VQ", "ID", "IQ")); add(a, "RES", float(x[3]) * float((vd * i_d + vq * iq).mean()))
REP = {"N": (6170, 9030), "SW": (18720, 8260), "E": (4330, 7950)}
for a in A: g = A[a].get("sync", 0) + A[a].get("RES", 0) + A[a].get("pump", 0); print(a, {k: round(v) for k, v in A[a].items()}, "production", round(g), "net export", round(g - A[a].get("load", 0)), "| report production, demand, net", REP.get(a), (REP[a][0] - REP[a][1]) if a in REP else "")
print("France AC", round(float(c["PFR"][m].mean())))
