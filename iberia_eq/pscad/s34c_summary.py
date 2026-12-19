r"""End-of-batch summary of the S34c PSCAD runs (RUNLOG S34c sec 64, agent claude-main): one table + figures, no run decisions.

usage: python iberia_eq/pscad/s34c_summary.py [--out iberia_eq/pscad/logs_s34/s34c_summary.txt]
Runs considered (each only if its stage-C record exists in v2_runs): the emergent runs of the v36 / v36g / v37 / v37a3 / v37a5 /
v36s3 chains, the v36 r 76 variants (u10, u0, a35) and v37a3s; references v33k1Lc (L1) and v34k3exc (k3).
Per run: f crossings 49.5 / 49 / 48.5 / 48 and BRKFR (from ce_<run>.txt, written by each job), the Catalan slip verdict
(slip_check.py), the pre-event frequency at r 20 / 40 / 54 from the chain's B1 record (mean machine speed), and the loss budget
vs Table 3-1 / Fig 3-7b at r 79 / 80.5 / 81.5 (loss_budget_t31.py). Figures: Iberian frequency vs Fig 1-10 (fig_krt_bracket.py),
Madrid vs the La Cereal PMU (fig_lacereal.py).
"""
import argparse, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(HERE, "logs_s34", "s34c_summary.txt")); A = ap.parse_args()
CAND = [("v33k1Lc", "L1 (k1, old CE)", None), ("v34k3exc", "k3 (v31 net, old CE)", None),
        ("v36k1ec", "v36 calibrated CE", "v36k1fb1"), ("v36gk1ec", "v36g CE Kgov 80", "v36gk1fb1"),
        ("v36u10c", "v36 late losses x1.0", None), ("v36u0c", "v36 no late losses", None), ("v36a35c", "v36 burst share 0.35", None),
        ("v36s3ec", "v36 + alpha 0.3 + burst x0.7", "v36s3fb1"), ("v37k3ec", "v37 (v31 net + CE)", "v37k3fb1"),
        ("v37a3ec", "v37 + alpha 0.3", "v37a3fb1"), ("v37a5ec", "v37 + alpha 0.5", "v37a5fb1"), ("v37a3sc", "v37a3 + burst x0.7", None)]
have = [(r, l, b) for r, l, b in CAND if os.path.exists(os.path.join(RUNS, r, "v2.infx"))]
lines = [f"S34c summary, {len(have)} runs with a stage-C record. Report: f<49.5 80.18-80.24, f<49 80.60-80.62, f<48.5 81.35, f<48 82.02-82.04, "
         "BRKFR 81.40; pre-event 49.98 Hz by r 55; Table 3-1 / Fig 3-7b loss since r 76.2: 2.6-2.7 / 5.4-5.5 / 6.1-7.1 GW at r 79 / 80.5 / 81.5."]
def ce_vals(run):
    f = os.path.join(HERE, f"ce_{run}.txt")
    if not os.path.exists(f): return {}
    t = open(f, encoding="utf-8", errors="replace").read(); d = {}
    for k in ("49.5", "49.0", "48.0"):
        m = re.search(rf"f < {re.escape(k)}: +([\d.]+|-)", t); d[k] = m.group(1) if m else "-"
    m = re.search(r"^\s+([\d.]+)\s+BRKFR", t, re.M); d["BRKFR"] = m.group(1) if m else "-"
    return d
def pre_f(b1):
    if not b1 or not os.path.exists(os.path.join(RUNS, b1, "v2.infx")): return "-"
    t, c = load(os.path.join(RUNS, b1), "v2"); r = t - 12
    W = [np.asarray(c[k]) / (2 * np.pi) for k in c if k.endswith(":Wspd") and k.startswith("SyncUnit")]
    n = min(len(r), *map(len, W)); f = np.median(np.array([w[:n] for w in W]), axis=0); rr = r[:n]
    return " / ".join(f"{np.mean(f[(rr > x - .5) & (rr < x + .5)]):.3f}" for x in (20, 40, 54))
def slip(run):
    o = subprocess.run([sys.executable, os.path.join(HERE, "slip_check.py"), run], capture_output=True, text=True, cwd=ROOT).stdout
    m = re.search(r"G2/G3 vs G1 max +(\d+)/ +(\d+) deg -> (\S+.*)$", o, re.M)
    if m: return f"{m.group(1)}/{m.group(2)} deg {m.group(3)}"
    try:                                                         # fallback (v31 network, slip_check KeyError): Catalan nuclear speed vs the
        bf = os.path.join(os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"), run[:-1], "v2.gf81_x86"); order = []   # island median
        for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
            if x not in order: order.append(x)
        fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
        cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
        um = {u: (float(v[5]), float(v[0])) for u, v in zip(order, cl)}
        t, c = load(os.path.join(RUNS, run), "v2"); r = t - 12
        W = {u: np.asarray(c[u + ":Wspd"]) / (2 * np.pi) for u in um if u + ":Wspd" in c}
        n = min(len(r), *map(len, W.values())); w = (r[:n] > 82.0) & (r[:n] < 84.0)
        isl = np.median([W[u][:n][w].mean() for u, (p0, sb) in um.items() if u in W and sb < 10000])
        cat = [W[u][:n][w].mean() - isl for u, (p0, sb) in um.items() if u in W and p0 in (1045.0, 1692.0)]
        return f"G2/G3 speed - island {cat[0]:+.2f}/{cat[1]:+.2f} Hz -> " + ("slips" if max(map(abs, cat)) > 0.5 else "in step")
    except Exception as e:
        return f"? ({type(e).__name__})"
lines.append(f"{'run':10s} {'label':30s} f<49.5  f<49  f<48  BRKFR | pre-event f r20/40/54 | Catalonia")
for r, l, b in have:
    d = ce_vals(r)
    lines.append(f"{r:10s} {l:30s} {d.get('49.5', '-'):>6s} {d.get('49.0', '-'):>6s} {d.get('48.0', '-'):>6s} {d.get('BRKFR', '-'):>6s} | {pre_f(b):21s} | {slip(r)}")
lb = subprocess.run([sys.executable, os.path.join(HERE, "loss_budget_t31.py"), *[r for r, _, _ in have]], capture_output=True, text=True, cwd=ROOT).stdout
lines += ["", "loss budget since r 76.2 (MW), loss_budget_t31.py:", lb]
open(A.out, "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))
runs_fig = [f"{r}:{l}" for r, l, _ in have]
subprocess.run([sys.executable, os.path.join(HERE, "fig_krt_bracket.py"), "--runs", *runs_fig, "--title", "S34c runs: Iberian frequency vs report",
                "--out", os.path.join(HERE, "figs_s34", "s34c_freq.png")], cwd=ROOT)
subprocess.run([sys.executable, os.path.join(HERE, "fig_lacereal.py"), *runs_fig, "--out", os.path.join(HERE, "figs_s34", "s34c_lacereal.png")], cwd=ROOT)
