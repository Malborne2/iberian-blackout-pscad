r"""Offline (fullnet_swing.py) sweep of report-bounded cascade levers for the Carmona level after r 78 (RUNLOG S32 sec 20, claude-mac).

usage: python iberia_eq/pscad/offline_car.py <run> --work <build folder> [--from 76.1] [--to 83.7] [--jobs 4] [--out <txt>]
Each variant: one fullnet_swing.py process (D 50, xd 0.45: the S32 sec 8 calibration) with FULLNET_DUMP, all in parallel.
CAR is not in the offline network (it starts from a pre-Carmona PSCAD record): CAR = 0.9859 x WAN, the ratio of the v23 PSCAD tap
at r 0 (409.36 / 415.23 kV, patch_carmona.py). An approximation: the tap ratio drifts with the load and the WAN level.
Score per variant:
  CAR proxy - Fig 3-7b as printed (carmona_ref.fig37b) mean / RMS over r 78-80, 80-81.4, 81.4-83.7;
  model maximum over the dumped 400 kV buses near r 77 / 78 vs the [FR] p.123 PMU network maxima 442.5 / 451.4 kV
    (max over r 76.5-77.5 and 77.5-78.5);
  MAD frequency crossing 49.5 / 49 / 48 Hz vs the report 80.18 / 80.60 / 82.04 (cascade_events.py reference times).
  BRKFR / BRKMA are replayed from the record (not model outputs).
Levers (report bounds only):
  rshift 1   named relays R2-R11 at their Table 3-3 times ([FR] Table 3-3);
  pkeep r    Ebro / Duero pumps held online until r: 80.13 / 80.51 = pump trips 13a / 13b, 12:33:20.13-20.51 ([FR] Table 3-1);
  bfrz r + bfrac x   stage-3 burst plants hold from r 79.7, keeping x of the recorded step ([FR]: +~1 GW over r 79.7-80.56,
             a progressive loss, not the model's 4.6 GW step in 20 ms);
  hvq Mvar   HVDC (Santa Llogaia) AC voltage support, capacitive current at the Spanish end ([FR] p.136: the VSC HVDC supported
             the AC voltage); bounded by the 2 x 1000 MW converter rating;
  rres x     current of tripped RES plants (0: no capacitive residue after a trip; 1: as recorded) (S32 sec 15);
  dsoshed 1  distribution shunts (Qdso) leave with the LFDD-shed load (slip_centre_op.state, patch_dsoshed.py) (S32 sec 6, 22).
  boff s (+ bshift / bspread)  stage-3 burst plants earlier (Fig 3-7a: 891 -> 4771 MW over r 76-80, progressive) (S32 sec 23).
Lost generation (S32 sec 23): model RES P lost since r --from (fullnet_swing dump mod_resP) minus the Fig 3-7a increment over
the same span, at r 78 / 79 / 80 (< 0: the model has lost less than the report by then); a nli ramp counts as lost generation.
  lfsh 1   LFDD shedding follows the model frequency; frmod s  France ties open s after the model's CE slip (S32 sec 28).
  loss 1   constant SyncUnit loss (TMECH w - POUT at the start) out of Pm (S32 sec 29).
Columns catmx (max G2 / G3 angle vs G1, deg; < 180 = Catalonia in step), CEslip (model CEW vs G1 +180 deg from r --from), FRopen
(frmod), CE79.6 mod/rec (+180 deg counted from r 79.6 as slip_check.py, model / the PSCAD record on the same grid; sec 29).
  nli MW (nl0, nl1)  net load increase over r nl0..nl1 (embedded generation trips; Fig 3-7a counts it in the imbalance) (S32 sec 23).
"""
import argparse, os, re, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from carmona_ref import fig37b
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", required=True); ap.add_argument("--from", dest="x0", default="76.1")
ap.add_argument("--to", default="83.7"); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--out")
ap.add_argument("--dump", default=os.path.join(HERE, "offcar")); ap.add_argument("--only", help="comma list of variant names")
ap.add_argument("--k", type=float, default=409.36 / 415.23, help="CAR / WAN ratio (S32 sec 23: 0.9913 for the X 9 ohm tap, car_tap_fit.py)")
ap.add_argument("--vars", default="", help="extra variants 'name=key=v,key=v;name2=...' (S32 sec 23)"); A = ap.parse_args()
K = A.k
DX = "D=50,xd=0.45"
VARS = {"b0": "", "rsh": "rshift=1", "pk13a": "pkeep=80.13", "pk13b": "pkeep=80.51", "bf0": "bfrz=79.7,bfrac=0", "bf5": "bfrz=79.7,bfrac=0.5",
        "hv5": "hvq=500", "hv10": "hvq=1000", "rr0": "rres=0", "rr5": "rres=0.5",
        "rsh_pk": "rshift=1,pkeep=80.51", "rsh_bf5": "rshift=1,bfrz=79.7,bfrac=0.5", "rsh_rr0": "rshift=1,rres=0",
        "rsh_pk_bf5": "rshift=1,pkeep=80.51,bfrz=79.7,bfrac=0.5", "rsh_pk_bf5_hv5": "rshift=1,pkeep=80.51,bfrz=79.7,bfrac=0.5,hvq=500",
        # S32 sec 22: the three post-r 80 fixes together (3 timing = rshift + bfrz/bfrac, 1 = dsoshed, 2 = rres 0)
        "dso": "dsoshed=1", "dso_rr0": "dsoshed=1,rres=0", "rsh_dso": "rshift=1,dsoshed=1", "rsh_bf5_dso": "rshift=1,bfrz=79.7,bfrac=0.5,dsoshed=1",
        "rsh_bf5_dso_rr0": "rshift=1,bfrz=79.7,bfrac=0.5,dsoshed=1,rres=0", "rsh_bf0_dso_rr0": "rshift=1,bfrz=79.7,bfrac=0,dsoshed=1,rres=0",
        "rsh_pk_bf5_dso_rr0": "rshift=1,pkeep=80.51,bfrz=79.7,bfrac=0.5,dsoshed=1,rres=0"}
for s_ in filter(None, A.vars.split(";")): n_, v_ = s_.split("=", 1); VARS[n_] = v_
if A.only: VARS = {k: v for k, v in VARS.items() if k in A.only.split(",")}
os.makedirs(A.dump, exist_ok=True)
def run(nm):
    v = f"{nm}:{DX}" + (f",{VARS[nm]}" if VARS[nm] else "")
    e = dict(os.environ); e["FULLNET_DUMP"] = os.path.join(A.dump, A.run); e["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, os.path.join(HERE, "fullnet_swing.py"), A.run, "--work", A.work, "--from", A.x0, "--to", A.to, "--quiet", "--var", v],
                       capture_output=True, text=True, env=e)
    open(os.path.join(A.dump, f"{A.run}_{nm}.log"), "w", encoding="utf-8").write(r.stdout + r.stderr)
with ThreadPoolExecutor(A.jobs) as ex: list(ex.map(run, VARS))
t7, v7 = fig37b()
import csv
_r = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7a.csv"), encoding="utf-8")))
T7A = np.array([float(x["t_sim_s"]) for x in _r]); V7A = np.array([float(x["cum_imbalance_MW"]) for x in _r]); LGT = (78.0, 79.0, 80.0)
REPF = {49.5: 80.18, 49.0: 80.60, 48.0: 82.04}
def cross(t, f, lv):
    i = np.where(f < lv)[0]; return float(t[i[0]]) if len(i) else np.nan
rows = []
for nm in VARS:
    p = os.path.join(A.dump, f"{A.run}_{nm}.npz")
    if not os.path.exists(p): rows.append(f"{nm:18s} (no dump: see {A.run}_{nm}.log)"); continue
    d = np.load(p); t = d["t"]; car = K * d["mod_WAN"]; ok = np.isfinite(car)
    st = []
    for a_, b_ in ((78, 80), (80, 81.4), (81.4, 83.7)):
        m = (t7 >= a_) & (t7 < b_) & (t7 <= t[ok][-1]); e = np.interp(t7[m], t[ok], car[ok]) - v7[m]
        st.append(f"{e.mean():+6.1f} /{np.sqrt((e ** 2).mean()):5.1f}" if m.any() else "     -       ")
    bus = [k for k in d.files if k.startswith("mod_") and k not in ("mod_resP", "mod_recResP", "mod_amc", "mod_recAmc", "mod_recPfr") and not k.startswith(("mod_uw_", "mod_upe_", "mod_ur", "mod_udp_", "mod_upd_", "mod_sum", "mod_recSum"))]; V = np.vstack([d[k] for k in bus])
    mx = [np.nanmax(V[:, (t >= a_) & (t < b_)]) if ((t >= a_) & (t < b_)).any() else np.nan for a_, b_ in ((76.5, 77.5), (77.5, 78.5))]
    ft, fm = d["f_t"], d["f_mad"]; fx = [cross(ft, fm, lv) - rt for lv, rt in REPF.items()]
    lg = ["  -  "] * len(LGT)
    if "mod_resP" in d.files:                                # S32 sec 23: RES lost since r --from minus the Fig 3-7a increment [MW]
        kv = dict(x.split("=") for x in VARS[nm].split(",") if "=" in x); nl = float(kv.get("nli", 0)); n0, n1 = float(kv.get("nl0", 77)), float(kv.get("nl1", 79.6))
        rp = d["mod_resP"]; x0 = float(A.x0); lg = [f"{(rp[0] - np.interp(x, t, rp)) + nl * min(1, max(0, (x - n0) / (n1 - n0))) - (np.interp(x, T7A, V7A) - np.interp(x0, T7A, V7A)):+5.0f}" for x in LGT]
    sl = "      -       -      -  "                          # sec 28: Catalonia max angle, model CE slip, frmod tie opening (log)
    lg_ = open(os.path.join(A.dump, f"{A.run}_{nm}.log"), encoding="utf-8").read() if os.path.exists(os.path.join(A.dump, f"{A.run}_{nm}.log")) else ""
    mm = re.search(rf"^{re.escape(nm)}\s*: G2 / G3 rotor angle vs G1: max\s+(\d+) /\s+(\d+) deg.*?CE vs Iberia \+180 deg at (r [\d.]+|never)(?:.*?ties open \(frmod\) r ([\d.]+))?", lg_, re.M)
    if mm: sl = f"{max(int(mm.group(1)), int(mm.group(2))):6d}  {mm.group(3).replace('r ', '').replace('never', '  -  '):>6s} {(mm.group(4) or '  -  '):>6s}"
    if "mod_uw_CEW" in d.files:                              # sec 29: CE slip as slip_check.py (CEW - G1 angle from r 79.6, +180 deg),
        def _ce(src):                                        # model and the PSCAD record on the same 10 ms grid
            m_ = t >= 79.6; a_ = np.degrees(np.cumsum((d[f"mod_{src}_CEW"] - d[f"mod_{src}_G1"])[m_] * 2 * np.pi * np.gradient(t)[m_]))
            j_ = np.flatnonzero(a_ > 180); return f"{t[m_][j_[0]]:.2f}" if len(j_) else "  -  "
        sl += f" {_ce('uw'):>6s}/{_ce('urw'):<6s}"
    else: sl += "      -/-     "
    rows.append(f"{nm:18s} {sl}  {st[0]}  {st[1]}  {st[2]}   {mx[0]:6.1f} {mx[1]:6.1f}   " + "  ".join(f"{x:+5.2f}" for x in fx) + "   " + " ".join(lg) + f"   {VARS[nm]}")
hdr = (f"offline_car.py {A.run} (fullnet_swing D 50 xd 0.45, r {A.x0}-{A.to}); CAR = {K:.4f} x WAN; Fig 3-7b as printed\n"
       f"{'variant':18s} {'catmx':>6s} {'CEslip':>6s} {'FRopen':>6s} {'CE79.6 mod/rec':>14s}  {'CAR-F37b r78-80':>14s}  {'r80-81.4':>12s}  {'r81.4-83.7':>12s}   max77  max78   f49.5  f49   f48 (model - report s)   lost-Fig3-7a r78 r79 r80 [MW]   levers\n"
       f"{'(report)':18s} {'<180':>6s} {'':>6s} {'81.40':>6s} {'':>14s}  {'':>14s}  {'':>12s}  {'':>12s}   442.5  451.4")
txt = hdr + "\n" + "\n".join(rows); print(txt)
open(A.out or os.path.join(HERE, f"offline_car_{A.run}.txt"), "w", encoding="utf-8").write(txt + "\n")
