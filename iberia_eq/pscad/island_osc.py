r"""Post-separation island oscillation (RUNLOG S34b sec 44, agent claude-main): which machines swing, at what frequency.

usage: python iberia_eq/pscad/island_osc.py <run> [--win 81.6 84.4] [--work v33k2fx]
For every SyncUnit / PumpUnit Wspd in the stage-C record: P0 (from the build map, q_hold_check.umap), mean speed, peak-peak
of the detrended speed in the window (Hz equivalent), dominant frequency (FFT) and phase vs the largest swinger.
Units in antiphase at one frequency = an inter-machine mode; all in phase = a common (governor / load) mode.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--win", type=float, nargs=2, default=[81.6, 84.4]); ap.add_argument("--work", default="v33k2fx")
A = ap.parse_args(); t, c = load(os.path.join(RUNS, A.run), "v2"); r = t - 12.0
sys.argv = [sys.argv[0], "x", "--at", "0", "--works", A.work]
import q_hold_check as Q                                                         # reuse its map reader only
um = Q.umap(A.work)
m = (r >= A.win[0]) & (r <= A.win[1]); rr = r[m]; dt = np.median(np.diff(rr))
rows = []
for k in sorted(x for x in c if x.endswith(":Wspd")):
    u = k.split(":")[0]; w = c[k][m] / (2 * np.pi)                                    # Wspd is rad/s
    if not np.isfinite(w).all() or np.ptp(w) == 0: continue
    x = w - np.polyval(np.polyfit(rr, w, 2), rr); F = np.fft.rfft(x * np.hanning(len(x))); fr = np.fft.rfftfreq(len(x), dt)
    j = 1 + np.argmax(abs(F[1:])); rows.append((u, um.get(u, (np.nan, np.nan))[0], w.mean(), np.ptp(x), fr[j], np.angle(F[j], deg=True), F[j]))
ref = max(rows, key=lambda q: q[3])
print(f"{A.run}: window r {A.win[0]}-{A.win[1]}, dominant swinger {ref[0]} (P0 {ref[1]:g})")
print(f"{'unit':16s} {'P0 MW':>8s} {'f mean':>7s} {'pp Hz':>6s} {'f_osc':>6s} {'phase':>6s}")
for u, p0, fm, pp, fo, ph, Fj in sorted(rows, key=lambda q: -q[3]):
    print(f"{u:16s} {p0:8.0f} {fm:7.3f} {pp:6.3f} {fo:6.2f} {((ph - ref[5] + 180) % 360) - 180:6.0f}")
ap2 = os.environ.get("ISLAND_OSC_FIG")                                           # figure: Catalan units vs the rest vs the report
if ap2:
    import csv; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    rows_ = [(float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig1-10.csv"), encoding="utf-8")) if q["f_iberia_Hz"]]
    mm = (r >= 76) & (r <= 84.5); fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(*zip(*rows_), color="k", lw=2.4, label="report Fig 1-10 (Iberia)")
    lab = {1045: "G2 Catalan nuclear 1,045 MW", 1692: "G3 Catalan nuclear 1,692 MW", 535: "E3 embedded 535 MW"}
    rest = []
    for k in sorted(x for x in c if x.endswith(":Wspd") and x.startswith("SyncUnit")):
        u = k.split(":")[0]; p0 = um.get(u, (np.nan,))[0]; w = c[k][mm] / (2 * np.pi)
        if p0 in (1045, 1692) or (p0 == 535 and w[-1] > 55): ax.plot(r[mm], w, lw=1.4, label=lab[p0])
        elif p0 not in (-795, 0, 4033.4) and np.isfinite(p0): rest.append(w)
    ax.plot(r[mm], np.mean(rest, axis=0), color="tab:gray", lw=1.4, label="mean of the other Iberian units")
    ax.set_ylim(47.5, 54); ax.set_xlim(76, 84.5); ax.grid(alpha=.3); ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("Hz (rotor speed)")
    ax.axvline(82.70, color="tab:blue", ls=":"); ax.axvline(83.59, color="tab:orange", ls=":")
    ax.text(82.72, 53.6, "report trips G2 82.70 / G3 83.59", fontsize=8)
    ax.set_title(f"{A.run}: the island 'oscillation' is the Catalan units pole-slipping"); ax.legend(fontsize=8, loc="upper left")
    plt.tight_layout(); plt.savefig(ap2, dpi=130); print("written", ap2)
