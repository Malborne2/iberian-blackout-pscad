"""Whole-curve error of the final fall (owner 2026-12-28: score the entire fall, not single points; RUNLOG sec 98, agent claude-paper).
Carmona rms voltage of the three phases (3 cycles, independent of the frequency) against Final Report Fig 3-7b, r 80.5-83.7; frequency (median of the Iberian generators) against Fig 1-10, r 80.5-83.15.
RMS difference on a 10 ms grid over the measured window; a run that ends earlier is scored to its end and marked with it (compare only runs with the same end). lag = time shift that fits the voltage from r 82.5 on best; own = RMS after that shift.
usage: fall_err.py <run> ...   as a module: fall(run) -> dict"""
import csv, os, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from legacy_out import load
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
def rd(f, k):
    n = lambda x: float(x) if x not in ("", None) and x.lower() != "nan" else np.nan
    q = np.array([(n(r["t_sim_s"]), n(r[k])) for r in csv.DictReader(open(os.path.join(H, f), encoding="utf-8"))]); return q[np.isfinite(q).all(1)].T
MV, MF = rd("targets_fig3-7b.csv", "Vmax_400kV"), rd("targets_fig1-10.csv", "f_iberia_Hz")
def fall(run):
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t, float) - 12; w = r > 79.5; r = r[w]; n = max(1, int(round(.06 / np.median(np.diff(r))))); sm = lambda x: np.convolve(x, np.ones(n) / n, "same")
    v = np.sqrt(sm(sum(np.asarray(c[f"V_CAR[{i}]"], float)[w] ** 2 for i in (1, 2, 3)))); W = np.array([np.asarray(c[k], float)[w] for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")]); W = W * (50 if np.median(W) < 2 else 50 / (100 * np.pi) if np.median(W) > 200 else 1); f = np.median(W, 0)
    e = r[-1] - .05; o = dict(run=run, end=e); rms = lambda x: float(np.sqrt(np.mean(x ** 2))) if len(x) else np.nan
    for k, a in (("V", 80.5), ("Vend", 82.)): g = np.arange(a, min(83.7, e), .01); o[k] = rms(np.interp(g, r, v) - np.interp(g, *MV))
    g = np.arange(80.5, min(MF[0][-1], e), .01); o["f"] = rms(np.interp(g, r, f) - np.interp(g, *MF)); o["bias"] = float(np.mean(np.interp(np.arange(81.6, min(82.5, e), .01), r, v) - np.interp(np.arange(81.6, min(82.5, e), .01), *MV)))
    if e > 84: g = np.arange(82.5, 83.7, .01); s = np.arange(0, e - 83.7, .02); q = [rms(np.interp(g + x, r, v) - np.interp(g, *MV)) for x in s]; o["lag"], o["own"] = float(s[np.argmin(q)]), min(q)
    o["x"] = [float(np.interp(x, r, v)) if x < e else np.nan for x in (82, 82.5, 83, 83.5, 83.7)]; return o
if __name__ == "__main__":
    print("measured".ljust(20), " " * 45, *(f"{np.interp(x, *MV):6.0f}" for x in (82, 82.5, 83, 83.5, 83.7)), "\nrun                   end    V fall  V from 82  f [Hz]  bias    lag   own | V at 82 82.5 83 83.5 83.7")
    with ProcessPoolExecutor(5) as ex:
        for o in ex.map(fall, sys.argv[1:]): print(f"{o['run']:20s} {o['end']:5.1f} {o['V']:7.1f} {o['Vend']:9.1f} {o['f']:7.2f} {o['bias']:+6.1f} {o.get('lag', np.nan):6.2f} {o.get('own', np.nan):5.1f} |", *(f"{x:6.0f}" for x in o["x"]), flush=True)
