r"""Offline fit of the Granada relay rise dv on the GRA_TS node (RUNLOG S34c sec 87; build_rt.py --grats --granada-dv).

usage: python iberia_eq/pscad/granada_dv_fit.py [--chain c4t|v37|both] [--target 57.22]
Record-driven T-node (as granada_node.py part D): the PSCAD hub phasors GRA and SE (PMU, 3 cycles) of a finished chain drive
GRA - GRA_TS - SE with the line data patch_grats.py builds (X 29.1 / 39.1 ohm, R/X of L19, charging of both pi halves at TS) and
R1_Granada's P / Q (see plant) at GRA_TS.
Open loop: the hubs stay as recorded (the GRA-SE flow then matches pp_v2 GRATS within ~20 MW, RUNLOG S34c sec 87).
  pre   = mean of the TS voltage over the cold stage's window t 6-12 s (build_rt.py --pre), with the stage-A plant P / Q;
  plant = R1_Granada's P / Q of the chain's B2 record over r 55-57 (instance identified by its trip), held over r 0-57; in stage A
          the build Kpf (realised Q/P -0.152). RES_Plant(n) numbering changes between runs, so A / B1 instances are not used.
  relay = build_rt / RES_Plant form: threshold pre + dv, measurement lag Trel 0.15 s (first order on the PMU magnitude), Tt1 0.02 s;
          the lag model is checked on c4t's hub relay (424.32 kV, tripped r 57.125, T_R1_Granada of v26g0608b) and its error
          is added as an offset.
Records are valid only until the chain's own Granada trip (c4t r 57.125 emergent at the hub, v37 r 57.22 forced).
Chains (records in PSCAD_RUNS, build folders in PSCAD_RUNROOT; finished runs only):
  c4t: A v25ra (claude-mac run root; work v25r), B1 v26g0600b1 (work v26g0600), B2 v26g0608b (work v26g0608)   [plant Kpf -0.15]
  v37: A v37a (work v37), B1 v37k3fb1, B2 v37k3fb (work v37k3f)                           [plant Kpf -0.465 from r 0]
"""
import argparse, csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--chain", default="both", choices=("c4t", "v37", "both"))
ap.add_argument("--target", type=float, default=57.22, help="report trip time r ([FR] Table 3-3 event 3)")
ap.add_argument("--dv", default="9:16:0.25", help="dv grid lo:hi:step kV")
a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"); ROOT = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work")
CH = {"c4t": dict(A=(r"C:\PSCAD_work\claude-mac\v2_runs\v25ra", "v25r"), B=[("v26g0600b1", "v26g0600", 55.0), ("v26g0608b", "v26g0608", 99.0)], valid=57.125, kpf=-0.15),
      "v37": dict(A=("v37a", "v37"), B=[("v37k3fb1", "v37k3f", 55.0), ("v37k3fb", "v37k3f", 99.0)], valid=57.22, kpf=-0.465)}
XF = {tuple(sorted((r["zone_a"], r["zone_b"]))): float(r["x_fit_ohm"]) for r in csv.DictReader(open(os.path.join(IEQ, "corridor_x_fit_open_grats.csv"), encoding="utf-8"))}
X1, X2 = XF[("GRA", "GRA-TS")], XF[("GRA-TS", "SE")]
RX = 6.43043 / (0.172619 * 2 * np.pi * 50)                       # L19 R/X of the built case (0.119)
KPF_A = -0.152
W = 2 * np.pi * 50; BTS = W * (72.85 * 11e-3 + 0.6468) / 2 * 1e-6  # S: half of each new pi's C at GRA_TS (patch_grats.py)
Z1, Z2 = complex(RX, 1) * X1, complex(RX, 1) * X2; Y1, Y2 = 1 / Z1, 1 / Z2
def tnode(V1, V2, S, V0):
    """Node voltage (kV LL, complex) between V1 / Z1 and V2 / Z2 with shunt BTS and injection S (MVA): Newton on the complex V."""
    V = V0
    for _ in range(30):
        f = V * np.conj(Y1 * (V - V1) + Y2 * (V - V2) - 1j * BTS * V) - S
        if abs(f) < 1e-7: break
        h = 1e-4; fr = (V + h) * np.conj(Y1 * (V + h - V1) + Y2 * (V + h - V2) - 1j * BTS * (V + h)) - S
        fi = (V + 1j * h) * np.conj(Y1 * (V + 1j * h - V1) + Y2 * (V + 1j * h - V2) - 1j * BTS * (V + 1j * h)) - S
        J = np.array([[(fr - f).real, (fi - f).real], [(fr - f).imag, (fi - f).imag]]) / h
        d = np.linalg.solve(J, [-f.real, -f.imag]); V = V + d[0] + 1j * d[1]
    return V
def gra_plant(rec):
    """R1_Granada instance of a record by its trip (TRIP flips with T_R1_Granada); returns (instance, P MW, Q Mvar) over r 55-57.
    RES_Plant(n) numbering changes from run to run (even within one build folder), so it is identified per record."""
    t, c = load(os.path.join(RUNS, rec), "v2"); tr = np.asarray(c["T_R1_Granada"]); i = int(np.argmax(tr > 0.5)); assert tr[i] > 0.5, f"{rec}: no Granada trip"
    n = [k for k in range(21) if abs(t[np.argmax(np.abs(np.asarray(c[f"RES_Plant({k}):TRIP"]) - c[f"RES_Plant({k}):TRIP"][0]) > 0.5)] - t[i]) < 0.01
         and (np.abs(np.asarray(c[f"RES_Plant({k}):TRIP"]) - c[f"RES_Plant({k}):TRIP"][0]) > 0.5).any()]
    assert len(n) == 1, f"{rec}: Granada instance {n}"
    x = {k: np.asarray(c[f"RES_Plant({n[0]}):{k}"])[:len(t)] for k in ("VD", "VQ", "ID", "IQ")}; w = (t >= 67.0) & (t < 69.0)
    P = float(((x["VD"] * x["ID"] + x["VQ"] * x["IQ"]) * 394.44)[w].mean()); Q = float((-(x["VQ"] * x["ID"] - x["VD"] * x["IQ"]) * 394.44)[w].mean())
    return f"RES_Plant({n[0]})", P, Q
def stage(rec, S, rmax):
    t, c = load(os.path.join(RUNS, rec), "v2"); q = {}
    for b in ("GRA", "SE"):
        ph = [np.asarray(c[f"V_{b}[{k}]"]) for k in (1, 2, 3)]; m = min(len(t), *map(len, ph)); q[b] = pmu(t[:m], *(p[:m] for p in ph), cycles=3)
    tp = q["GRA"]["t"]; k = (tp - 12 <= rmax)
    out = dict(t=tp[k], hub=q["GRA"]["V"][k])
    V1 = q["GRA"]["V"][k] * np.exp(1j * (q["GRA"]["ang"][k] - q["SE"]["ang"][k])); V2 = q["SE"]["V"][k]
    v = V2[0] * 1.0 + 0j; ts = np.empty(k.sum())
    for i in range(len(ts)): ts[i] = abs(tnode(V1[i], V2[i], S, (V1[i] * Y1 + V2[i] * Y2) / (Y1 + Y2)))
    out["ts"] = ts; return out
def relay(t, v, thr, trel=0.15, tt1=0.02):
    y = np.empty_like(v); y[0] = v[0]; dt = np.diff(t, prepend=t[0])
    for i in range(1, len(v)): y[i] = y[i - 1] + (v[i] - y[i - 1]) * min(1.0, dt[i] / trel)
    i = np.nonzero(y > thr)[0]
    if not len(i): return None
    return t[i[0]] - 12 + tt1
res = {}
for nm in (("c4t", "v37") if a.chain == "both" else (a.chain,)):
    C = CH[nm]; g, P0, Q0 = gra_plant(C["B"][-1][0])
    SA = complex(P0, KPF_A * P0); SB = complex(P0, Q0)                 # stage A: build Kpf (-0.15 realised -0.152, S34c sec 87)
    A = stage(C["A"][0], SA, 1e9); w = (A["t"] >= 6) & (A["t"] < 12)
    pre_ts, pre_hub = float(A["ts"][w].mean()), float(A["hub"][w].mean())
    s1, s2 = (stage(r, SB, rm) for r, _, rm in C["B"]); k2 = s2["t"] - 12 > 55.0
    t = np.concatenate([s1["t"], s2["t"][k2]]); hub = np.concatenate([s1["hub"], s2["hub"][k2]]); ts = np.concatenate([s1["ts"], s2["ts"][k2]])
    print(f"\n==== chain {nm}: A {C['A'][0]}, B {', '.join(r for r, _, _ in C['B'])}; records valid to r {C['valid']}")
    print(f"  R1_Granada = {g} of {C['B'][-1][0]} (trip-identified): {P0:.0f} MW / {Q0:+.0f} Mvar at r 55-57, held from r 0; stage A {SA.real:.0f} / {SA.imag:+.0f}")
    print(f"  stage-A window t 6-12: hub {pre_hub:.1f} kV, TS {pre_ts:.1f} kV")
    print(f"  {'r':>5s} {'hub':>7s} {'TS':>7s} {'TS-pre':>7s} {'hub-pre':>7s}   (0.5 s means)")
    for rr in (0, 1, 12, 32, 45, 50, 54, 55.5, 56, 56.5, 57.0):
        i = np.abs(t - 12 - rr) < 0.25
        print(f"  {rr:5.1f} {hub[i].mean():7.1f} {ts[i].mean():7.1f} {ts[i].mean() - pre_ts:+7.2f} {hub[i].mean() - pre_hub:+7.2f}")
    res[nm] = dict(t=t, hub=hub, ts=ts, pre_ts=pre_ts, pre_hub=pre_hub, valid=C["valid"])
# lag-model check on c4t's hub relay (v26g0608: Vt1 1.0608 = 424.32 kV, tripped r 57.125)
off = 0.025                                                       # c4t hub check (--chain both), used when c4t is not run
if "c4t" in res:
    R = res["c4t"]; tr = relay(R["t"], R["hub"], 424.32)
    off = 57.125 - tr if tr is not None else 0.0
    print(f"\nlag model on c4t's hub relay (424.32 kV): predicted r {tr}, PSCAD r 57.125 -> offset {off:+.3f} s (added below)")
lo, hi, st = (float(x) for x in a.dv.split(":"))
for nm, R in res.items():
    print(f"\n==== {nm}: predicted Granada trip on GRA_TS vs dv (threshold = stage-A TS pre {R['pre_ts']:.1f} kV + dv; offset {off:+.3f} s)")
    rows = []
    for dv in np.arange(lo, hi + 1e-9, st):
        tr = relay(R["t"], R["ts"], R["pre_ts"] + dv); tr = None if tr is None else tr + off
        ok = tr is not None and tr <= R["valid"]
        rows.append((dv, tr if ok else None)); print(f"  dv {dv:6.2f} kV  thr {R['pre_ts'] + dv:6.1f} kV  trip r {tr if tr is None else round(tr, 2)}{'' if ok or tr is None else '  (after the record end: not valid)'}")
    good = [(d, r) for d, r in rows if r is not None]
    if len(good) >= 2:
        d_, r_ = np.array(good).T; j = np.argsort(r_); dfit = float(np.interp(a.target, r_[j], d_[j]))
        near = (r_ > a.target - 3) & (r_ <= a.target + 0.1)
        sens = float(np.polyfit(d_[near], r_[near], 1)[0]) if near.sum() >= 2 else float("nan")
        print(f"  -> dv for r {a.target}: {dfit:.2f} kV (threshold {R['pre_ts'] + dfit:.1f} kV); sensitivity near the target {sens:.2f} s per kV "
              f"(last valid record r {R['valid']}, so dv above ~{max(d_):.2f} cannot be checked)")
