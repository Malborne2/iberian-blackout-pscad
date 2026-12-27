"""Independent audit: reactance (ohm), capacitance (uF) of every line section in several built cases side by side.
usage: python iberia_eq/audit/line_diff.py <case folder> [...]   prints lines that differ between cases, and the France path"""
import sys, math, xml.etree.ElementTree as ET
T = {}
for case in sys.argv[1:]:
    for u in ET.parse(case + "/v2.pscx").getroot().iter("User"):
        if (u.get("defn") or "").endswith("pi_section"):
            p = {q.get("name"): q.get("value") for q in u.iter("param")}; T.setdefault(p["Name"], {})[case] = (float(p["Rp1"].split()[0]), 2 * math.pi * 50 * float(p["Lp1"].split()[0]), float(p["Cp1"].split()[0]))
print("line  X ohm per case:", [c.rstrip("/").split("/")[-1] for c in sys.argv[1:]])
for n, d in T.items():
    x = [d.get(c, (0, 0, 0))[1] for c in sys.argv[1:]]
    if max(x) - min(x) > .01 * max(x) or n in ("L30", "L31", "L31b", "L31c", "L32", "L_CEW", "L_CEE", "L_CCS"): print(f"{n:7s}", " ".join(f"{v:8.2f}" for v in x), " R/X", " ".join(f"{d.get(c, (0, 1, 0))[0] / d.get(c, (0, 1, 0))[1]:.3f}" for c in sys.argv[1:]))
