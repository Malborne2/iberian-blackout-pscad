r"""Rank closed-loop topology / strength variants (RUNLOG S34c sec 99, agent claude-main; work by a subagent).

usage: python iberia_eq/pscad/topo_rank.py <dump prefix> [...] [--fig figs_s34/<name>.png]
Each prefix is fullnet_swing's FULLNET_DUMP; the variant dump is <prefix>_<name>.npz and its log logs_s34/<basename>.txt.
Per variant: Madrid min (r 79.5-81.6) and time; Carmona proxy = WAN 400 kV min; f<49.5 / 49 / 48 of the Iberian median speed;
CE slip (log 'CE vs Iberia +180 deg'), France ties (cl=1 log), AC exchange RMS vs [FR] Fig 4-91 (r 79-81.4), fns_fidelity total;
aggregate stage-3 times (log); BAD_TS rise r 76.44 -> 77.52 (report TS1-Badajoz 435.0 -> 443.0 = +8.0 kV); lowest 400 kV bus at
the Madrid minimum (where the slip's electrical centre lies).
"""
import argparse, csv, glob, io, os, re, contextlib, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("pre", nargs="+"); ap.add_argument("--fig"); A = ap.parse_args()
X = list(csv.DictReader(open(os.path.join(D, "targets_fig4-91.csv"), encoding="utf-8")))
k_ = [k for k in X[0] if k not in ("t_sim_s", "source")][0]
xt = np.array([float(r["t_sim_s"]) for r in X if r[k_]]); xv = np.array([float(r[k_]) for r in X if r[k_]])
REP = dict(f495=80.24, f49=80.62, f48=82.04, vmin=420.0)
def cross(t, f, x):
    j = np.flatnonzero((f < x) & (t > 79.0)); return t[j[0]] if len(j) else np.nan
rows = []
for pre in A.pre:
    for f in sorted(glob.glob(pre + "_*.npz")):
        if f.endswith("_base.npz"): continue
        d = np.load(f); t = d["t"]; nm = os.path.basename(f)[:-4]
        logf = os.path.join(HERE, "logs_s34", os.path.basename(pre) + ".txt"); lg = open(logf, encoding="utf-8", errors="replace").read() if os.path.exists(logf) else ""
        m = (t > 79.5) & (t < 81.6); j = np.argmin(np.where(m, d["mod_MAD"], 1e9))
        buses = [k[4:] for k in d.files if k.startswith("mod_") and k[4:] in ("WAN", "WAN-TS", "BAD", "BAD-TS", "CAC", "SCE", "GRA", "MAD", "CYL", "NW", "N", "ARA", "CAT", "CAT-S", "VAL", "SE", "PT-N", "PT-S")]
        low = min(buses, key=lambda b: d["mod_" + b][j])
        sl = (re.findall(r"CE vs Iberia \+180 deg at r ([\d.]+)", lg) or [None])[-1]; fr = (re.findall(r"France ties ([\d.-]+) /", lg) or [None])[-1]   # the variant's (last) line
        ag = re.search(r"aggregates model stage trips 1/2/3: (.*)", lg)
        a3 = "; ".join(f"{a.split()[0][:2]} {a.split('/')[-1]}" for a in ag.group(1).split("; ") if a.split("/")[-1] not in ("-",) and float(a.split("/")[-1]) < 80.5) if ag else ""
        w = (t >= 79.0) & (t <= 81.4); ex = float(np.sqrt(np.mean((d["mod_tieAC"][w] - np.interp(t[w], xt, xv)) ** 2)))
        g = lambda k, x: float(np.interp(x, t, d[k]))
        bad = g("mod_BAD-TS", 77.50) - g("mod_BAD-TS", 76.43) if "mod_BAD-TS" in d.files else np.nan
        sc = subprocess.run([sys.executable, os.path.join(HERE, "fns_fidelity.py"), f[:-4].rsplit("_", 1)[0]], capture_output=True, text=True).stdout
        tot = next((float(l.split()[1]) for l in sc.splitlines() if l.startswith(os.path.basename(f)[:-4])), np.nan)
        rows.append(dict(nm=nm, tot=tot, vmin=d["mod_MAD"][j], tmin=t[j], wan=float(np.min(d["mod_WAN"][m])), f495=cross(t, d["mod_fIb"], 49.5),
                         f49=cross(t, d["mod_fIb"], 49.0), f48=cross(t, d["mod_fIb"], 48.0), slip=float(sl) if sl else np.nan,
                         brkfr=(float(fr) if fr and fr != "-" else np.nan), ex=ex, bad=bad, low=low, a3=a3))
rows.sort(key=lambda r: r["tot"])
print(f"{'variant':30s} score | MADmin @t  | WANmin | f<49.5  f<49   f<48  | slip  BRKFR | exch RMS | BAD_TS rise | low bus | agg stage 3 < 80.5")
for r in rows:
    print(f"{r['nm']:30s} {r['tot']:5.2f} | {r['vmin']:5.1f} {r['tmin']:5.2f} | {r['wan']:5.1f} | {r['f495']:6.2f} {r['f49']:6.2f} {r['f48']:6.2f} | {r['slip']:5.2f} {r['brkfr']:6.2f} | "
          f"{r['ex']:7.0f} | {r['bad']:+6.1f} | {r['low']:7s} | {r['a3']}")
print("report: Madrid 420 @ 80.43; f<49.5 80.24, f<49 80.62, f<48 82.04; France ties 81.40; BAD_TS rise +8.0 kV")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.5))
    for r in rows:
        ax[0].scatter(r["f49"] - REP["f49"], r["vmin"], s=30); ax[0].annotate(r["nm"].split("_")[-1], (r["f49"] - REP["f49"], r["vmin"]), fontsize=7)
        ax[1].scatter(r["bad"], r["vmin"], s=30); ax[1].annotate(r["nm"].split("_")[-1], (r["bad"], r["vmin"]), fontsize=7)
    ax[0].scatter([0], [420], marker="*", s=200, c="k", label="report"); ax[1].scatter([8.0], [420], marker="*", s=200, c="k", label="report")
    ax[0].set_xlabel("f<49 time - report [s]"); ax[0].set_ylabel("Madrid 400 kV minimum [kV]"); ax[1].set_xlabel("BAD_TS rise r 76.44-77.52 [kV]")
    for x in ax: x.grid(alpha=0.3); x.legend()
    fig.tight_layout(); fig.savefig(A.fig, dpi=110); print(A.fig)
