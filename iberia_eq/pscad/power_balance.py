r"""Iberian active-power balance of a stage-C run, second by second, against the report (Option A offline step; RUNLOG S32,
agent claude-mac). Question: where does the RES power lost after r 76.2 go, and why does the model need ~2x the report's loss
for the report's frequency path (S31 sec 122)?

usage: python iberia_eq/pscad/power_balance.py <run> [<run> ...] [--at 76.5 77 ... ] [--t0 12]
Changes from r 76.2 (20-sample means), MW, + = more supply to Iberia:
  RESlost   RES_Plant P lost ((VD ID + VQ IQ) x Sbase, as res_budget.py)
  inert     Iberian synchronous generators, electrical minus mechanical power change (sum (POUT - TMECH) x Sbase): kinetic
            energy released (S33 sec 16: pump motors moved to 'pump'; before, pump shedding was hidden in this column)
  gov       Iberian units' mechanical power change (TMECH x Sbase; governors + scheduled trips)
  pump      pump load shed: PumpUnit electrical POUT change (less pumping = + supply; tripped motors -> 0). Before S33 sec 16
            this column was the motors' mechanical load TMECH (constant), so it read 0 while the pumps were shed
  impFR     net import from France (-(PFR + HVDC), HVDC = 1000 x V^2 / VF^2 x MHV, the build_v2.py law)
  impMA     import from Morocco: Morocco unit POUT change while the tie is closed; +750 after BRKMA (the export stops)
  load      what the Iberian load + losses took extra = RESlost-free balance residual:
            load = inert + gov + pump + impFR + impMA - RESlost   (consumption change; + = consumes more)
  f         Iberian frequency, median Wspd of the Iberian SyncUnits (Hz)
Report row ([FR] digitised): imbalance = Fig 3-7a accumulated (RES / load events) since r 76.2; impFR = -(Fig 4-91 PMU
net exchange) change since r 76.2; f = Fig 1-10 f_iberia; inertia_rep = 2 KE df/dt / f0 with KE 119,474 MWs ([FR] Table 2-4)
(sign: released power +).
Units are identified by P0 as in slip_centre_op.py (CEW -795, CEE 0 are continental Europe; 4033.4 is Morocco).
"""
import argparse, csv, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, WORK
from hvdc_model import hvdc_mw
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--at", type=float, nargs="+", default=[76.5, 77.0, 77.5, 78.0, 78.5, 79.0, 79.25, 79.5, 79.75, 80.0, 80.25, 80.5])
A = ap.parse_args()
R0 = float(os.environ.get("PB_R0", "76.2")); KE = 119474.0   # S36 sec 27: PB_R0 = reference time (57.0 for the Granada event)
D = os.path.join(HERE, "..", "..", "data")


def series(fn, col):
    rows = list(csv.DictReader(open(os.path.join(D, fn), encoding="utf-8")))
    x = np.array([float(r["t_sim_s"]) for r in rows]); y = np.array([float(r[col]) if r[col] else np.nan for r in rows])
    k = ~np.isnan(y); return x[k], y[k]


def m20(x, n=20): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")


rx, ri = series("targets_fig3-7a.csv", "cum_imbalance_MW")
ex, ep = series("targets_fig4-91.csv", "P_pmu_MW")
fx, ff = series("targets_fig1-10.csv", "f_iberia_Hz")
ffs = np.convolve(ff, np.ones(9) / 9, mode="same")                     # light smoothing of the digitised curve before d/dt
print("REPORT  r     | imbalance  impFR   inertia_rep |  f")
for x in A.at:
    imb = np.interp(x, rx, ri) - np.interp(R0, rx, ri) if x <= rx.max() else np.nan
    imp = -(np.interp(x, ex, ep) - np.interp(R0, ex, ep))
    dfdt = (np.interp(x + 0.1, fx, ffs) - np.interp(x - 0.1, fx, ffs)) / 0.2
    print(f"        {x:6.2f} | {imb:9.0f} {imp:7.0f} {-2 * KE * dfdt / 50:11.0f} | {np.interp(x, fx, ff):6.3f}")

for run in A.runs:
    work = os.path.join(WORK, os.environ.get("PB_BUILD") or re.sub(r"(c|c1|c2)$", "", run), "v2.gf81_x86")   # S36 sec 27: PB_BUILD for B-stage records (v68gw4b -> v68gw4)
    mp = open(os.path.join(work, "v2.map"), encoding="latin-1").read()
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(work, "Main.f"), encoding="latin-1").read())
    uord = []
    for x in re.findall(r'Path="Main\(0\)\\((?:Sync|Pump)Unit\(\d+\))', mp):
        if x not in uord: uord.append(x)
    ucall = []
    for d, args in re.findall(r"CALL (SyncUnit|PumpUnit)Dyn\((.*?)\)\s*\n", fs, flags=re.S):
        v = [x.strip() for x in args.split(",")]; o = (0 if d == "SyncUnit" else 1) + (1 if re.match(r"[A-Za-z]", v[0]) else 0)  # S35 sec 7: leading RT_n arg (patch_psslim)
        ucall.append((d, float(v[o]), float(v[o + 5])))
    assert len(uord) == len(ucall)
    rord = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in rord: rord.append(x)
    rsb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - A.t0
    ib = [(i, d, sb, p0) for i, (d, sb, p0) in zip(uord, ucall) if p0 not in (-795.0, 0.0, 4033.4)]
    mor = [(i, sb) for i, (d, sb, p0) in zip(uord, ucall) if p0 == 4033.4]
    S = lambda arr: m20(arr)
    P_res = S(sum((c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * s for i, s in zip(rord, rsb)))
    syn = [(i, sb) for i, d, sb, p0 in ib if d == "SyncUnit"]; pmp = [(i, sb) for i, d, sb, p0 in ib if d == "PumpUnit"]
    Pe_s = S(sum(c[i + ":POUT"] * sb for i, sb in syn)); Pm_s = S(sum(c[i + ":TMECH"] * sb for i, sb in syn))
    Pe_p = S(sum(c[i + ":POUT"] * sb for i, sb in pmp)); Pm_p = S(sum(c[i + ":TMECH"] * sb for i, sb in pmp))
    # Morocco: its load is constant power, so while the tie is closed the import into Spain changes as the Moroccan unit's
    # output; the pre-event export ES -> MA is 750 MW (Fig 2-22 target met by the v2 load flow), so after BRKMA opens the
    # import change is +750 (the export stops)
    Pmor = S(sum(c[i + ":POUT"] * sb for i, sb in mor)); brk = S(c["BRKMA"]) > 0.5
    # HVDC (S33 sec 20 fix): build_v2.py makes it R = 160 ohm x VF_CAT^2 / MHV, VF = meter (20 ms) + realpole (20 ms) clamped
    # 0.5..1.5, so P = 1000 x V^2 / VF^2 x MHV: constant 1,000 MW down to 0.5 pu, then 4,000 x V^2; blocked by MHV at r 83.96,
    # not at BRKFR. (Before: 1000 x (V/V0)^2 x (1 - BRKFR), which understated it during the slip.) |V| = sqrt(va^2+vb^2+vc^2)
    hv = S(hvdc_mw(t, c))
    netx = S(c["PFR"]) + hv
    f = np.median(np.array([c[i + ":Wspd"] for i, _ in syn]), axis=0) / (2 * np.pi)
    d0 = lambda y, x: np.interp(x, r, y) - np.interp(R0, r, y)
    print(f"\n{run}: {len(syn)} Iberian SyncUnits, {len(pmp)} pump motors, {len(rord)} RES plants; MW change since r {R0}")
    print("        r     | RESlost  inert   gov  pump  impFR  impMA |  load | f      | inert+gov per GW lost")
    for x in A.at:
        if x > r[-1]: continue
        rl = -d0(P_res, x); inert = d0(Pe_s - Pm_s, x); gov = d0(Pm_s, x); pump = d0(Pe_p, x)   # S33 sec 16: pumps by electrical P (sum unchanged)
        imp = -d0(netx, x); ima = 750.0 if np.interp(x, r, brk) > 0.5 else d0(Pmor, x); ld = inert + gov + pump + imp + ima - rl
        print(f"        {x:6.2f} | {rl:7.0f} {inert:6.0f} {gov:5.0f} {pump:5.0f} {imp:6.0f} {ima:6.0f} | {ld:5.0f} | {np.interp(x, r, f):6.3f} |"
              f" {(inert + gov) / max(rl, 1) * 1000:6.0f}")

# ---- Deficit implied by the swing equation, from import and frequency only (works the same on the report and on the model) ----
# D(t) = import(t) + 2 KE / f0 x (-df/dt) over a +-W window; the governor / load terms are left out (small in the model: gov
# <= 0.3 GW, load +-0.7 GW to r 80). On the model this is checked against the true RESlost; on the report it estimates the
# deficit that Fig 3-7a (a lower bound, [FR] p.133 "at least") does not see.
W = 0.25
def deficit(x, fx_, fy_, imp_fn, ke):
    dfdt = (np.interp(x + W, fx_, fy_) - np.interp(x - W, fx_, fy_)) / (2 * W)
    return imp_fn(x) + 2 * ke * (-dfdt) / 50.0
imp_rep = lambda x: -(np.mean([np.interp(x + d, ex, ep) for d in np.linspace(-W, W, 11)]) - np.interp(R0, ex, ep))
print("\nSWING-EQUATION DEFICIT (MW)   r    | report: D_est  Fig3-7a | " + " | ".join(f"{run}: D_est RESlost" for run in A.runs))
cache = {}
for run in A.runs:
    work = os.path.join(WORK, os.environ.get("PB_BUILD") or re.sub(r"(c|c1|c2)$", "", run), "v2.gf81_x86")   # S36 sec 27: PB_BUILD for B-stage records (v68gw4b -> v68gw4)
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), run), "v2"); r = t - A.t0
    mp = open(os.path.join(work, "v2.map"), encoding="latin-1").read()
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(work, "Main.f"), encoding="latin-1").read())
    rord = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in rord: rord.append(x)
    rsb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    P_res = m20(sum((c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * s for i, s in zip(rord, rsb)))
    syn = sorted({k.split(":")[0] for k in c if k.endswith(":Wspd") and k.startswith("SyncUnit")})
    fmed = np.median(np.array([c[i + ":Wspd"] for i in syn]), axis=0) / (2 * np.pi)   # incl. CE units: median is Iberian (16 of 19)
    vk = m20(np.sqrt(sum(c[f"V_CAT[{k}]"] ** 2 for k in (1, 2, 3))))
    netx = m20(c["PFR"]) + 1000.0 * (vk / np.interp(R0, r, vk)) ** 2 * (1 - m20(c["BRKFR"]))
    imp_m = lambda x, r=r, netx=netx: -(np.interp(x, r, netx) - np.interp(R0, r, netx))
    cache[run] = (r, fmed, imp_m, P_res)
for x in A.at:
    cols = []
    for run in A.runs:
        r, fmed, imp_m, P_res = cache[run]
        cols.append(f"{deficit(x, r, fmed, imp_m, 117900.0):12.0f} {np.interp(R0, r, P_res) - np.interp(x, r, P_res):7.0f}")
    fig = np.interp(x, rx, ri) - np.interp(R0, rx, ri) if x <= rx.max() else np.nan
    print(f"                             {x:6.2f} | {deficit(x, fx, ffs, imp_rep, KE):13.0f} {fig:8.0f} | " + " | ".join(cols))
