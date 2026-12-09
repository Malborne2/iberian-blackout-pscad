r"""CE equivalent inertia / primary response that the report's own measurements imply (RUNLOG S34 sec 2, agent claude-main).

usage: python iberia_eq\pscad\ce_fit.py [--from 76.0 --to 80.2] [--run v26c4tc]
CE as one aggregate: 2 KE / f0 d(df)/dt = -dP_exp(t) - K df(t) (governor / load response as a first-order droop with lag Tg),
dP_exp = change of CE export to Iberia since --from = -(change of Fig 4-91 net exchange, Spain export > 0) [FR-dig], measured
df = Fig 1-10 f_CE - its value at --from. Least-squares fit of KE [GWs] and K [GW/Hz] (Tg on a grid). With --run the same fit on
the PSCAD record's CE units (CEW + CEE speed, tie PFR + HVDC) gives the model's effective values, i.e. how far the CE equivalent is
from what the report measured. Model CE equivalent (rms/v6j_x16_params.json): 2 x 50 GVA, H 5.84 / 4.2 s -> KE 502 GWs,
Kgov 40 / 3 pu, GovLim 6 %.
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("--from", dest="r0", type=float, default=76.0); ap.add_argument("--to", dest="r1", type=float, default=80.2)
ap.add_argument("--run"); A = ap.parse_args()
def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    pts = sorted((float(r_["t_sim_s"]), float(r_[col])) for r_ in rows if r_.get(col) not in ("", None) and r_["t_sim_s"])
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
t = np.arange(A.r0, A.r1, 0.01)
def fit(t, dP, df, label):
    best = None
    for Tg in (0.5, 1.0, 2.0, 4.0, 8.0):
        g = np.zeros_like(df)                                    # lagged df for the droop term
        for j in range(1, len(t)): g[j] = g[j - 1] + (df[j - 1] - g[j - 1]) * (t[j] - t[j - 1]) / Tg
        dfdt = np.gradient(df, t)
        # 2 KE / 50 * dfdt + K g = -dP   (GW, Hz): linear in (KE, K)
        M = np.vstack([2.0 / 50.0 * dfdt, g]).T; b = -dP
        x, *_ = np.linalg.lstsq(M, b, rcond=None); res = np.sqrt(np.mean((M @ x - b) ** 2))
        # forward simulation with the fit, to judge it on df itself
        sim = np.zeros_like(df); gg = 0.0
        for j in range(1, len(t)):
            d_ = t[j] - t[j - 1]; gg += (sim[j - 1] - gg) * d_ / Tg
            sim[j] = sim[j - 1] + d_ * (-dP[j - 1] - x[1] * gg) / (2 * x[0] / 50.0) if x[0] > 0 else np.nan
        e = np.sqrt(np.nanmean((sim - df) ** 2))
        if best is None or e < best[0]: best = (e, Tg, x, sim)
    e, Tg, x, sim = best
    print(f"{label:28s}: KE {x[0]:7.0f} GWs, K {x[1]:6.1f} GW/Hz, Tg {Tg:3.1f} s | df fit rms {1000 * e:4.1f} mHz; "
          f"df at r {A.r1:.1f}: {1000 * df[-1]:+5.0f} mHz, dP {dP[-1]:+5.2f} GW")
    return x
fx, fy = ref("fig1-10", "f_CE_Hz"); ex, ey = ref("fig4-91", "P_pmu_MW")
fce = np.interp(t, fx, fy); exch = np.interp(t, ex, ey)
dP_rep = -(exch - exch[0]) / 1000.0                            # GW: CE -> Iberia export change (Iberian import rise)
fit(t, -dP_rep * -1.0 * -1.0, fce - fce[0], "report (Fig 1-10, Fig 4-91)") if False else None
fit(t, dP_rep, fce - fce[0], "report (Fig 1-10 / 4-91)")
if A.run:
    from legacy_out import load
    from hvdc_model import hvdc_mw
    tt, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = tt - 12.0
    sys.argv = ["slip_centre_op.py", A.run, "--work", os.path.join(os.environ.get("PSCAD_WORK", r"C:\PSCAD_work"), A.run[:-1]), "--at", "79.6", "--lf2"]
    import importlib; S = importlib.import_module("slip_centre_op")
    ce = [i for i, d, p0, sb, b in S.units if b in ("CEW", "CEE")]
    f_m = np.interp(t, r, np.mean([c[i + ":Wspd"] for i in ce], axis=0) / (2 * np.pi))
    n = 20; sm = lambda x: np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
    ex_m = np.interp(t, r, sm(c["PFR"]) + hvdc_mw(tt, c))
    fit(t, -(ex_m - ex_m[0]) / 1000.0, f_m - f_m[0], f"model {A.run} (CEW+CEE)")
