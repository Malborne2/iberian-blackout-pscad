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
| Eight 250 MVA condensers | 4-114, 4-115 (p. 311) | P4 v76p4nkgDc | Collapse prevented | no loss of step | 49.933 / 49.968 Hz at r 95 |

Loss of step = the exchange with France swings back through zero. Exchange at r 95 with condensers: -882 MW (report), -406 MW (ours);
change from r 76.2: -623 / -551 MW.

## What does not match
- Without a measure, our import maximum is 2.4 GW; the report model gives 3.6 GW and the measurement 3.8 GW. We lose step 0.3 s later.
- With more inertia or HVDC reversal, the report's frequency falls faster after the loss of step (more plants disconnect in the fast transient).
  In our model it falls more slowly: all ten plants have already tripped. The verdict is the same, this detail is not.
- Our condensers are connected from r 0 and lower the voltage before r 76; the report adds them to its 12:33:16 base case.

## Indirect comparison (different method or size)
- Perfect load shedding, Fig 4-93, 4-94 (p. 301): collapse. No run of ours yet.
- More reactive margin of the generators, Fig 4-112 (p. 309): Carmona stays at about 415 kV. Quasi-static model that ignores the AVR limiters. Our P3
  (requirement of the rules only) collapses. This is no contradiction: the assumed margin differs.
- One 150 Mvar reactor at Caparacena just before Granada, Fig 4-113 (p. 310): lower voltage, "beneficial", but no statement on the cascade. The conclusion
  (p. 316) says automatic reactors would have limited the voltage and avoided further trips. Our P2 agrees and gives the size: 1,000-1,500 Mvar in the south after 1 s.
- Section 4.2 varies inertia, condensers, STATCOMs, PSS and HVDC controls for the damping of the 0.2 Hz oscillation only, not for the cascade.

## Not simulated in the report
P1 (voltage control of renewable plants), GFM, P2 sizes and delays, P4b as a separate case, P5 / P5a / P5c (relay settings), P6a, P8, P10.
