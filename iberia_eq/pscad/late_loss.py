r"""Late RES loss of PSCAD stage-C records against the report's Table 3-1 rows after r 82, and the MW carried by one unit of RF_S
(RUNLOG S34 sec 195). usage: python iberia_eq\pscad\late_loss.py <run> [<run> ..]   (env PSCAD_RUNS, PSCAD_WORK)

RES P per plant = (VD ID + VQ IQ) x Sbase, instance order as res_budget.py. 'lost' = P(r 82.0) - P(r); a falling voltage also lowers P, so
trips are listed apart (drop of > 40 MW within 60 ms). 'RF_S online' = P of the plants driven by PRk = PRku x RF_S, per unit of RF_S."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ROWS = [(82.160, 55.0), (82.330, 54.0), (82.460, 52.0), (82.470, 114.0), (82.600, 117.5), (82.860, 57.0), (82.900, 170.5),
        (83.140, 125.0), (83.260, 57.0), (83.360, 117.5), (83.360, 167.5), (83.400, 380.0)]   # [FR] Table 3-1 rows 38a-43b, PV / wind, Spain
if __name__ == "__main__":
    at = [82.25, 82.5, 82.75, 83.0, 83.25, 83.5, 83.75, 84.0]
    print("MW lost since r 82.0 at r     " + " ".join(f"{x:7.2f}" for x in at))
    print("report rows 38a-43b           " + " ".join(f"{sum(m for r, m in ROWS if r <= x):7.0f}" for x in at))
    for run in sys.argv[1:]:
        w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
        for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
            if x not in order: order.append(x)
        fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read())
        A = [v.split(",") for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
        grp = {m.group(1) for m in re.finditer(r"(\w+) = \w+ \* RF_S\b", fs)}
        t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; tot = 0; on = 0; trips = []
        for i, a in zip(order, A):
            p = np.convolve((c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * float(a[3]), np.ones(20) / 20, mode="same"); tot = tot + p
            if a[0].strip() in grp: on = on + p
            k = int(round(0.06 / (r[1] - r[0]))); d = p[:-k] - p[k:]; j = 0
            while j < len(d):
                if d[j] > 40 and r[j] > 81.9: e = min(len(d) - 1, j + 2 * k); trips.append((r[j + int(np.argmax(d[j:e + 1]))], a[2].strip()[2:], float(d[j:e + 1].max()))); j = e + 3 * k
                else: j += 1
        f = lambda y, x: float(np.interp(x, r, y))
        print(f"{run:12s} total online {f(tot, 82.0):6.0f} " + " ".join(f"{f(tot, 82.0) - f(tot, x):7.0f}" for x in at))
        rf = c.get("RF_S"); print("   RF_S online MW / unit: " + " ".join(f"r {x:g} {f(on, x):.0f}/{f(rf, x) if rf is not None else 1:.3f}={f(on, x) / (f(rf, x) if rf is not None else 1):.0f}" for x in (82.1, 82.5, 83.0, 83.4)))
        print("   trips: " + ", ".join(f"{n} {x:.2f} ({m:.0f})" for x, n, m in sorted(trips)))
