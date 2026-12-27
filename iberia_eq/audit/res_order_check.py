"""Independent audit: RES plant current and power against the order actually built (upramp Y2), not the nominal 0.9 pu.
usage: python iberia_eq/audit/res_order_check.py <record dir> <case dir> [<r> ...]   (3 s means; r = t - 12 s)"""
import re, sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/pscad"); from legacy_out import load
rec, case = sys.argv[1:3]; R = [float(x) for x in sys.argv[3:]] or [0.0]
B = case + "/v2.gf81_x86/"; j = lambda f: re.sub(r"&\s*\n\s*&", "", open(B + f, encoding="latin-1").read())
s = j("Main.f"); L = [l.strip() for l in s.split("\n")]
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", s, flags=re.S)]
od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', open(B + "v2.map", encoding="latin-1").read())))
def y2(pr):   # RAMPn_EXE(TT,PRnu): its X1/X2/Y1/Y2 come from the matching configuration call
    n = re.search(rf"CALL (\w*RAMP\w*)_EXE\(\s*TT\s*,\s*{pr}u\s*\)", s); k = [m.start() for m in re.finditer(r"CALL \w*RAMP\w*_EXE\(", s)].index(n.start())
    return CFG[k]
CFG = [[float(v) for v in re.findall(r"-?\d+\.\d*(?:[eE][-+]?\d+)?", x)] for x in re.findall(r"CALL \w*RAMP\w*_CFG\((.*?)\)\s*\n", s, flags=re.S)]
t, c = load(rec, "v2"); r = t - 12
for a in R:
    m = (r >= a) & (r < a + 3); rows = []
    for x, u in zip(cl, od):
        g = lambda k: np.asarray(c[u + ":" + k][m], float); S = float(x[3]); rf = c["RF_S"][m].mean() if "RF_S" in c else 1.0
        o = y2(x[0])[-1] * rf; p = (g("VD") * g("ID") + (g("VQ") * g("IQ") if u + ":VQ" in c else 0)).mean()
        rows.append((S, o, g("ID").mean() * g("VDF").mean() / o, p / o, g("VD").mean() / g("VDF").mean()))
    q = np.array(rows); S = q[:, 0]
    print(f"r {a:g}: ordered {(S * q[:, 1]).sum():.0f} MW (0.9 pu: {0.9 * S.sum():.0f}), P {(S * q[:, 1] * q[:, 3]).sum():.0f} MW | ID*VDF/order mean {q[:, 2].mean():.4f} min {q[:, 2].min():.4f} max {q[:, 2].max():.4f} | VD/VDF {q[:, 4].mean():.4f}")
