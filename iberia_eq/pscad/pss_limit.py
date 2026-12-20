r"""Regulator offset DVR (PSS + Q-hold) of every SyncUnit in stage-C records: shows stabilisers parked on their limit during a frequency ramp (RUNLOG S34 sec 222).
usage: python iberia_eq\pscad\pss_limit.py <run>   (env PSCAD_RUNS, PSCAD_WORK). Units named by P0 [MW] from Main.f."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
run = sys.argv[1]; w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); o = []
for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
    if x not in o: o.append(x)
f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read()); A = [v.split(",") for v in re.findall(r"CALL SyncUnitDyn.(.*?).\s*\n", f, flags=re.S)]
x = open(os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.pscx"), encoding="utf-8", errors="ignore").read(); P0 = {}
for u in re.findall(r'<User [^>]*?defn="v2:SyncUnit".*?</User>', x, re.S): q = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); P0[float(q["P0"])] = (q["PSSK"], q["Kiq"])
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; T = [76.2, 77, 78, 78.5, 79, 79.5, 80, 80.25, 80.6, 81, 82, 83]
print(f"{'P0  (PSSK, Kiq)':32s}" + "".join(f"{y:7.2f}" for y in T))
for i, a in zip(o, A):
    p = next((float(z.replace("D", "E")) for z in a if re.match(r"\s*-?[\d.]+(?:[DE][+-]?\d+)?\s*$", z) and float(z.replace("D", "E")) in P0), None)
    if i + ":DVR" in c: print(f"{i:14s}{str(p):8s}{str(P0.get(p)):10s}"[:32].ljust(32) + "".join(f"{np.mean(c[i + ':DVR'][np.abs(r - y) < .03]):7.3f}" for y in T))
