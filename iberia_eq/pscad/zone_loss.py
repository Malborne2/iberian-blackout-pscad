r"""RES output lost since r 76.2 per zone / plant in stage-C records (RUNLOG S34 sec 220): shows which unit carries an excess or a deficit against the report total.
usage: python iberia_eq\pscad\zone_loss.py <run> [<run> ..]   (env PSCAD_RUNS, PSCAD_WORK). P = (VD ID + VQ IQ) x Sbase, 40 ms mean; units never losing > 60 MW are summed as 'others'."""
import csv, os, re, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from legacy_out import load
T = [77.0, 77.5, 78.0, 78.5, 79.0, 79.25, 79.5, 79.75, 80.0, 80.25, 80.5, 81.0, 82.0, 83.0]
q = list(csv.DictReader(open(os.path.join(H, "..", "..", "data", "targets_fig3-7a.csv"), encoding="utf-8")))
a = np.array([(float(x["t_sim_s"]), float(x["cum_imbalance_MW"])) for x in q if x["cum_imbalance_MW"]]); g = lambda y: np.interp(y, a[:, 0], a[:, 1])
print(f"{'r':18s}" + "".join(f"{x:7.2f}" for x in T)); print(f"{'report':18s}" + "".join(f"{g(x) - g(76.2):7.0f}" for x in T))
for run in sys.argv[1:]:
    w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); o = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
        if x not in o: o.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read()); t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12
    L = {}
    for i, v in zip(o, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)):
        v = [z.strip() for z in v.split(",")]; P = (c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * float(v[3]); m = lambda x: P[np.abs(r - x) < .02].mean(); L[v[2][2:]] = np.array([m(76.2) - m(x) for x in T])
    print("\n" + f"{run:18s}" + "".join(f"{x:7.0f}" for x in sum(L.values()))); ot = np.zeros(len(T))
    for n, x in L.items():
        if np.abs(x).max() > 60: print(f"  {n:16s}" + "".join(f"{y:7.0f}" for y in x))
        else: ot += x
    print(f"  {'others':16s}" + "".join(f"{y:7.0f}" for y in ot))
