r"""Best run, the report's simulation and the PMU measurements in one figure; every curve is named by the report figure it comes from.

usage: python iberia_eq/pscad/fig_event_check.py --curves <paper repo>/data/curves/curves_<run>.npz --out DIR
Report curves: PDF vector drawings (report_variants.csv: Figs 4-89, 4-90, 4-91; targets_fig1-8 / 1-10) and pictures (targets_fig4-99_113).
Errors: RMS of (curve - measurement) on a 0.02 s grid (panel a: mean absolute error, 0.5 s grid). r = seconds after 12:32:00.
"""
import argparse, csv, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("--curves", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
c = np.load(a.curves); r = c["r"]
def rows(p): return list(csv.DictReader(open(p, encoding="utf-8")))
def tgt(n, k): z = [(float(q["t_sim_s"]), float(q[k])) for q in rows(os.path.join(D, f"targets_fig{n}.csv")) if q.get(k)]; return np.array(z).T
V = list(csv.reader(open(os.path.join(H, "mitigation", "part2", "report_variants.csv"), encoding="utf-8")))
def ev(q, k): return np.array([(float(x[3]), float(x[4])) for x in V if x[0] == "event" and x[1] == k and x[2] == q]).T
def dyn(k): return np.array([(float(q["t_sim_s"]), float(q["value"])) for q in rows(os.path.join(D, "targets_fig4-99_113.csv")) if q["fig"] == "4-99" and q["curve"] == k]).T
t8, v8 = tgt("1-8", "V_carmona_kV"); ok = np.array([abs(v8[i] - np.median(v8[max(0, i - 3):i + 4])) < 2.5 for i in range(len(v8))]); F18 = np.array([t8[ok], v8[ok]])   # less the dashed event markers
f110 = tgt("1-10", "f_iberia_Hz"); P = {k: ev("P_MW", k) for k in ("pmu", "base")}; F = {k: ev("f_Hz", k) for k in ("pmu", "base")}; U = {k: ev("V_kV", k) for k in ("pmu", "base")}
def err(z, m, lo, hi, d=.02, f=lambda e: np.sqrt((e ** 2).mean())): g = np.arange(lo, hi, d); return float(f(np.interp(g, *z) - np.interp(g, *m)))
mae = lambda e: np.abs(e).mean(); O = lambda k: np.array([r, c[k]])
print("measured curves against each other")
print(f"  frequency, Fig 1-10 against Fig 4-89 PMU, r 76.5-82.8: {err(f110, F['pmu'], 76.5, 82.8):.3f} Hz")
print(f"  Carmona, Fig 4-99 PMU against Fig 1-8, r 0-75: {err(dyn('measured'), F18, 0, 75, .5, mae):.2f} kV mean abs")
print("errors against the measurement: report simulation / best run")
print(f"  Carmona r 0-56: {err(dyn('report model'), F18, 0, 55.5, .5, mae):.1f} / {err(O('car'), F18, 0, 55.5, .5, mae):.1f} kV; r 58-75: {err(dyn('report model'), F18, 58, 75, .5, mae):.1f} / {err(O('car'), F18, 58, 75, .5, mae):.1f} kV mean abs")
for lo, hi in ((76.2, 80.4), (80.4, 81.7), (81.7, 82.9)):
    print(f"  r {lo}-{hi}: frequency {err(F['base'], F['pmu'], lo, hi):.3f} / {err(O('f'), F['pmu'], lo, hi):.3f} Hz (best run against Fig 1-10: {err(O('f'), f110, lo, hi):.3f}); exchange {err(P['base'], P['pmu'], lo, min(hi, 82)):.0f} / {err(O('pex'), P['pmu'], lo, min(hi, 82)):.0f} MW;"
          f" La Cereal {err(U['base'], U['pmu'], lo, hi):.1f} / {err(O('mad'), U['pmu'], lo, hi):.1f} kV")
def cross(z, lim, t0): i = np.flatnonzero((z[0] > t0) & (z[1] < lim)); return float(z[0][i[0]]) if len(i) else np.nan
def zero(z): i = np.flatnonzero((z[0] > 78.5) & (z[1] < -1500))[0]; return float(z[0][i:][np.flatnonzero(z[1][i:] > 0)[0]])
for lim in (49.5, 49.0, 48.5, 48.0): print(f"  f < {lim} Hz: measured {cross(F['pmu'], lim, 76.5):.2f}, report {cross(F['base'], lim, 76.5):.2f}, best run {cross(O('f'), lim, 76.5):.2f}")
w = np.flatnonzero((c["brkfr"] > .5) & (r > 76)); sep = float(r[w[0]]); print(f"  exchange back through zero: measured {zero(P['pmu']):.2f}, report {zero(P['base']):.2f}, best run {zero(O('pex')):.2f}; tie opened: event list (Table 3-1) 81.41-81.44, best run {sep:.2f}")
K = dict(c="k", lw=2.2); B = dict(c="#1f6fb2", lw=1.4); R = dict(c="#c2410c", lw=1.5); fig, ax = plt.subplots(4, 1, figsize=(10, 14))
x = ax[0]; x.plot(*F18, **K, label="Measured (Fig. 1-8, p. 15)"); x.plot(*dyn("report model"), **B, label="Report simulation, DynaFlow (Fig. 4-99, p. 305)"); x.plot(r, c["car"], **R, label="Our best run"); x.set(xlim=(0, 76), ylim=(400, 440), ylabel="kV", title="(a) Before the collapse: voltage at Carmona 400 kV")
x = ax[1]; x.plot(*F["pmu"], **K, label="Measured, PMU (Fig. 4-89, p. 299)"); x.plot(*f110, c="0.55", lw=1.6, ls="--", label="Measured, used for Part I (Fig. 1-10, p. 16)"); x.plot(*F["base"], **B, label="Report simulation (Fig. 4-89, p. 299)"); x.plot(r, c["f"], **R, label="Our best run"); x.set(ylim=(47.3, 50.1), ylabel="Hz", title="(b) Collapse: frequency")
x = ax[2]; x.plot(*P["pmu"], **K, label="Measured, PMU (Fig. 4-91, p. 300; named \"Simulation\" there by mistake)"); x.plot(*P["base"], **B, label="Report simulation (Fig. 4-91, p. 300; named \"PMUs\" there by mistake)"); x.plot(r, c["pex"], **R, label="Our best run")
x.axvline(81.407, c="k", ls=":", lw=1.2, label="Tie to France opened, real event (Table 3-1)"); x.axvline(sep, c="#c2410c", ls=":", lw=1.2, label="Tie to France opened, our best run"); x.set(ylim=(-5000, 6500), ylabel="MW", title="(c) Collapse: exchange with France (positive = export)")
x = ax[3]; x.plot(*U["pmu"], **K, label="Measured, PMU (Fig. 4-90, p. 299)"); x.plot(*U["base"], **B, label="Report simulation (Fig. 4-90, p. 299)"); x.plot(r, c["mad"], **R, label="Our best run"); x.set(ylim=(395, 500), ylabel="kV", title="(d) Collapse: voltage at La Cereal 400 kV (near Madrid)", xlabel="Seconds after 12:32:00")
for x in ax: x.grid(alpha=.3); x.legend(fontsize=7.5, loc="best"); x.title.set_fontsize(10)
for x in ax[1:]: x.set_xlim(76, 83)
fig.tight_layout(); fig.savefig(os.path.join(a.out, "event_check.png"), dpi=130); fig.savefig(os.path.join(a.out, "event_check.pdf"))
