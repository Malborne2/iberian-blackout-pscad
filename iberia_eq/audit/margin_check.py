"""Why is a run 'not settled'? Per connected RES plant: voltage at the relay, lowest threshold, share, over the end of the record. usage: margin_check.py <record> <case>"""
import os, re, sys, numpy as np, xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "pscad"), os.path.join(H, "..", "pscad", "mitigation", "part2")]
import settled_check as s; from legacy_out import load
rec, case = sys.argv[1:3]; t, c = load(os.path.join(s.RUNS, rec), "v2"); r = t - 12; P = os.path.join(s.CASES, case)
U = {round(float(p["Sbase"]), 2): p for p in ({q.get("name"): q.get("value") for q in u.iter("param")} for u in ET.parse(os.path.join(P, "v2.pscx")).getroot().iter("User") if u.get("defn") == "v2:RES_Plant")}
for n, sb, v in s.thresholds(P):
    p = U[round(sb, 2)]; y = c[n + ":VDF"]; e = r[-1]; w = lambda a, b: float(y[(r >= a) & (r < b)].mean())
    if v - w(e - 2, e) < .02 or c[n + ":TRIP"].max() > .5:
        print(n, sb, "VDF", [round(w(a, a + 2), 4) for a in np.linspace(r[0], e - 2, 5)], "| Vt/Tt/Tr", [(p.get(f"Vt{i}"), p.get(f"Tt{i}"), p.get(f"Tr{i}")) for i in (1, 2, 3)], "Tforce", p.get("Tforce"), "trip", [round(float(x), 2) for x in (c[n + ":TRIP"][0], c[n + ":TRIP"][-1])], {k.split(":")[1]: round(float(c[k][-1]), 3) for k in c if k.startswith(n + ":") and k.split(":")[1] not in ("VDF", "TRIP")})
