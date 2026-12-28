r"""Slope of the final voltage fall (RUNLOG sec 127, agent claude-paper): time from 450 to 430 kV and from 430 to 410 kV after r 82, steepest 0.4 s and 0.7 s, against Fig 3-7b.
usage: fall_slope.py <run> [<run> ...]   Model: bus CAR, rms of the line-line voltages, 60 ms centred (volt_check.py)."""
import csv, os, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
def line(n, r, v):
    k = (r >= 82) & np.isfinite(v); r, v = r[k], v[k]; g = np.arange(r[0], min(r[-1], 87.5), .01); w = np.interp(g, r, v); w = np.convolve(np.pad(w, 5, "edge"), np.ones(11) / 11, "valid")
    x = lambda L: next((g[i] for i in range(len(g)) if w[i] < L and (w[i:i + 20] < L + 2).all()), np.nan); s = lambda d: max((w[i] - w[i + int(d * 100)], g[i]) for i in range(len(g) - int(d * 100)) if g[i] < 85.5) if g[-1] - g[0] > d else (np.nan, np.nan)
    a, b = s(.4), s(.7); return f"{n:18s} below 450 / 430 / 410 kV at {x(450):6.2f} {x(430):6.2f} {x(410):6.2f} | steepest 0.4 s: {a[0]:4.0f} kV from r {a[1]:5.2f} | 0.7 s: {b[0]:4.0f} kV from r {b[1]:5.2f}"
def one(run):
    from legacy_out import load; from volt_check import box
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t) - 12; v = [np.asarray(c[f"V_CAR[{i}]"]) for i in (1, 2, 3)]
    return line(run, r, np.sqrt(box((v[0] - v[1])**2 + (v[1] - v[2])**2 + (v[2] - v[0])**2, 60) / 3))
if __name__ == "__main__":
    F = [(float(x["t_sim_s"]), float(x["Vmax_400kV"])) for x in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "targets_fig3-7b.csv"), encoding="utf-8")) if x["Vmax_400kV"]]
    print(line("report Fig 3-7b", *np.array(F).T))
    with ProcessPoolExecutor(6) as ex:
        for s in ex.map(one, sys.argv[1:]): print(s)
