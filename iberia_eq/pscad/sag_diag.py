r"""North / Catalan voltage sag before and during the Iberia-CE slip (RUNLOG S34c sec 53, agent claude-main).

usage: python iberia_eq/pscad/sag_diag.py <stage-C run, e.g. v33k1Lc> [--at 77 78 79 79.5 80 80.3 80.6 81]
Prints at report times r: 400 kV bus voltages (MAD PMU method), the France tie P / Q (PFR / QFR), and every SyncUnit's
Q (Mvar), terminal voltage VIT (pu), Q-hold signal DVR (pu) and P (MW), units named by P0 from the run's own build map
(SyncUnitDyn arg 6) and Sbase (arg 1). Answers: who stops supporting the voltage in the north / Catalonia as the import builds.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", type=float, nargs="+", default=[77, 78, 79, 79.5, 80, 80.3, 80.6, 81])
A = ap.parse_args(); T = A.at
NAMES = {570: "G4 N thermal", 290: "G5 CYL hydro", 320: "G6 GRA CCGT", 330: "G7 VAL CCGT", 1045: "G2 CAT nuc A", 1692: "G3 CAT nuc B",
         660: "G1 Almaraz", 600: "G8 PT", 1520: "E1 N emb", 760: "E1/E2 emb", 1035: "E2 emb", 621: "E2 BAD emb", 414: "E2 WAN emb",
         535: "E3 emb (VAL/CAT)", -795: "CEW", 0: "CEE", 4033.4: "Morocco"}
bf = os.path.join(WK, A.run[:-1], "v2.gf81_x86"); order = []
for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
UM = {u: (float(v[5]), float(v[0])) for u, v in zip(order, cl)}
t, c = load(os.path.join(RUNS, A.run), "v2"); r = t - 12
def avg(x, at, w=0.1): n = min(len(x), len(r)); return float(np.mean(np.asarray(x)[:n][(r[:n] > at - w) & (r[:n] < at + w)]))
print(f"{A.run}: r " + " ".join(f"{x:7.2f}" for x in T))
for bus in ("FR", "CAT", "CAT_S", "N", "NW", "ARA", "MAD", "CYL", "VAL", "CAR", "GRA"):
    if f"V_{bus}[1]" not in c: continue
    ph = [np.asarray(c[f"V_{bus}[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(p[:n] for p in ph), cycles=3)
    rr = q["t"] - 12; print(f"  V {bus:6s} kV " + " ".join(f"{np.mean(q['V'][(rr > x - .1) & (rr < x + .1)]):7.1f}" for x in T))
for ch in ("PFR", "QFR"):
    if ch in c: print(f"  {ch:15s} " + " ".join(f"{avg(c[ch], x):7.0f}" for x in T))
print("  units: Q Mvar / VIT pu / DVR pu / P MW")
for u, (p0, sb) in sorted(UM.items(), key=lambda kv: kv[1][0]):
    nm = NAMES.get(int(p0) if p0 == int(p0) else p0, f"P0 {p0:g}")
    if abs(sb) > 10000 or nm == "Morocco": continue
    g = lambda ch, sc=1.0: [avg(c[u + ch], x) * sc if u + ch in c else float("nan") for x in T]
    q_, v_, d_, p_ = g(":QOUT", sb), g(":VIT"), g(":DVR"), g(":POUT", sb)
    print(f"  {nm:16s} Q " + " ".join(f"{x:7.0f}" for x in q_)); print(f"  {'':16s} V " + " ".join(f"{x:7.3f}" for x in v_))
    print(f"  {'':16s} D " + " ".join(f"{x:7.3f}" for x in d_) + f"   P {p_[0]:.0f} -> {p_[-1]:.0f}")
