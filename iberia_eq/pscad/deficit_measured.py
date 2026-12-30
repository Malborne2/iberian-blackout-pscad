"""Power deficit of Iberia from the report's measurements alone, change since r 76.35 [MW] (RUNLOG sec 176, claude-paper).
deficit = rise of the import from France (Fig 4-91 PMU) + power from inertia, -2 KE/50 df/dt (frequency Fig 4-89 measured or Fig 1-10; KE 118 GWs, SOURCES);
Morocco's support is not included (no series), so the result is a lower bound. Compared with the listed losses plus net load increase, Fig 3-7b.
usage: python deficit_measured.py [KE GWs]"""
import csv, os, sys, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"); KE = float(sys.argv[1]) if len(sys.argv) > 1 else 118.0
def rd(f, col):
    p = sorted((float(x["t_sim_s"]), float(x[col])) for x in csv.DictReader(open(f"{D}/{f}", encoding="utf-8")) if x.get(col)); return np.array(p).T
def sm(y, w): return np.convolve(np.pad(y, w // 2, mode="edge"), np.ones(w) / w, "valid")[:len(y)]
g = np.arange(75.5, 80.6, .01); T = [76.35, 77, 77.5, 78, 78.5, 79, 79.25, 79.5, 79.75, 80, 80.2]; ref = lambda y: np.interp(T, g, y) - np.interp(76.35, g, y)
P = np.interp(g, *rd("targets_fig4-91.csv", "P_pmu_MW")); L = np.interp(g, *rd("targets_fig3-7b.csv", "cum_imbalance_MW")); hdr = lambda n: next(csv.reader(open(f"{D}/{n}", encoding="utf-8")))
print("r" + " " * 33 + "".join(f"{x:8.2f}" for x in T)); show = lambda n, y: print(f"{n:34s}" + "".join(f"{v:8.0f}" for v in y)); imp = -ref(P); show("import from France", imp); show("listed loss + net load (Fig 3-7b)", ref(L))
for f in ("targets_fig4-89.csv", "targets_fig1-10.csv"):
    for col in [c for c in hdr(f) if "hz" in c.lower() and "sim" not in c.lower()]:
        try: q = rd(f, col); F = np.interp(g, *q)
        except Exception as e: print(f, col, e); continue
        for w in (30, 60):
            s = sm(F, w); a = -2 * KE * 1e3 / 50 * sm(np.gradient(s, g), w); i = np.interp(T, g, a); show(f"{f[12:16]} {col[:18]} inertia w{w}", i - i[0]); show("   missing beyond the list", imp + i - i[0] - ref(L))
