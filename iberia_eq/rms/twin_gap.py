r"""Why does PSCAD's network voltage rise 2-3 kV less than the twin from r ~40 (RUNLOG S32 sec 23, agent claude-mac)?

usage: python iberia_eq/rms/twin_gap.py [--run] [--jobs 8] [--only v1,v2] [--pscad v23b1,v23g2b,v23g2c]
The twin f6 fit (lsq_car.py --name f6, accepted f6_i1_s1) follows Fig 1-8 to r 76; PSCAD v23 (same Carmona tap after
car_tap_fit / patch_carmona --x 9) has WAN 2-3 kV lower from r ~45 (r 50: 421.9 vs 423.9, r 65: 427.1 vs 430.3).
Each variant reruns the twin (tw_car.sh, as lsq_car.py does) with ONE f6 lever changed the way the PSCAD build may differ:
  base      f6 exactly (reproduction check of cal_f6_i1_s1)
  drvp2     RF 52.5, DRV 521.9: the driver shape / ramp B1 of v23 actually ran with (build_rt --drv-rfull / --drv-ramp, p2)
  kiq*      all three Q-hold gains (G1, G6B, KQ2) x 0.6 / 0.8 / 1.25: the twin -> PSCAD Kiq mapping (/ 1.8, build_rt sec 73)
            is a single factor calibrated on one event; a wrong factor scales PSCAD's slow Q absorption
  g6*, kq2*, g1*  the same per group (x 0.7)
  kd6*      G6 / G7 droop x 0.5 / 2
Prints, per variant, WAN and CAR at r 20 / 30 / 40 / 50 / 56 / 65 / 70 / 75 minus the f6 base, next to PSCAD - f6:
the variant whose difference has PSCAD's shape (0 to r 30, -2 at r 50, -3 at r 65-75 on WAN) names the cause.
Round 2 (S32 sec 23): --var adds variants (lever scale factors).
Runs on the PC (tw_car.sh, ~5-8 min per run). Writes sweep/twin_gap.txt.
"""
import argparse, os, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "pscad"))
ap = argparse.ArgumentParser(); ap.add_argument("--run", action="store_true"); ap.add_argument("--jobs", type=int, default=8)
ap.add_argument("--only", default=""); ap.add_argument("--var", default="", help="extra variants 'n=G1*0.8,G6B*0.8;n2=...'"); ap.add_argument("--pscad", default="v23b1,v23g2b,v23g2c")
ap.add_argument("--runs-root", default=os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-mac\v2_runs")); a = ap.parse_args()
F6 = dict(G1=0.0048932, G6B=0.0184066, KQ2=0.00350167, KD6=1.54832, GRA=13.2535, KD1=0.464496, X=10.1328, RF=54.1696, DRV=502.812)
def var(**kw): q = dict(F6); q.update(kw); return q
V = {"base": var(), "drvp2": var(RF=52.5, DRV=521.9)}
for s in (0.6, 0.8, 1.25): V[f"kiq{s:g}"] = var(G1=F6["G1"] * s, G6B=F6["G6B"] * s, KQ2=F6["KQ2"] * s)
for g in ("G1", "G6B", "KQ2"): V[f"{g.lower()}0.7"] = var(**{g: F6[g] * 0.7})
for s in (0.5, 2.0): V[f"kd6{s:g}"] = var(KD6=F6["KD6"] * s)
for s_ in filter(None, a.var.split(";")):                       # extra: "name=G1*0.8,G6B*0.8" (scale) or "name=RF=52.5" (value)
    n_, v_ = s_.split("=", 1); q_ = dict(F6)
    for x in v_.split(","):
        k_, o_ = (x.split("*") + [None])[:2] if "*" in x else (x.split("=")[0], None)
        q_[k_] = F6[k_] * float(o_) if o_ else float(x.split("=")[1])
    V[n_] = q_
if a.only: V = {k: v for k, v in V.items() if k in a.only.split(",")}
def run(item):
    tag, q = item; e = dict(os.environ)
    e.update(G1=f"{q['G1']:.6f}", G6B=f"{q['G6B']:.5f}", KQ2=f"{q['KQ2']:.6f}", GRA=f"{q['GRA']:.2f}", TEND="89.5",
             USET2=f"G6_SW_CCGT=Kdrp={q['KD6']:.3f}+G1_Almaraz_II=Kdrp={q['KD1']:.3f}")
    ex = f"--tap CAR:WAN:0.3:{q['X']:.3f} --drv-shape fig3-5:{q['RF']:.2f} --ramp {q['DRV']:.1f}"
    subprocess.run(["sh", "tw_car.sh", f"gap_{tag}", ex], cwd=H, env=e, capture_output=True)
if a.run:
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, V.items()))
RS = (20, 30, 40, 50, 56, 65, 70, 75)
def twin(tag):
    p = os.path.join(H, "sweep", f"cal_{tag}.npz")
    if not os.path.exists(p): return None
    d = np.load(p, allow_pickle=True); r = d["t"] - 12; b = list(d["buses"]); X = d["V"] * (400 if d["V"].max() < 5 else 1)
    return {n: np.array([np.interp(x, r, X[:, b.index(n)]) for x in RS]) for n in ("WAN", "CAR", "GRA", "BAD")}
def pscad():
    from legacy_out import load
    from pmu import pmu
    recs = [load(os.path.join(a.runs_root, n), "v2") for n in a.pscad.split(",")]
    out = {}
    for n in ("WAN", "CAR", "GRA", "BAD"):
        vals = []
        for x in RS:
            v = np.nan
            for t1, c1 in recs[::-1]:
                if t1[0] - 12 <= x <= t1[-1] - 12 and f"V_{n}[1]" in c1:
                    q = pmu(t1, *[c1[f"V_{n}[{i}]"] for i in (1, 2, 3)], cycles=3); v = np.interp(x, q["t"] - 12, q["V"]); break
            vals.append(v)
        out[n] = np.array(vals)
    return out
ref = twin("f6_i1_s1"); L = []
L.append("twin_gap.py: variant - f6 (cal_f6_i1_s1) [kV] at r " + " / ".join(str(x) for x in RS))
try:
    P = pscad(); L.append(f"{'PSCAD v23 - f6':16s} WAN " + " ".join(f"{x:+5.1f}" for x in P["WAN"] - ref["WAN"]) + " | GRA " + " ".join(f"{x:+5.1f}" for x in P["GRA"] - ref["GRA"]))
except Exception as e_: L.append(f"(PSCAD records not read: {e_})")
for k in V:
    d = twin(f"gap_{k}")
    if d is None: L.append(f"{k:16s} (no run)"); continue
    L.append(f"{k:16s} WAN " + " ".join(f"{x:+5.1f}" for x in d["WAN"] - ref["WAN"]) + " | GRA " + " ".join(f"{x:+5.1f}" for x in d["GRA"] - ref["GRA"]))
open(os.path.join(H, "sweep", "twin_gap.txt"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
