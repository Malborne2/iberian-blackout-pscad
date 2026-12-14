r"""CE slow stiffness fitted on a PSCAD pre-event record (RUNLOG S34c sec 50, agent claude-main).

usage: python iberia_eq/pscad/ce_slow_fit.py --rec v35cesxb1 --prev v35cesb1 --work v35ces [--win 0.5 54.5] [--out figs_s34/ce_slow_fit.png]
1. Units of the record are mapped to the build map of --work (the record made by --work's last build, --prev; if it starts from the same snapshot, both starts are compared) by state continuity at the
   snapshot handover (q_hold_check method); Sbase and H from Main.f (SyncUnitDyn arg 1 / 5, PumpUnitDyn arg 2 / 6).
2. Swing balance of the whole AC system: sum S_i (TMECH_i - POUT_i) = M d(df)/dt, M = sum 2 H_i S_i / f0. The electrical side
   E(t) = sum S_i POUT_i is the disturbance (taken as exogenous). Governors: dPm_i = S_i DPGOV_i.
3. Reduced model: M d(df)/dt = -dE(t) + dPm_ib(t) + G_W + G_E, the CE governors Kgov S / f0 df through 1/(1 + s Tgov) (the build's
   structure); the Iberian governors as one lag fitted on the record. Validated by replaying the record's own CE values, then
   swept over CE-East Kgov / Tgov against [FR] 3.1.2.1.2 (49.98 Hz by 12:32:55 = r 55).
Frequency = mean machine speed (Wspd / 2 pi), so no PMU ripple.
"""
import argparse, os, re, sys
import numpy as np
from scipy.optimize import linear_sum_assignment, least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--prev", required=True); ap.add_argument("--work", required=True)
ap.add_argument("--win", type=float, nargs=2, default=[0.5, 54.5]); ap.add_argument("--out"); A = ap.parse_args()
F0 = 50.0
def build_map(work):
    bf = os.path.join(WK, work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read()
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); out = {}
    for kind, sb_i, h_i in (("SyncUnit", 0, 4), ("PumpUnit", 1, 5)):
        order = []
        for x in re.findall(rf'Path="Main.0..({kind}.\d+.):', mp):
            if x not in order: order.append(x)
        cl = [[v.strip() for v in a.split(",")] for a in re.findall(rf"CALL {kind}Dyn.(.*?).\s*\n", fs, flags=re.S)][:len(order)]
        for u, v in zip(order, cl): out[u] = (float(v[sb_i]), float(v[h_i]))
    return out
t0, c0 = load(os.path.join(RUNS, A.prev), "v2"); t1, c1 = load(os.path.join(RUNS, A.rec), "v2"); M0 = build_map(A.work)
def st(t, c, u, te, side):
    qs = ("POUT", "TMECH", "Wspd"); n = min(len(t), *(len(c[f"{u}:{q}"]) for q in qs))
    m = (t[:n] > te - 0.05) & (t[:n] <= te) if side < 0 else (t[:n] >= te) & (t[:n] < te + 0.05)
    return np.array([np.mean(np.asarray(c[f"{u}:{q}"][:n])[m]) for q in qs])
units = lambda c: sorted({x.split(":")[0] for x in c if x.endswith(":TMECH")})
u0, u1 = units(c0), units(c1); te = t1[0] + 0.01
side0 = +1 if abs(t0[0] - t1[0]) < 0.05 else -1                              # same start snapshot: compare both starts
te0 = t0[0] + 0.01 if side0 > 0 else te
cost = np.array([[np.abs(st(t0, c0, a, te0, side0) - st(t1, c1, b, te, +1)).sum() if a.split("(")[0] == b.split("(")[0] else 1e9 for b in u1] for a in u0])
ri, ci = linear_sum_assignment(cost); MAP = {u1[j]: M0[u0[i]] for i, j in zip(ri, ci) if u0[i] in M0}
print(f"{len(MAP)} units mapped (max mismatch {cost[ri, ci].max():.4f})")
r = t1 - 12; m = (r >= A.win[0]) & (r <= A.win[1]); rr = r[m]
S = lambda u, q: np.asarray(c1[f"{u}:{q}"])[:len(r)][m]
Mtot = sum(2 * h * sb / F0 for sb, h in MAP.values())                                   # MW s / Hz
w = sum(S(u, "Wspd") * sb * h for u, (sb, h) in MAP.items()) / sum(sb * h for sb, h in MAP.values()) / (2 * np.pi)  # inertia-weighted Hz
df = w - F0
CE = [u for u, (sb, h) in MAP.items() if sb >= 40000]                                   # CEW, CEE (50 GVA)
cew, cee = sorted(CE, key=lambda u: np.mean(S(u, "POUT")))                               # CEW imports (POUT < 0)
E = sum(S(u, "POUT") * sb for u, (sb, h) in MAP.items()); dE = E - E[0]
Pm_ib = sum(S(u, "DPGOV") * sb for u, (sb, h) in MAP.items() if u not in CE if f"{u}:DPGOV" in c1); Pm_ib -= Pm_ib[0]
G_rec = {u: S(u, "DPGOV") * MAP[u][0] for u in CE}
acc = sum((S(u, "TMECH") - S(u, "POUT")) * sb for u, (sb, h) in MAP.items())
print(f"M {Mtot/1000:.1f} GWs/Hz; record df {df[0]*1000:.1f} -> {df[-1]*1000:.1f} mHz; dE {dE[-1]:.0f} MW; Iberian gov {Pm_ib[-1]:.0f} MW; "
      f"CEW gov {G_rec[cew][-1]-G_rec[cew][0]:.0f} MW, CEE gov {G_rec[cee][-1]-G_rec[cee][0]:.0f} MW; balance residual "
      f"{np.sqrt(np.mean((acc - Mtot * np.gradient(df, rr))**2)):.0f} MW rms")
dt = np.median(np.diff(rr))
# Iberian governors as one first-order lag of df: fit gain / lag on the record
def lagsim(K, T, x):
    y = np.zeros_like(x); 
    for i in range(1, len(x)): y[i] = y[i - 1] + dt * (K * x[i - 1] - y[i - 1]) / T
    return y
fit = least_squares(lambda p: lagsim(-p[0], p[1], df - df[0]) - Pm_ib, [5000.0, 5.0], bounds=([0, 0.2], [1e6, 120]))
Kib, Tib = fit.x; print(f"Iberian governors: {Kib/1000:.2f} GW/Hz, lag {Tib:.1f} s (rms {np.sqrt(np.mean(fit.fun**2)):.0f} MW)")
def sim(KgE, TgE, KgW=1.76, TgW=8.0, SE=50000.0, SW=50000.0):
    """df(t) for CE governors Kgov (pu/pu on S) through 1/(1 + s Tgov); starting state = the record's at win[0]."""
    x = df[0]; gW = G_rec[cew][0]; gE = G_rec[cee][0]; gI = 0.0; out = np.zeros_like(df); out[0] = x
    g0 = gW + gE
    for i in range(1, len(rr)):
        gI += dt * (-Kib * (x - df[0]) - gI) / Tib
        gW += dt * (-KgW * SW / F0 * x - gW) / TgW; gE += dt * (-KgE * SE / F0 * x - gE) / TgE
        x += dt * (-dE[i - 1] + gI + (gW + gE - g0)) / Mtot; out[i] = x
    return out
base = sim(38.24, 30.0)
print(f"replay with the build's CE (KgE 38.24, TgE 30): df end {base[-1]*1000:.1f} mHz vs record {df[-1]*1000:.1f}; rms {np.sqrt(np.mean((base-df)**2))*1000:.1f} mHz")
print("sweep CE-East: f at r 20 / 40 / 54 (report ~49.99 / ~49.98 / 49.98)")
res = []
for KgE in (13.24, 38.24, 60.0, 80.0):
    for TgE in (2.0, 5.0, 8.0, 15.0, 30.0):
        y = sim(KgE, TgE) + F0; f = [float(np.interp(x, rr, y)) for x in (20, 40, 54)]; res.append((KgE, TgE, f))
        print(f"  Kgov_E {KgE:6.2f} Tgov_E {TgE:5.1f}:  " + " / ".join(f"{v:.3f}" for v in f) + f"   (static total {(KgE+1.76)*50/F0:.0f} GW/Hz)")
if A.out:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5)); ax.plot(rr, df + F0, "k", lw=2, label=f"PSCAD {A.rec} (mean speed)")
    ax.plot(rr, base + F0, "k:", lw=1.3, label="reduced model, build CE (38.24 / 30 s)")
    for KgE, TgE in ((38.24, 8.0), (38.24, 5.0), (60.0, 8.0), (13.24, 8.0)): ax.plot(rr, sim(KgE, TgE) + F0, lw=1.2, label=f"CE-East Kgov {KgE:g} / Tgov {TgE:g} s")
    ax.plot([55], [49.98], "rs", ms=8, label="[FR] 3.1.2.1.2: 49.98 Hz by 12:32:55"); ax.axhline(50.0, color="grey", lw=0.6)
    ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("Hz"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    ax.set_title("Pre-event frequency: CE-East governor needed for the report's 49.98 Hz"); plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
