# Our runs against the what-if simulations of the Final Report

Script: `report_variants.py` (reads the plotted curves from the vector drawings of the PDF; axis fit error below 0.1 %). Curves: `report_variants.csv`.
r = seconds after 12:32:00. The panel's model is a detailed RMS model of the Spanish and Portuguese grids (p. 297). It starts at 12:33:16 and
plants trip on their own protection after Badajoz 4a (p. 299). Ours is a reduced EMT model with relay settings per plant.

## Direct comparison (same change, plotted curves available)

| Change | Report figures | Our run | Verdict of both | Loss of step: shift, report / ours | 47.5 Hz reached: shift, report / ours |
|---|---|---|---|---|---|
| Inertia +20 % | 4-95, 4-96 (p. 302) | P7 v79hkgDc | Collapse | +0.17 / +0.07 s | -0.84 / +0.30 s (opposite sign) |
| HVDC 1 GW export to 1 GW import at r 79.5 | 4-97, 4-98 (p. 303) | P6b v68limP6bT_1000c | Collapse | +0.14 / +0.54 s | -1.15 / +0.78 s (opposite sign) |
| No load shedding | 4-116, 4-117 (p. 312-313) | C1 v68limC1B_1c | Collapse, frequency falls faster | 0.00 / 0.00 s | -1.01 / -0.98 s |
| Load shedding exactly as planned | 4-93, 4-94 (p. 301) | C2 v68limC2B_1c | Collapse, frequency falls more slowly | 0.00 / 0.00 s | not reached by r 83 / +0.86 s |
| Eight 250 MVA condensers | 4-114, 4-115 (p. 311) | P4 v76p4nkgDc | Collapse prevented | no loss of step | 49.933 / 49.968 Hz at r 95 |

Loss of step = the exchange with France swings back through zero. Exchange at r 95 with condensers: -882 MW (report), -406 MW (ours);
change from r 76.2: -623 / -551 MW.
Load shedding as planned raises the frequency at r 83 by 0.25 Hz (report, 47.47 to 47.72) and 0.30 Hz (ours, 47.94 to 48.24).

## Which model is closer to the event (no measure; `report_event.png`)
| Quantity | Measured | Report model | Our best run v68gw4S1Y6k3ec | Our Part II base case |
|---|---|---|---|---|
| Exchange back through zero (loss of step) | r 80.28 | 80.21 | 80.30 | 80.49 |
| France exchange settles after the tie opens | r 81.51 | 81.32 | 81.55 | 81.9 |
| Largest import | 3.78 GW | 3.57 | 2.44 | 2.44 |
| Exchange, RMS error r 76.2-80 / 80-81.9 | | 242 / 1,310 MW | 678 / 1,915 MW | |
| Frequency, RMS error | | 0.03 / 0.08 Hz | 0.06 / 0.17 Hz | |
| Voltage Madrid area, RMS error (for information: our bus is a zone equivalent, not La Cereal; not shown in figures) | | 5.6 / 13.0 kV | 5.0 / 12.6 kV | |

The report model is closer in exchange and frequency; our best run is closer in the time of loss of step; voltage is about equal. After r 82 our
voltage at La Cereal is 17 kV too high on average (at most 20 kV; Part I curve definition). Labelled figure of all curves with their
source: `fig_event_check.py`. The Part II base cases (slow reactive control frozen, 4a forced) lose step 0.2 s later than our best run: that is the
delay visible in `report_variants.png`.

Exchange curves: Fig 4-93 (p. 301) shows the measurement and the base simulation with the right names.

## What does not match
- Without a measure, our import maximum is 2.4 GW; the report model gives 3.6 GW and the measurement 3.8 GW.
- With more inertia or HVDC reversal, the report's frequency falls faster after the loss of step (more plants disconnect in the fast transient).
  In our model it falls more slowly: all ten plants have already tripped. The verdict is the same, this detail is not.
- Our condensers are connected from r 0 and lower the voltage before r 76; the report adds them to its 12:33:16 base case.

## Indirect comparison (different method or size)
- More reactive margin of the generators, Fig 4-112 (p. 309): Carmona stays at about 415 kV. Quasi-static model that ignores the AVR limiters. Our P3
  (requirement of the rules only) collapses. This is no contradiction: the assumed margin differs.
- One 150 Mvar reactor at Caparacena just before Granada, Fig 4-113 (p. 310): lower voltage, "beneficial", but no statement on the cascade. Our P2r
  (v68limP2r_1c, reactor from r 55.5, nothing forced): no plant trips up to r 100. Carmona stays flat in both models (r 60-75: 411-414 kV report, 420-421 kV
  ours; measured rise to 427 kV). `fig_reactor_granada.py`. The report's curve after r 75 is not used: quasi-static model, p. 304. The conclusion (p. 316) says automatic reactors would have limited the voltage and avoided further trips. Our P2 agrees and gives the size: 1,000-1,500 Mvar in the south after 1 s.
- Section 4.2 varies inertia, condensers, STATCOMs, PSS and HVDC controls for the damping of the 0.2 Hz oscillation only, not for the cascade.

## New runs for the missing cases (specified 2026-12-27)
| Code | Case | Change | Start | Compare with |
|---|---|---|---|---|
| C2 | Load shedding exactly as planned | `patch_perfect_shed.py --on=1`: Spain 45.0 % (was 28.7), Portugal 42.9 % (was 33.3) | r 76, base B | Fig 4-93, 4-94 (`report_variants.py`) |
| P2r | 150 Mvar reactor in Granada | `patch_auto_shunt.py --mvar 150 --only GRA`, on at r 55.5-56.5, every plant on its own relay | r 55, best-run chain | Fig 4-113, Carmona |
| P3F | Tighter voltage control of the synchronous units | G1-G8: Kdrp 8, Kiq 0.0097 (G6, G7 unchanged 0.0146), limit 0.45 p.u. | r 0 restart, base D | Fig 4-112, Carmona |

In the report the reactor acts at about r 47-49 and Carmona no longer jumps at Granada's trip time (r 56); our snapshot starts at r 55, so ours acts later.
DynaFlow figures 4-99 to 4-113 are pictures; `iberia_eq/rms/digitise_fig4_99_113.py` reads them (1 pixel = 1.1 s and 0.25 kV).

## Not simulated in the report
P1 (voltage control of renewable plants), GFM, P2 sizes and delays, P4b as a separate case, P5 / P5a / P5c (relay settings), P6a, P8, P10.
