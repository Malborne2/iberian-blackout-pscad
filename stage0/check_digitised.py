r"""Cross-check of the digitised report figures (data/targets_*.csv) against numbers stated in the report text and
tables (S31 sec 52, owner's request). Times in s after 12:32:00.

usage: python stage0\check_digitised.py          (prints one line per anchor; writes stage0\check_digitised.png)
Anchor sources (every value in iberia_eq/SOURCES.md):
  [FR] p.123 400 kV system maximum 442.5 kV at 12:33:17, 451.4 kV at 12:33:18; p.126 "exceeded 440 kV" at 16.680;
  [FR] p.~125 Cáceres TS3 PMU 432.78 kV at 16.443, 440.0 kV at 16.680 (a lower bound for the system maximum);
  [FR] p.197-200 Spanish frequency 49.5 / 49.3 / 49.0 / 48.8 / 48.6 / 48.4 / 48.2 / 48.0 Hz at 20.180 / 20.500 / 20.600 /
  20.760 / 21.000 / 21.380 / 21.820 / 22.040 (pump and LFDD steps); p.16 "around 49 Hz" at 20.560;
  [FR] Table 3-1 cumulative imbalance (event 1 step + events 2a..8b) at 57.22 / 76.9 / 78 / 79 / 79.62;
  [CA] p.54, p.105: Spain-France exchange: import peak 4,609 MW (AC) at 19.620, zero at 20.260, export 5,587 MW at 20.520;
  [CA] p.87-88: Spain's export fell by 1,030 MW between 12:32:00 and 12:32:57.
"""
import csv, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
def rd(n):
    rows = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(r[k]) if r[k] else np.nan for r in rows]) for k in rows[0] if k != "source"}
F = {n: rd(n) for n in ("1-10", "3-5", "3-7a", "3-7b", "4-89", "4-90", "4-91")}
def at(n, col, t):
    d = F[n]; ok = np.isfinite(d[col]); x, y = d["t_sim_s"][ok], d[col][ok]
    return float(np.interp(t, x, y)) if x[0] <= t <= x[-1] else np.nan
def tcross(n, col, thr):
    d = F[n]; ok = np.isfinite(d[col]); x, y = d["t_sim_s"][ok], d[col][ok]; k = np.where(y < thr)[0]
    return float(np.interp(thr, [y[k[0]], y[k[0] - 1]], [x[k[0]], x[k[0] - 1]])) if len(k) and k[0] > 0 else np.nan
rows = []
def chk(what, src, fig, val, ref, unit, tol):
    d = val - ref; rows.append((what, src, fig, val, ref, d, unit, abs(d) <= tol))
# 400 kV maximum
for t, v, src in ((77.0, 442.5, "[FR] p.123"), (78.0, 451.4, "[FR] p.123")):
    for n in ("3-7a", "3-7b"): chk(f"Vmax at {t}", src, n, at(n, "Vmax_400kV", t), v, "kV", 2.0)
for n in ("3-7a", "3-7b"): chk("Vmax at 76.68 (>=440)", "[FR] p.126 / Caceres PMU", n, at(n, "Vmax_400kV", 76.68), 440.0, "kV", 2.0)
chk("Vmax at 76.443 (>= Caceres 432.78)", "[FR] Caceres PMU", "3-7b", at("3-7b", "Vmax_400kV", 76.443), 432.78, "kV", 2.0)
# frequency crossings
for thr, t, src in ((49.5, 80.18, "[FR] p.197"), (49.3, 80.50, "[FR] p.197"), (49.0, 80.60, "[FR] p.200"), (48.8, 80.76, "[FR] p.200"),
                    (48.6, 81.00, "[FR] p.200"), (48.4, 81.38, "[FR] p.200"), (48.2, 81.82, "[FR] p.200"), (48.0, 82.04, "[FR] p.200")):
    chk(f"f < {thr} Hz crossing", src, "1-10", tcross("1-10", "f_iberia_Hz", thr), t, "s", 0.1)
    chk(f"f < {thr} Hz crossing", src, "4-89", tcross("4-89", "f_pmu_Hz", thr), t, "s", 0.1)
chk("f at 80.56 (~49 Hz)", "[FR] p.16", "1-10", at("1-10", "f_iberia_Hz", 80.56), 49.0, "Hz", 0.1)
# exchange (Fig 4-91: Spain-France, PMU; sign: import negative in the file?)
for t, p, src in ((79.62, -3807.0, "[CA] p.105 net import peak (AC 4,609 - HVDC 802)"), (80.26, 0.0, "[CA] p.105 zero"), (80.52, 5587.0, "[CA] p.105 export peak")):
    v = at("4-91", "P_pmu_MW", t); chk(f"ES-FR P at {t}", src, "4-91", v, p if np.isnan(v) or np.sign(v) == np.sign(p) or p == 0 else -p, "MW", 300.0)
chk("export drop 0 -> 57 s", "[CA] p.87-88", "3-5", at("3-5", "P_exchange_MW", 0.0) - at("3-5", "P_exchange_MW", 56.0), 1030.0, "MW", 150.0)
# cumulative imbalance (Table 3-1: event 1 317 + 2a/2b 208 = 525 before event 3; + 355 Granada)
for n in ("3-7a",): chk("imbalance 50 s (event 1 + 2a/2b)", "[FR] Table 3-1", n, at(n, "cum_imbalance_MW", 56.0), 525.0, "MW", 40.0)
for n in ("3-7a", "3-7b"): chk("imbalance 70 s (+ Granada 355)", "[FR] Table 3-1", n, at(n, "cum_imbalance_MW", 70.0), 880.0, "MW", 40.0)
print(f"{'check':38s} {'source':28s} {'fig':5s} {'digitised':>10s} {'report':>9s} {'diff':>8s}  ok")
for w, s, n, v, r, d, u, ok in rows: print(f"{w:38s} {s:28s} {n:5s} {v:10.2f} {r:9.2f} {d:+8.2f} {u:3s} {'yes' if ok else 'NO'}")
# figure: digitised lines with the text anchors
fig, ax = plt.subplots(3, 1, figsize=(11, 11))
ax[0].plot(F["3-7a"]["t_sim_s"], F["3-7a"]["Vmax_400kV"], label="Fig 3-7a (digitised)"); ax[0].plot(F["3-7b"]["t_sim_s"], F["3-7b"]["Vmax_400kV"], label="Fig 3-7b")
ax[0].plot(F["1-10"]["t_sim_s"], F["1-10"]["V_carmona_kV"], label="Fig 1-10 Carmona"); ax[0].plot(F["3-5"]["t_sim_s"], F["3-5"]["V_carmona_kV"], label="Fig 3-5 Carmona")
ax[0].plot(F["4-90"]["t_sim_s"], F["4-90"]["V_pmu_pu"] * 400, label="Fig 4-90 La Cereal PMU")
ax[0].plot([77, 78], [442.5, 451.4], "r*", ms=12, label="[FR] p.123 system max"); ax[0].plot([76.443, 76.68], [432.78, 440.0], "k^", ms=8, label="[FR] Cáceres TS3 PMU")
ax[0].set_xlim(50, 85); ax[0].set_ylim(400, 470); ax[0].set_ylabel("kV")
ax[1].plot(F["1-10"]["t_sim_s"], F["1-10"]["f_iberia_Hz"], label="Fig 1-10 Iberia"); ax[1].plot(F["4-89"]["t_sim_s"], F["4-89"]["f_pmu_Hz"], label="Fig 4-89 PMU")
ax[1].plot([80.18, 80.5, 80.6, 80.76, 81.0, 81.38, 81.82, 82.04], [49.5, 49.3, 49.0, 48.8, 48.6, 48.4, 48.2, 48.0], "r*", ms=10, label="[FR] p.197-200 threshold crossings")
ax[1].set_xlim(75, 85); ax[1].set_ylim(47.5, 50.1); ax[1].set_ylabel("Hz")
ax[2].plot(F["4-91"]["t_sim_s"], F["4-91"]["P_pmu_MW"], label="Fig 4-91 ES-FR PMU"); ax[2].plot([79.62, 80.26, 80.52], [-3807, 0, 5587], "r*", ms=10, label="[CA] p.105")
ax[2].set_xlim(75, 85); ax[2].set_ylabel("MW"); ax[2].set_xlabel("s after 12:32:00")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_digitised.png"), dpi=100)
