"""Independent audit: delivered against commanded active power, Q/P and total current of every converter plant (1 s windows);
after a trip: reactive power still fed to the grid. usage: python iberia_eq/audit/res_delivery.py <record dir> <case folder> <r,r,...>"""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pscad")); from legacy_out import load
rec, case, rs = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]; t, c = load(rec, "v2"); r = t - 12; B = case + "/v2.gf81_x86/"
fs = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); mp = open(B + "v2.map", encoding="latin-1").read()
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]; od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp)))
NORTH = ("ARA", "CYL", "Segovia", "VAL", "Cuenca", "SE_R12", "PTS")
for a in rs:
    m = (r >= a) & (r < a + .5); S0 = P0 = QT = 0; o = []
    for x, u in zip(cl, od):
        S = float(x[3]); vd, vq, i_d, iq = (np.asarray(c[u + ":" + k][m], float) for k in ("VD", "VQ", "ID", "IQ")); P = S * (vd * i_d + vq * iq).mean(); Q = S * (vd * iq - vq * i_d).mean()
        if c[u + ":TRIP"][m].mean() > .5: QT += Q; continue
        o.append((P / (.9 * S * float(c[u + ":STGSH"][m].mean())), x[2][2:], np.hypot(i_d, iq).max(), Q / P)); S0 += .9 * S * float(c[u + ":STGSH"][m].mean()); P0 += P
    print(f"r{a:g}: delivered {P0:.0f} of rated-dispatch {S0:.0f} MW = {P0 / S0:.4f}; RF_S {c['RF_S'][m].mean():.4f} RF_N {c['RF_N'][m].mean():.4f}; tripped plants feed {QT:+.0f} Mvar; per plant P ratio {min(o)[0]:.3f} ({min(o)[1]}) to {max(o)[0]:.3f} ({max(o)[1]}); max current {max(x[2] for x in o):.3f} pu")
