r"""Carmona voltage reference for the model's WAN zone bus (S31 sec 86). Shared by score_all, volt_match, lsq_block12.

ref() -> (t [s after 12:32:00], V [kV]) to compare with the model's WAN bus voltage.
Sources ([FR], digitised in data/targets_fig*.csv):
  Fig 1-8 (p.15, PDF vectors, digitise_fig1_8.py), r 0-78.8: Carmona 400 kV; agrees with Fig 3-5 (p.127, REE PMU) to
    +0.06 kV mean (sd 0.5) over r 0-63.8, with footnote 72 (p.224: 409.1 kV at 12:32:00) and with Fig 4-78 (p.287, REE).
  Fig 1-10 (p.16), r > 78.8 only: reads +5.95 kV (sd 0.84) above Fig 1-8 over r 50-78 at every instant, while the
    WAMS Carmona channel ES-ONA4DRO (Figs 2-44, 2-62) agrees with the REE series: Fig 1-10 carries a constant bias, so
    it is used with that bias removed (shape only, after r 78.8).
  Zone offset: WAN is the Seville-zone equivalent (Guillena, Don Rodrigo, ...); its pre-event target is the Fig 2-4 SCADA
    zone mean 413 kV (pp_v2 VT); Carmona read 409.1 kV: Carmona = WAN - 3.9 kV [inf: constant during the event]. Carmona
    sits below every neighbouring model bus at r 0 (GRA 412, BAD 413, SCE 417): a load pocket with no model bus or line
    point equivalent, so the comparison is WAN against Carmona + 3.9 kV.
env CARMONA_REF=fig110 restores the sec 79 reference (Fig 3-5 + 5.8 kV before r 50, Fig 1-10 after).
"""
import csv, os
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
ZOFF = 413.0 - 409.1
def _rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
def ref():
    A35, B110 = _rd("3-5"), _rd("1-10"); mb = np.isfinite(B110["V_carmona_kV"])
    if os.environ.get("CARMONA_REF") == "fig110":
        ov = (B110["t_sim_s"] >= 50) & (B110["t_sim_s"] <= A35["t_sim_s"].max()) & mb
        csh = float(np.mean(B110["V_carmona_kV"][ov] - np.interp(B110["t_sim_s"][ov], A35["t_sim_s"], A35["V_carmona_kV"])))
        m35 = A35["t_sim_s"] < 50
        return (np.r_[A35["t_sim_s"][m35], B110["t_sim_s"][mb & (B110["t_sim_s"] >= 50)]],
                np.r_[A35["V_carmona_kV"][m35] + csh, B110["V_carmona_kV"][mb & (B110["t_sim_s"] >= 50)]])
    F18 = _rd("1-8"); te = F18["t_sim_s"].max()
    ov = (B110["t_sim_s"] >= 50) & (B110["t_sim_s"] <= 78) & mb
    bias = float(np.mean(B110["V_carmona_kV"][ov] - np.interp(B110["t_sim_s"][ov], F18["t_sim_s"], F18["V_carmona_kV"])))
    m = mb & (B110["t_sim_s"] > te)
    return np.r_[F18["t_sim_s"], B110["t_sim_s"][m]], np.r_[F18["V_carmona_kV"], B110["V_carmona_kV"][m] - bias] + ZOFF
if __name__ == "__main__":
    t, v = ref(); print(" ".join(f"r {x:g}: {np.interp(x, t, v):.1f}" for x in (0, 30, 50, 57, 70, 76, 77, 78, 79, 80)))
