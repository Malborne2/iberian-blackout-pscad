r"""Every RES unit of stage-C records: size, first trip time, relay level and delay in the build, and the highest filtered voltage before the trip (RUNLOG S34 sec 220).
usage: python iberia_eq\pscad\zone_trips.py <run> [<run> ..]   (env PSCAD_RUNS, PSCAD_WORK). Cell: trip r | peak VMF - level [kV] over r 76.2 to the trip (or r 80). MW = P at r 76."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
D, N = {}, []
for run in sys.argv[1:]:
    w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read())
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12
    if run == sys.argv[1]: print("channels per plant:", sorted(k.split(":", 1)[1] for k in c if k.startswith(order[0] + ":")))
    for i, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)):
        v = [q.strip() for q in v.split(",")]; n = v[2][2:] + "/" + v[3]
        if n not in N: N.append(n)
        z = np.flatnonzero(c[i + ":TRIP"] > .5); tr = r[z[0]] if len(z) else np.nan; m = (r > 76.2) & (r < (tr if tr < 80 else 80.0)); s = float(re.sub("D", "E", v[3]))
        V = c[i + ":VDF"] * 400; P = c[i + ":P"] if i + ":P" in c else None
        D[run, n] = f"{tr:6.2f} {V[m].max() if m.any() else np.nan:6.1f}"
    if run == sys.argv[1]: print("args sample:", v[:14])
print(f"{'plant/Sbase':26s}" + " ".join(f"{q:>14s}" for q in sys.argv[1:]))
for n in N: print(f"{n:26s}" + " ".join(f"{D.get((q, n), '-'):>14s}" for q in sys.argv[1:]))
