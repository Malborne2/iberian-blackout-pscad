r"""Carmona voltage references (S31 sec 86; revised S32 sec 18 after the claude-mac audit of every Carmona figure).

Two report figures, each used as printed and never stitched together (owner's decision, S32 sec 18):
  fig18()  Fig 1-8 (p.15, PDF vectors, data/targets_fig1-8.csv), r 0-78.8: Carmona 400 kV. Anchors: the three Carmona PMU
           cursor values printed in Figs 3-27/3-28 (p.149: 425.51 kV at r 64.66, 427.59 at 76.42, 432.02 at 77.52) read
           +0.0 / +0.0 / +0.7 kV on Fig 1-8; footnote 72 and the Fig 2-4 SCADA give 409.1 kV at r 0; Figs 3-7a, 4-78 and
           the Fig 4-99 PMU trace agree to +0.15 / +0.11 / +0.5 kV before the cascade (rms/carmona_audit/reconcile.py).
  fig37b() Fig 3-7b (p.129, data/targets_fig3-7b.csv), r 70-83.6, the only vector trace after r 78.8 at the Carmona level.
           Captioned "400 kV maximum", but it is not the network maximum: [FR] p.123 gives the PMU maximum 442.5 kV at
           12:33:17 and 451.4 kV at 12:33:18, about 10 kV above it; it matches the Fig 3-27/3-28 Carmona read-outs to
           +0.2 / +0.3 kV and Fig 1-8 before the cascade (Fig 3-7a: +0.15 kV), but runs about 2 kV above Fig 1-8 during
           r 76.3-78.8. Compare it with the model's Carmona bus, not with the model's network maximum.
  Fig 1-10's voltage (p.16) reads a constant +5.7 kV (sd 0.3) above all of these and is no longer used for voltage;
  Fig 3-6's upper trace carries the same offset.
Model side, not a figure correction: ZOFF = 413.0 - 409.1. WAN is the Seville-zone equivalent, initialised to the Fig 2-4
  SCADA zone mean 413 kV (pp_v2 VT), Carmona read 409.1 kV. Overlays draw WAN as is and WAN - ZOFF; the report curves are
  never shifted.
ref() -> (t, V) = Fig 1-8 + ZOFF, r 0-78.8 only (the WAN target used by score_all, volt_match, lsq_block12, stage_check,
  fidelity_v2; none of them reads past r 78.8). env CARMONA_REF=fig110 restores the sec 79 reference.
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
    t, v = fig18(); return t, v + ZOFF
def fig18():
    """Fig 1-8 as digitised, less the points that fall on the chart's dashed event markers (r 78.00: 425.8 kV in a
    432 kV plateau): a point more than 2.5 kV from the median of its 7 neighbours is dropped."""
    F = _rd("1-8"); t, v = F["t_sim_s"], F["V_carmona_kV"]
    k = np.array([abs(v[i] - np.median(v[max(0, i - 3):i + 4])) < 2.5 for i in range(len(v))]); return t[k], v[k]
def fig37b():
    F = _rd("3-7b"); return F["t_sim_s"], F["Vmax_400kV"]
def fig499():
    """Fig 4-99 Carmona PMU trace (raster, about 1.1 s per pixel; level check only), from rms/carmona_audit."""
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "carmona_audit", "carmona_reconcile.npz"))
    return d["F499_t"], d["F499_v"]
if __name__ == "__main__":
    t, v = ref(); print(f"Fig 1-8 + ZOFF r {t[0]:g}..{t[-1]:g}; Fig 3-7b r {fig37b()[0][0]:g}..{fig37b()[0][-1]:g}"); print(" ".join(f"r {x:g}: {np.interp(x, t, v):.1f}" for x in (0, 30, 50, 57, 70, 76, 77, 78)))
