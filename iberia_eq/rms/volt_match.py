r"""Voltage match of twin replays against every report voltage measurement (S31 sec 79).
usage: python volt_match.py <twin tag> ... [--detail]        (reads sweep/cal_<tag>.npz; real time, r = t - 12)
Comparisons (model bus <- report measurement):
  WAN    <- Carmona PMU, Fig 3-5 (r -4..64) and Fig 1-10 (r 50..83): bias / RMSE per window
  max of the Spanish 400 kV buses <- Fig 3-7a (digitised) and [FR] p.123 text (442.5 kV at 77, 451.4 at 78)
  BAD-TS <- Badajoz TS1 SCADA evacuation bay 434.0 at r 70; BAD <- busbars 430.5 / 429.9 ([FR] p.122)
  CAC    <- Caceres TS3 PMU 431.72 at r 76.42 ([FR] p.122); GRA <- Granada 400 kV side 417.9 at r 57.2 ([FR] p.122)
  MAD    <- La Cereal PMU, Fig 4-90 (r 76..83, pu of 400 kV)
  every zone <- Fig 2-4 SCADA zone mean at r 0 (pp_v2 VT)
Score = RMS of all point errors and window RMSEs up to r 79.6 (the voltage-driven part)."""
import os, csv, os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
F35, F110, F37, F490 = rd("3-5"), rd("1-10"), rd("3-7a"), rd("4-90")
# Carmona: Fig 1-10 reads 5.7-6.1 kV above Fig 3-5 at every common instant (r 50-63.8; SOURCES sec 14). Fig 1-10's level agrees with
# Fig 2-4 SCADA (WAN substations 413-414 at r 0), Badajoz SCADA r 70, Caceres PMU r 76.42 and the [FR] p.123 text maxima; Fig 3-5 and
# Fig 3-7a (= Fig 3-5 level) sit below all of them (S31 sec 79). Reference: Fig 3-5 shape + the overlap offset before r 50, Fig 1-10 after.
_ov = (F110["t_sim_s"] >= 50) & (F110["t_sim_s"] <= F35["t_sim_s"].max())
CSH = float(np.mean(F110["V_carmona_kV"][_ov] - np.interp(F110["t_sim_s"][_ov], F35["t_sim_s"], F35["V_carmona_kV"])))
if "--fig35-level" in sys.argv: CSH = 0.0
m35 = F35["t_sim_s"] < 50
tc = np.r_[F35["t_sim_s"][m35], F110["t_sim_s"][F110["t_sim_s"] >= 50]]
vc = np.r_[F35["V_carmona_kV"][m35] + CSH, F110["V_carmona_kV"][F110["t_sim_s"] >= 50] - (CSH if "--fig35-level" in sys.argv else 0)]
if "--fig35-level" in sys.argv:
    vc = np.r_[F35["V_carmona_kV"][m35], F110["V_carmona_kV"][F110["t_sim_s"] >= 50] - float(np.mean(F110["V_carmona_kV"][_ov] - np.interp(F110["t_sim_s"][_ov], F35["t_sim_s"], F35["V_carmona_kV"])))]
if "--fig35-level" not in sys.argv:
    from carmona_ref import ref as _cref; tc, vc = _cref()                   # sec 86: Fig 1-8 + zone offset (env CARMONA_REF=fig110: old)
print(f"Carmona reference: {'Fig 3-5 level' if '--fig35-level' in sys.argv else ('Fig 1-10 level' if os.environ.get('CARMONA_REF') == 'fig110' else 'Fig 1-8 + 3.9 kV zone offset (sec 86)')} (Fig 1-10 - Fig 3-5 overlap offset {float(np.mean(F110['V_carmona_kV'][_ov] - np.interp(F110['t_sim_s'][_ov], F35['t_sim_s'], F35['V_carmona_kV']))):+.1f} kV)")
VT = {"GRA": 412, "WAN": 413, "BAD": 412, "CAC": 406, "SCE": 417, "MAD": 405, "CYL": 405, "NW": 405, "N": 409, "ARA": 410, "CAT": 400, "VAL": 413, "SE": 408}
SP = ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")
W = ((0, 30), (30, 57), (57, 76), (76, 79.6))
W2 = ((79.6, 81.5),)
det = "--detail" in sys.argv
print(f"{'tag':12s} " + " ".join(f"Carm{a:g}-{b:g}" for a, b in W) + " | max37a 0-76 76-79.6 | txt77 txt78 | BADts70 BAD70 CAC76 GRA57 | SCADA r0 rms | SCORE")
for tg in [x for x in sys.argv[1:] if not x.startswith("--")]:
    d = np.load(os.path.join(H, "sweep", f"cal_{tg}.npz"), allow_pickle=True); r = d["t"] - 12; b = list(d["buses"])
    V = d["V"] * (400 if d["V"].max() < 5 else 1); v = lambda n: V[:, b.index(n)]
    ok = np.isfinite(V).all(1) & (np.abs(V).max(1) < 600); r, V = r[ok], V[ok]
    E = []; out = []
    for a, b_ in W:
        m = (tc >= a) & (tc < b_); e = np.interp(tc[m], r, v("WAN")) - vc[m]; out.append(f"{e.mean():+5.1f}/{np.sqrt((e ** 2).mean()):4.1f}"); E.append(np.sqrt((e ** 2).mean()))
    vm = V[:, [b.index(x) for x in SP]].max(1)
    for a, b_ in ((0, 76), (76, 79.6)):
        m = (F37["t_sim_s"] >= a) & (F37["t_sim_s"] < b_); e = np.interp(F37["t_sim_s"][m], r, vm) - F37["Vmax_400kV"][m]; out.append(f"{e.mean():+5.1f}")
    txt = [np.interp(77, r, vm) - 442.5, np.interp(78, r, vm) - 451.4]; out += [f"{x:+5.1f}" for x in txt]; E += [abs(x) for x in txt]
    pts = [np.interp(70, r, v("BAD-TS")) - 434.0, np.interp(70, r, v("BAD")) - 430.2, np.interp(76.42, r, v("CAC")) - 431.72, np.interp(57.2, r, v("GRA")) - 417.9]
    out += [f"{x:+5.1f}" for x in pts]; E += [abs(x) for x in pts]
    k0 = np.argmin(abs(r - 0)); sc = [V[k0, b.index(z)] - t_ for z, t_ in VT.items() if z in b]; out.append(f"{np.sqrt(np.mean(np.square(sc))):4.1f}")
    E.append(np.sqrt(np.mean(np.square(sc))))
    print(f"{tg:12s} " + " ".join(out[:4]) + " | " + " ".join(out[4:6]) + " | " + " ".join(out[6:8]) + " | " + " ".join(out[8:12]) + f" | {out[12]} | {np.sqrt(np.mean(np.square(E))):5.2f}")
    k0c = np.interp(0, r, v("WAN")) - np.interp(0, tc, vc)           # Carmona representativeness offset at r 0 (zone mean vs one PMU)
    sh_ = []
    for a, b_ in W:
        m = (tc >= a) & (tc < b_); e = np.interp(tc[m], r, v("WAN")) - k0c - vc[m]; sh_.append(f"{e.mean():+5.1f}/{np.sqrt((e ** 2).mean()):4.1f}")
    print(f"{'':12s} Carmona shape (r 0 offset {k0c:+.1f} removed): " + " ".join(sh_))
    if det: print("   SCADA r0: " + " ".join(f"{z} {V[k0, b.index(z)] - t_:+.1f}" for z, t_ in VT.items() if z in b))
