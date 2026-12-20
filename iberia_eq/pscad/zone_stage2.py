r"""Trip time of the zones' relay stages 2 and 3 on a recorded stage-C path, for the built levels and for levels moved by the chain's pre-event shift (RUNLOG S34 sec 220).
usage: python iberia_eq\pscad\zone_stage2.py <run> <ref B2 run> <own B2 run>   (env PSCAD_RUNS, PSCAD_WORK). Stage 2: VDF above Vt2 for Tt2 without a break (no hysteresis).
Valid up to the first trip that differs from the record; later times are indicative."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
def rd(run):
    w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); o = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
        if x not in o: o.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read()); t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2")
    return t, {v.split(",")[2].strip()[2:]: (c[i + ":VDF"] * 400, v.split(",")[3].strip()) for i, v in zip(o, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S))}
run, rb, nb = sys.argv[1:4]; t, V = rd(run); ta, A = rd(rb); tb, B = rd(nb); r = t - 12; dt = float(np.median(np.diff(r)))
x = open(os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.pscx"), encoding="utf-8", errors="ignore").read(); S = {}
for u in re.findall(r'<User [^>]*?defn="v2:RES_Plant".*?</User>', x, re.S): q = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); S[f"{float(q['Sbase']):g}"] = q
def trip(v, th, d):
    n = 0
    for k in range(len(v)):
        n = n + 1 if v[k] > th else 0
        if n * dt >= d: return r[k]
    return np.nan
print(f"{run}: zone | stage-2 level kV, trip r as built | level, trip r moved")
for z in sorted(k for k in V if re.match(r"A\d", k)):
    q = S[f"{float(V[z][1]):g}"]; m = lambda tt, W: W[z][0][(tt > 86) & (tt < 87.8)].mean(); d = m(tb, B) - m(ta, A); L = float(q["Vt2"]) * 400
    print(f"  {z:11s} {L:6.1f} {trip(V[z][0], L, float(q['Tt2'])):6.2f} | {L + d:6.1f} {trip(V[z][0], L + d, float(q['Tt2'])):6.2f}")
