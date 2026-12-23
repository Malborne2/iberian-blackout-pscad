r"""Screen r 55-66 dip levers in the swing model (RUNLOG S36 sec 18): predicted PSCAD = PSCAD record + (twin variant - twin base).

usage: python iberia_eq\pscad\dip_twin_screen.py <B2 run> <base dump.npz> <variant dump.npz> [...] [--fig out.png]
Carmona: PSCAD V_CAR (0.1 s rms mean) + delta of the twin's SE bus (Carmona's 400 kV area); Iberian f: PSCAD SyncUnit median + delta of
mod_fIb; France tie PFR + delta of mod_tieAC. Scored as ce_probe_score against [FR] Fig 1-8 (carmona_ref) and Fig 1-10:
CAR rms / mean / min over r 56-65, f rms r 55-66, f min r 57-60 (report 49.952), tie step r 57.2-60.
A delta method: it moves the PSCAD record by what the lever changes in the twin, so the twin's own offset (2-3 kV) cancels.
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from legacy_out import load
import carmona_ref as CRF
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("base"); ap.add_argument("vars", nargs="+"); ap.add_argument("--fig"); A = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")))
p = sorted((float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in rows if q["f_iberia_Hz"]); TI, VI = np.array(p).T
TC, VC = (np.asarray(x) for x in CRF.fig18())
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2"); r = t - 12; dt = t[1] - t[0]
def sm(x, w): n = max(1, int(w / dt)); return np.convolve(np.pad(x, (n, n), "edge"), np.ones(n) / n, "same")[n:-n]
car = sm(np.sqrt(sum(c[f"V_CAR[{i}]"] ** 2 for i in (1, 2, 3))), 0.1)
ws = sorted(k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")); ce = [k for k in ws if abs(np.median(c[k.replace("Wspd", "POUT")])) < 0.05]
fi = np.median(np.array([sm(c[k], 0.2) for k in ws if k not in ce]) / (2 * np.pi), axis=0); pf = sm(c["PFR"], 0.2)
B = np.load(A.base); keep = (r >= B["t"][0]) & (r <= B["t"][-1]); r, car, fi, pf = r[keep], car[keep], fi[keep], pf[keep]
def dl(d, k): return np.interp(r, d["t"], d[k]) - np.interp(r, B["t"], B[k])
def score(cv, fv, pv, nm):
    m = (r >= 56) & (r <= 65); e = cv[m] - np.interp(r[m], TC, VC); mf = (r >= 55) & (r <= 66); ef = fv[mf] - np.interp(r[mf], TI, VI)
    w = (r >= 57.2) & (r <= 60); dP = pv[w] - pv[np.argmin(abs(r - 57.0))]
    print(f"{nm:28s} CAR r56-65 rms {np.sqrt(np.mean(e ** 2)):.2f} mean {e.mean():+.2f} min {e.min():+.1f} kV | f rms {1000 * np.sqrt(np.mean(ef ** 2)):.1f} mHz "
          f"min {fv[(r >= 57) & (r <= 60)].min():.4f} | PFR step {dP[np.argmax(abs(dP))]:+.0f} MW")
    return cv, fv, pv
R = {"PSCAD " + A.run: score(car, fi, pf, "PSCAD " + A.run)}
for v in A.vars:
    d = np.load(v); nm = os.path.basename(v).replace(".npz", "")
    R[nm] = score(car + dl(d, "mod_SE"), fi + dl(d, "mod_fIb"), pf + dl(d, "mod_tieAC"), nm)
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    ax[0].plot(TC, VC, "r", lw=2.5, label="Report Fig 1-8 (Carmona)"); ax[1].plot(TI, VI, "r", lw=2.5, label="Report Fig 1-10 (Iberia)")
    for nm, (cv, fv, pv) in R.items(): ax[0].plot(r, cv, lw=1, label=nm); ax[1].plot(r, fv, lw=1, label=nm)
    ax[0].set_ylabel("Carmona 400 kV [kV]"); ax[1].set_ylabel("Iberian f [Hz]"); ax[1].set_xlabel("report time r [s]")
    ax[0].set_xlim(55, 66); ax[0].set_ylim(412, 430); ax[1].set_ylim(49.92, 49.99)
    for a in ax: a.legend(fontsize=7, ncol=2); a.grid(alpha=0.3)
    ax[0].set_title(f"r 55-66 dip levers screened in the swing model (delta on PSCAD {A.run})"); fig.tight_layout(); fig.savefig(A.fig, dpi=110); print("figure", A.fig)
