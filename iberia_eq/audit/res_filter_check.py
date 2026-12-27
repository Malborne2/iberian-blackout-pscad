"""Independent audit: does the plant's reactive current loop include its Rf-Cf filter? Net IQ against Kpf*ID while a plant runs at a reduced
share, and the reactive power that fully tripped (gate-blocked) plants still feed. usage: res_filter_check.py <record dir> <case dir> <r> ..."""
import re, sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/pscad"); from legacy_out import load
rec, case = sys.argv[1:3]; B = case + "/v2.gf81_x86/"
s = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read())
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", s, flags=re.S)]
od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', open(B + "v2.map", encoding="latin-1").read())))
t, c = load(rec, "v2"); r = t - 12
for a in map(float, sys.argv[3:]):
    m = (r >= a) & (r < a + 0.2); blk = []; run = []
    for x, u in zip(cl, od):
        g = lambda k: np.asarray(c[u + ":" + k][m], float); S = float(x[3]); sh = g("STGSH").mean(); q = (g("VD") * g("IQ") - g("VQ") * g("ID")).mean() * S
        if g("TRIP").min() > 0.5: blk.append(q)
        elif g("TRIP").max() < 0.5: run.append((sh, g("ID").mean(), g("IQ").mean(), float(x[10]) * g("ID").mean(), S, float(x[7]), g("VDF").mean()))
    print(f"r {a:g}: blocked plants {len(blk)}, reactive power fed {sum(blk):.0f} Mvar")
    for z in sorted(run)[:5]: print("   share %.3f ID %.3f IQ %.3f | Kpf*ID %.3f | filter alone would add %.3f (S %.0f)" % (z[0], z[1], z[2], z[3], 0.0587 * z[6], z[4]))
