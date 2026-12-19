r"""Trip times (report time r) of the 10 named RES plants in stage-C records against [FR] Table 3-3 (RUNLOG S34 sec 202).
usage: python iberia_eq\pscad\trip_times.py <run> [<run> ..]   (env PSCAD_RUNS, PSCAD_WORK). Last row: mean |error| [s]."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
REP = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.820, "R4_Badajoz5b1": 77.520, "R6_Sevilla": 77.780, "R5_Segovia": 77.940, "R7_BadajozTS3": 78.360,
       "R8_Caceres": 78.410, "R9_Cadiz": 78.680, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
T = {}
for run in sys.argv[1:]:
    w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read())
    A = [v.split(",") for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2")
    for i, a in zip(order, A):
        n = a[2].strip()[2:]
        if n in REP: z = np.flatnonzero(c[i + ":TRIP"] > .5); T[run, n] = float(t[z[0]] - 12) if len(z) else np.nan
W = max(len(r) for r in sys.argv[1:]) + 1
print(f"{'plant':14s} report " + " ".join(f"{r:>{W}s}" for r in sys.argv[1:]))
for n, x in REP.items(): print(f"{n:14s} {x:6.2f} " + " ".join(f"{T[r, n]:>{W}.2f}" for r in sys.argv[1:]))
print(f"{'mean |err| s':14s}        " + " ".join(f"{np.mean([abs(np.nan_to_num(T[r, n], nan=85.0) - x) for n, x in REP.items()]):>{W}.2f}" for r in sys.argv[1:]))
