r"""Two-area Iberia - CE slip model calibrated on PSCAD stage-C records (RUNLOG S32 sec 29, agent claude-mac).

usage: python iberia_eq/pscad/twoarea_slip.py <run> [<run> ...] [--from 78.5] [--out <txt>]
Why: fullnet_swing.py follows the PSCAD records to r ~79.5 but slips 0.8-1.3 s early (sec 29); this asks whether the slip time
is set by a few lumped quantities that PSCAD records themselves can calibrate.
Per record (PSCAD_RUNS):
  w_I  Iberian speed: inertia-weighted mean of the Iberian SyncUnits (H x Sbase from Main.f of the build), pumps / CE / Morocco out;
  w_C  CEW speed;  d = integral of (w_C - w_I) from r --from (rad);  P_tie = -PFR (import into Spain, MW, as recorded);
  A_I  Iberian accelerating power without the tie: 2 H_I S_I dw_I/dt - P_tie  (MW; generation - load - losses, from the record).
Tie law fitted on all records together over r --from .. first d > 150 deg:  P_tie = (a + b (V_FR V_N / V0^2 - 1)) sin(d + d0_run),
d0_run = the run's angle at --from (from asin of P_tie / a there).
Replay test (leave-one-out): integrate  2 H_I S_I dw_I/dt = A_I(t) + P_tie(d),  2 H_C S_C dw_C/dt = A_C(t) - P_tie(d)
from r --from with the recorded A_I / A_C and the law fitted WITHOUT that run; slip time = first d > 180 deg vs the record's own.
If this reproduces the records, the slip time is a function of A_I(t) (the cascade, which fullnet does model) and the fitted tie law.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--from", dest="x0", type=float, default=78.5)
ap.add_argument("--to", type=float, default=83.0); ap.add_argument("--out"); ap.add_argument("--debug", action="store_true"); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"); WORK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work")
W0 = 2 * np.pi * 50

def hs_map(build):                                               # SyncUnit / PumpUnit H and Sbase in Main.f CALL order (as fullnet_swing)
    bf = os.path.join(WORK, build, "v2.gf81_x86"); fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    out = []
    for d, a in re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((.*?)\)\s*\n", fs, flags=re.S):
        v = [x.strip() for x in a.split(",")]; o = next(i for i, z in enumerate(v) if re.match(r"-?[\d.]", z))   # first number = Sbase (RT_n / breaker names may lead)
        out.append((d, float(v[o + 4]), float(v[o]), float(v[o + 5]) if d == "SyncUnit" else None))
    return out

def lp(x, n=40): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")

def extract(run):
    t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12; m = (r >= A.x0 - 0.2) & (r <= A.to); r = r[m]; dt = r[1] - r[0]
    hs = hs_map(re.sub(r"(c|c1|c2)$", "", run)); syn = [x for x in hs if x[0] == "SyncUnit"]
    mp = open(os.path.join(WORK, re.sub(r"(c|c1|c2)$", "", run), "v2.gf81_x86", "v2.map"), encoding="latin-1").read()
    units = list(dict.fromkeys(re.findall(r"(SyncUnit\(\d+\)):", mp)))   # v2.map order = CALL order (2026-12-27: was sorted by number = wrong machines)
    if len(units) != len(syn): sys.exit(f"{run}: {len(units)} SyncUnit records vs {len(syn)} CALLs")
    ib, ce = [], None
    for u, (d, H, Sb, P0) in zip(units, syn):
        if P0 == -795.0: ce = (u, H, Sb)                         # CEW (P0 -795 MW on 50 GVA); CEE (P0 0) left as the remote CE
        elif Sb >= 20000 or P0 is None or P0 == 4033.4: continue       # CEE; Morocco (2026-12-27)
        else: ib.append((u, H, Sb))
    HS_I = sum(H * Sb for _, H, Sb in ib)
    wI = sum(H * Sb * c[u + ":Wspd"][m] for u, H, Sb in ib) / HS_I / W0
    wC = c[ce[0] + ":Wspd"][m] / W0; HS_C = ce[1] * ce[2]
    Pt = -lp(c["PFR"][m])                                       # import into Spain [MW] (PFR > 0 = export at FR)
    vfr = lp(np.sqrt(sum(c[f"V_FR[{i}]"][m] ** 2 for i in (1, 2, 3)) / 1.5)); vn = lp(np.sqrt(sum(c[f"V_N[{i}]"][m] ** 2 for i in (1, 2, 3)) / 1.5))
    AI = 2 * HS_I * np.gradient(lp(wI), dt) - Pt                # [MW]: Iberian accelerating power without the tie
    AC = 2 * HS_C * np.gradient(lp(wC), dt) + Pt
    k0 = np.searchsorted(r, A.x0); d = np.zeros_like(r); d[k0:] = np.cumsum((wC - wI)[k0:] * W0 * dt)
    j = np.flatnonzero(d > np.pi); ts = r[j[0]] if len(j) else None
    return dict(r=r, wI=wI, wC=wC, Pt=Pt, V=vfr * vn, AI=AI, AC=AC, d=d, k0=k0, ts=ts, HS_I=HS_I, HS_C=HS_C, dt=dt)

if A.debug:
    for run in A.runs:
        x = extract(run); r = x["r"]; print(run, "HS_I", round(x["HS_I"]), "HS_C", round(x["HS_C"]), "ts", x["ts"])
        for t0 in np.arange(A.x0, A.to, 0.5):
            j = np.searchsorted(r, t0); print(f"  r {t0:.1f} wI {x['wI'][j]*50:.3f} wC {x['wC'][j]*50:.3f} d {np.degrees(x['d'][j]):6.0f} Pt {x['Pt'][j]:6.0f} V {x['V'][j]:.4g} AI {x['AI'][j]:7.0f}")
    sys.exit(0)
R = {}
for run in A.runs:
    try: R[run] = extract(run)
    except Exception as e: print(f"{run}: skipped ({e})")
V0 = np.mean([R[k]["V"][R[k]["k0"]] for k in R])

def fit(keys):                                                   # P_tie = (a + b (V/V0 - 1)) sin(d + d0): a, b by least squares, d0 per run
    best = None
    for a_try in np.linspace(2000, 12000, 101):
        X, y = [], []
        for k in keys:
            x = R[k]; k0 = x["k0"]; s0 = np.clip(x["Pt"][k0] / a_try, -0.99, 0.99); d0 = np.arcsin(s0)
            j1 = k0 + (np.flatnonzero(x["d"][k0:] > np.radians(150))[0] if (x["d"][k0:] > np.radians(150)).any() else len(x["d"]) - k0 - 1)
            sl = slice(k0, j1); sn = np.sin(x["d"][sl] + d0); X.append(np.c_[sn, (x["V"][sl] / V0 - 1) * sn]); y.append(x["Pt"][sl])
        X = np.vstack(X); y = np.concatenate(y); co, *_ = np.linalg.lstsq(X, y, rcond=None); e = np.sqrt(np.mean((X @ co - y) ** 2))
        if best is None or e < best[2]: best = (a_try, co, e)
    return best

def replay(x, law):
    a_try, (a, b), _ = law; k0 = x["k0"]; r = x["r"]; dt = x["dt"]
    d0 = np.arcsin(np.clip(x["Pt"][k0] / a_try, -0.99, 0.99)); wI, wC = x["wI"][k0], x["wC"][k0]; d = 0.0
    for k in range(k0, len(r)):
        P = (a + b * (x["V"][k] / V0 - 1)) * np.sin(d + d0)
        wI += dt * (x["AI"][k] + P) / (2 * x["HS_I"]); wC += dt * (x["AC"][k] - P) / (2 * x["HS_C"]); d += (wC - wI) * W0 * dt
        if d > np.pi: return r[k]
    return None

lines = [f"twoarea_slip.py (S32 sec 29): tie law P_tie = (a + b (V_FR V_N / V0^2 - 1)) sin(d + d0), fitted r {A.x0}..d 150 deg; "
         f"replay from r {A.x0} with the recorded A_I / A_C; slip = d > 180 deg (CEW vs inertia-weighted Iberia)"]
law_all = fit(list(R)); lines.append(f"all runs: a {law_all[1][0]:.0f} MW, b {law_all[1][1]:.0f} MW, rms {law_all[2]:.0f} MW (amplitude scan {law_all[0]:.0f})")
lines.append(f"{'run':20s} {'record':>7s} {'replay(all)':>11s} {'leave-one-out':>13s}")
for k in R:
    loo = fit([q for q in R if q != k]) if len(R) > 2 else law_all
    f = lambda v: f"{v:.2f}" if v else "  -  "
    lines.append(f"{k:20s} {f(R[k]['ts']):>7s} {f(replay(R[k], law_all)):>11s} {f(replay(R[k], loo)):>13s}")
txt = "\n".join(lines); print(txt)
if A.out: open(A.out, "w", encoding="utf-8").write(txt + "\n")
