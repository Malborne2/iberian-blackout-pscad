"""Stage-1 dormancy check for the seven area plants (paper 2026-12-31, "v112 voltage loss"): longest time each relay voltage
of record v112kgb stays at or above the new Vt1 before r 76. usage: python iberia_eq/pscad/vl_check.py <Trel s>"""
import sys, numpy as np, re
from scipy.signal import lfilter
import v112_run as v
import json, os
S1 = json.load(open(os.path.join(v.HERE, "v112_voltloss.json")))["stage1"]
tau = float(sys.argv[1])
bf = f"{v.W}/v112kgC/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
cl = [[q.strip() for q in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
pa = v.ET.parse(f"{v.W}/v112kgC/v2.pscx") if hasattr(v, "ET") else __import__("xml.etree.ElementTree").etree.ElementTree.parse(f"{v.W}/v112kgC/v2.pscx")
plants = [{q.get("name"): q.get("value") for q in u.iter("param")} for u in pa.getroot().iter("User") if (u.get("defn") or "").endswith("RES_Plant")]
t, c = v.load(f"{v.W}/v2_runs/v112kgb", "v2"); r = np.asarray(t) - 12; dt = float(np.median(np.diff(r))); al = dt / (tau + dt)
print(f"record v112kgb r {r[0]:.1f}..{r[-1]:.1f}, lag {tau} s; CALL args of first plant: {cl[0][:4]}")
for o, a in zip(order, cl):
    for sb, (vt, tt) in S1.items():
        if a[2] != sb and not any(x.startswith(sb) for x in a): continue
        x = np.asarray(c[o + ":VDF"], float)[:len(r)]; y = lfilter([al], [1, al - 1], x, zi=[x[0] * (1 - al)])[0]
        m = (y >= vt) & (r > r[0] + 1) & (r < 76); run = best = 0; end = None
        for i, on in enumerate(m):
            run = run + 1 if on else 0
            if run > best: best, end = run, r[i]
        print(f"{sb:>8} {o:14} Vt1 {vt} Tt1 {tt}: longest {best * dt:.2f} s" + (f" (ending r {end:.1f})" if end is not None else "") + f", max {y[(r > r[0] + 1) & (r < 76)].max():.4f}" + ("  REACHED" if best * dt >= tt else ""))
