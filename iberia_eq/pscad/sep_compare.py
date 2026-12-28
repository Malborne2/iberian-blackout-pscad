"""Second swing and separation from France: runs against the measurement (RUNLOG sec 68, agent claude-paper). Exchange, mean frequency of the Iberian units, renewable output lost, tie opening.
usage: (PSCAD_RUNS, PSCAD_CASES set) sep_compare.py <run> ..."""
import os, re, sys, numpy as np; import swing_free as sf, swing_free_pred as p; from concurrent.futures import ProcessPoolExecutor; from legacy_out import load
g = np.array([77.5, 78.5, 79, 79.5, 80, 80.25, 80.5, 80.75, 81, 81.25, 81.5, 81.75, 82, 82.3])
def one(run):
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; w = os.path.join(os.environ["PSCAD_CASES"], sf.case_of(run), "v2.gf81_x86"); f = re.sub(r"&\s*\n\s*&", "", open(w + "/Main.f", encoding="latin-1").read()); ci = {}
    for m in re.finditer(r'name="[^"]*?((?:SyncUnit|RES_Plant)\(\d+\))[^"]*"[^>]*?index="(\d+)"', open(os.path.join(os.environ["PSCAD_RUNS"], run, "v2.infx"), encoding="latin-1").read()): ci[m[1]] = min(int(m[2]), ci.get(m[1], 10 ** 9))
    od = lambda d: sorted((u for u in ci if u.startswith(d + "(")), key=ci.get); cl = lambda n: [[z.strip() for z in x.split(",")] for x in re.findall(rf"CALL {n}\((.*?)\)\s*\n", f, flags=re.S)]
    k = np.ones(40) / 40; P = sum((c[u + ":VD"] * c[u + ":ID"] + c[u + ":VQ"] * c[u + ":IQ"]) * sf.fl(a[3]) for u, a in zip(od("RES_Plant"), cl("RES_PlantDyn"))); P = np.convolve(P, k, "same"); ls = P[abs(r - 76.2) < .02].mean() - P
    U = [(u, sf.fl(a[1]), sf.fl(a[5])) for u, a in zip(od("SyncUnit"), cl("SyncUnitDyn")) if a[0] not in ("RT_17", "RT_18", "RT_9")]; fr = sum(c[u + ":Wspd"] * s * h for u, s, h in U) / sum(s * h for _, s, h in U) / (2 * np.pi)
    y = np.convolve(c["PFR"], k, "same"); b = [(n, round(float(r[np.flatnonzero((np.abs(np.asarray(c[n]) - c[n][np.searchsorted(r, 76.3)]) > .5) & (r > 76.3))[0]]), 3)) for n in c if n.startswith("BRK") and ((np.abs(np.asarray(c[n]) - c[n][np.searchsorted(r, 76.3)]) > .5) & (r > 76.3)).any()]
    return "\n".join([run, "  P    " + " ".join(f"{np.interp(x, r, y):6.0f}" for x in g), "  f    " + " ".join(f"{np.interp(x, r, fr):6.2f}" for x in g), "  loss " + " ".join(f"{np.interp(x, r, ls):6.0f}" for x in g), f"  breakers {b}"])
if __name__ == "__main__":
    F1, F6 = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7a.csv"); ok = np.isfinite(F1["P_pmu_MW"]); q = np.isfinite(F6["cum_imbalance_MW"]); a, b = F6["t_sim_s"][q], F6["cum_imbalance_MW"][q]
    print("measured\n  r    " + " ".join(f"{x:6.2f}" for x in g)); print("  P    " + " ".join(f"{np.interp(x, F1['t_sim_s'][ok], F1['P_pmu_MW'][ok]) - 1000:6.0f}" for x in g)); print("  loss " + " ".join(f"{np.interp(x, a, b) - np.interp(76.2, a, b):6.0f}" for x in g)); print("columns", list(F1.keys()) if hasattr(F1, "keys") else F1.dtype.names)
    with ProcessPoolExecutor(3) as ex: [print(x, flush=True) for x in ex.map(one, sys.argv[1:])]
