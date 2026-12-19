r"""Is the missing Iberia-CE slip the cause of the ~1 s lag of a run? (RUNLOG S34b sec 46, agent claude-main)

usage: python iberia_eq/pscad/ce_slip_verify.py <run>:<label> [...] --out figs_s34/x.png [--hvdc 1000]
Panels vs the report: (1) rotor-speed frequency of CEW and the Iberian machines' mean, report f_iberia / f_CE (Fig 1-10);
(2) AC tie France-Spain P (PFR, import < 0) vs [FR] Fig 4-91 P_pmu - HVDC; (3) Iberia - CEW rotor angle (integrated speed
difference, deg; > 180 = slip). Prints the same quantities at report times.
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
import re
WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
def umap(work):
    """SyncUnit(n) -> (P0, Sbase): v2.map first-appearance order = Main.f SyncUnitDyn call order (as q_hold_check.umap)."""
    bf = os.path.join(WK, work, "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
    return {u: (float(v[5]), float(v[0])) for u, v in zip(order, cl)}
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); D = os.path.join(HERE, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--hvdc", type=float, default=1000.0)
A = ap.parse_args()
def ref(fn, col):
    R = [(float(r["t_sim_s"]), float(r[col])) for r in csv.DictReader(open(os.path.join(D, fn), encoding="utf-8")) if r.get(col)]
    return np.array(R).T
fI, fC, pT = ref("targets_fig1-10.csv", "f_iberia_Hz"), ref("targets_fig1-10.csv", "f_CE_Hz"), ref("targets_fig4-91.csv", "P_pmu_MW")
pT[1] -= A.hvdc
fig, ax = plt.subplots(3, 1, figsize=(10, 10), sharex=True)
ax[0].plot(*fI, color="k", lw=2.2, label="report f Iberia"); ax[0].plot(*fC, color="k", ls="--", lw=1.8, label="report f CE")
ax[1].plot(*pT, color="k", lw=2.2, label="report AC tie (Fig 4-91 - HVDC)")
TS = (79.0, 79.62, 80.0, 80.3, 80.5, 80.8, 81.0, 81.4)
for spec in A.runs:
    run, lab = spec.split(":", 1); wk = run[:-1]; t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12
    W = {k.split(":")[0]: np.asarray(c[k]) / (2 * np.pi) for k in c if k.endswith(":Wspd") and k.startswith("SyncUnit")}
    P = {u: np.asarray(c[u + ":POUT"]) for u in W}
    n = min(len(r), *map(len, W.values())); r = r[:n]
    # CEW = the 50 GVA unit importing about -795 MW-ish at start (most negative mean POUT among the two 50 GVA units is not robust):
    # take the two units with the largest |mean speed - Iberia| stiffness proxy = the ones whose POUT magnitude is largest at start
    um = umap(wk)                                                           # SyncUnit(n) -> (P0, Sbase) of the run's own build
    ce = [u for u in W if um.get(u, (None,))[0] == -795.0]                  # CEW (50 GVA, P0 -795); CEE has P0 0
    ib = [u for u in W if um.get(u, (None, 0))[1] < 10000 and um[u][0] != 4033.4 and 45 < W[u][:n][np.searchsorted(r, 80.0)] < 51]
    fce = W[ce[0]][:n] if ce else np.full(n, np.nan); fib = np.mean([W[u][:n] for u in ib], axis=0)
    dt = np.diff(r, prepend=r[0]); ang = np.cumsum((fib - fce) * dt) * 360.0; ang -= ang[np.searchsorted(r, 76.5)]
    pfr = np.asarray(c["PFR"])[:n] if "PFR" in c else np.full(n, np.nan)
    ln, = ax[0].plot(r, fib, lw=1.3, label=f"{lab}: Iberia units mean"); ax[0].plot(r, fce, color=ln.get_color(), ls="--", lw=1.1, label=f"{lab}: CE unit {ce[:1]}")
    ax[1].plot(r, pfr, color=ln.get_color(), lw=1.3, label=lab); ax[2].plot(r, ang, color=ln.get_color(), lw=1.3, label=lab)
    print(f"{run}: CE unit {ce}, {len(ib)} Iberian units")
    print("   r     fIb   fIb_rep  fCE   fCE_rep |  PFR  rep  | angle deg")
    for x in TS:
        k = np.searchsorted(r, x)
        print(f"  {x:5.2f} {fib[k]:6.3f} {np.interp(x, *fI):6.3f}  {fce[k]:6.3f} {np.interp(x, *fC) if fC[0][0] <= x else np.nan:6.3f} | {pfr[k]:6.0f} {np.interp(x, *pT):6.0f} | {ang[k]:6.0f}")
ax[2].axhline(180, color="grey", ls=":"); ax[2].set_ylabel("Iberia - CE angle (deg)")
ax[0].set_ylabel("Hz (rotor speed)"); ax[0].set_ylim(47.8, 50.1); ax[1].set_ylabel("AC tie MW (import < 0)"); ax[2].set_xlabel("r = s after 12:32:00")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=7, loc="lower left")
ax[0].set_xlim(78, 82.5); ax[0].set_title("Iberia vs CE: frequency, AC tie, angle (model vs report)")
plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
