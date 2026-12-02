# Fidelity of `rp_forced` against the Final Report

model samples to t = 86.22 s (report time 56.22 s); t0 = 30.0 s = 12:32:00

RES instance matching by rating: 21 plants, scale 0.004227; uncertain matches (>15 % off): 19
  RES_Plant(0) -> R4_Badajoz5b1: estimated S 874 vs 131 MVA
  RES_Plant(1) -> R10_Malaga: estimated S 1215 vs 171 MVA
  RES_Plant(3) -> A8_PTS: estimated S 177 vs 2979 MVA
  RES_Plant(4) -> R3_Badajoz4b: estimated S 125 vs 161 MVA
  RES_Plant(5) -> A4_SCE: estimated S 515 vs 3989 MVA
  RES_Plant(6) -> A7b_SE_R12: estimated S 1023 vs 1498 MVA
  RES_Plant(7) -> A7_VAL: estimated S 1383 vs 2016 MVA
  RES_Plant(8) -> R8_Caceres: estimated S 511 vs 87 MVA
  RES_Plant(9) -> A6_CYL: estimated S 1218 vs 999 MVA
  RES_Plant(10) -> R7_BadajozTS3: estimated S 2693 vs 120 MVA
  RES_Plant(11) -> R9_Cadiz: estimated S 1235 vs 170 MVA
  RES_Plant(12) -> R5_Segovia: estimated S 822 vs 130 MVA
  RES_Plant(13) -> R6_Sevilla: estimated S 1083 vs 611 MVA
  RES_Plant(14) -> R2_Badajoz4a: estimated S 284 vs 647 MVA
  RES_Plant(15) -> A2_BAD: estimated S 1948 vs 1537 MVA
  RES_Plant(16) -> A1_WAN: estimated S 151 vs 1902 MVA
  RES_Plant(17) -> A3_CAC: estimated S 711 vs 1542 MVA
  RES_Plant(18) -> R1_Granada: estimated S 966 vs 394 MVA
  RES_Plant(19) -> A5_GRA: estimated S 538 vs 1421 MVA

## Model events (0)

| t report [s] | 12:3x clock | kind | element | MW |
|---|---|---|---|---|

## Signal metrics (model - report)

| signal | phase | n | bias | RMSE | max abs err | r |
|---|---|---|---|---|---|---|
| 400 kV maximum voltage [kV] (Fig 3-7a) | P0 pre-event | 222 | +8.03 | 8.67 | 13 | 0.83 |
| 400 kV maximum voltage [kV] (Fig 3-7a) | P1 slow rise | 0 | | | | |
| 400 kV maximum voltage [kV] (Fig 3-7a) | P2 cascade | 0 | | | | |
| 400 kV maximum voltage [kV] (Fig 3-7a) | P3 collapse | 0 | | | | |
| 400 kV maximum voltage [kV] (Fig 3-7a) | all | 222 | +8.03 | 8.67 | 13 | 0.83 |
| Carmona 400 kV voltage [kV] (Fig 1-10 + 3-5) | P0 pre-event | 250 | +3.97 | 6.15 | 10.4 | 0.79 |
| Carmona 400 kV voltage [kV] (Fig 1-10 + 3-5) | P1 slow rise | 0 | | | | |
| Carmona 400 kV voltage [kV] (Fig 1-10 + 3-5) | P2 cascade | 0 | | | | |
| Carmona 400 kV voltage [kV] (Fig 1-10 + 3-5) | P3 collapse | 0 | | | | |
| Carmona 400 kV voltage [kV] (Fig 1-10 + 3-5) | all | 257 | +4.1 | 6.24 | 10.4 | 0.79 |
| Iberian frequency [Hz] (Fig 1-10) | P0 pre-event | 25 | +0.0244 | 0.025 | 0.0311 | -0.10 |
| Iberian frequency [Hz] (Fig 1-10) | P1 slow rise | 0 | | | | |
| Iberian frequency [Hz] (Fig 1-10) | P2 cascade | 0 | | | | |
| Iberian frequency [Hz] (Fig 1-10) | P3 collapse | 0 | | | | |
| Iberian frequency [Hz] (Fig 1-10) | all | 25 | +0.0244 | 0.025 | 0.0311 | -0.10 |
| Frequency vs PMU [Hz] (Fig 4-89) | P0 pre-event | 0 | | | | |
| Frequency vs PMU [Hz] (Fig 4-89) | P1 slow rise | 0 | | | | |
| Frequency vs PMU [Hz] (Fig 4-89) | P2 cascade | 0 | | | | |
| Frequency vs PMU [Hz] (Fig 4-89) | P3 collapse | 0 | | | | |
| Frequency vs PMU [Hz] (Fig 4-89) | all | 0 | | | | |
| Voltage vs PMU [pu] (Fig 4-90, Carmona) | P0 pre-event | 0 | | | | |
| Voltage vs PMU [pu] (Fig 4-90, Carmona) | P1 slow rise | 0 | | | | |
| Voltage vs PMU [pu] (Fig 4-90, Carmona) | P2 cascade | 0 | | | | |
| Voltage vs PMU [pu] (Fig 4-90, Carmona) | P3 collapse | 0 | | | | |
| Voltage vs PMU [pu] (Fig 4-90, Carmona) | all | 0 | | | | |
| Spain-France P vs PMU [MW] (Fig 4-91, + = ES->FR) | P0 pre-event | 0 | | | | |
| Spain-France P vs PMU [MW] (Fig 4-91, + = ES->FR) | P1 slow rise | 0 | | | | |
| Spain-France P vs PMU [MW] (Fig 4-91, + = ES->FR) | P2 cascade | 0 | | | | |
| Spain-France P vs PMU [MW] (Fig 4-91, + = ES->FR) | P3 collapse | 0 | | | | |
| Spain-France P vs PMU [MW] (Fig 4-91, + = ES->FR) | all | 0 | | | | |

## Sequence: Table 3-3 plant trips

| event | plant | report t [s] | model t [s] | error [s] |
|---|---|---|---|---|
| 3 | R1_Granada | 57.220 | not tripped | |
| 4a | R2_Badajoz4a | 76.443 | not tripped | |
| 4b | R3_Badajoz4b | 76.820 | not tripped | |
| 5a1 | R5_Segovia | 77.368 | not tripped | |
| 5b1 | R4_Badajoz5b1 | 77.520 | not tripped | |
| 5a2 | R6_Sevilla | 77.780 | not tripped | |
| 6a3 | R7_BadajozTS3 | 78.360 | not tripped | |
| 6a4 | R8_Caceres | 78.410 | not tripped | |
| 6a7 | R9_Cadiz | 78.680 | not tripped | |
| 6a8 | R10_Malaga | 78.846 | not tripped | |
| 6b | R11_Cuenca | 78.951 | not tripped | |

## Sequence: defence plan, ties

| milestone | report t [s] | model t [s] | error [s] |
|---|---|---|---|
| 49.5 Hz crossed (pump step 1) | 80.180 | not reached / not modelled | |
| 49.0 Hz crossed (LFDD step 1) | 80.600 | not reached / not modelled | |
| 48.8 Hz crossed | 80.760 | not reached / not modelled | |
| 48.6 Hz crossed | 81.000 | not reached / not modelled | |
| 48.4 Hz crossed | 81.380 | not reached / not modelled | |
| 48.2 Hz crossed | 81.820 | not reached / not modelled | |
| 48.0 Hz crossed | 82.040 | not reached / not modelled | |
| Morocco tie 16a | 80.229 | not reached / not modelled | |
| France AC separation 31b | 81.535 | not reached / not modelled | |

Table 3-3 trips reproduced: 0 of 11

## Milestones

| quantity | report | model |
|---|---|---|
| minimum frequency [Hz] | 47.408 | 49.991 |
| maximum 400 kV voltage [kV] | 446.779 | 425.360 |
| Carmona voltage at 12:32:56 [kV] | 426.915 | 419.621 |

figures: iberia_eq/pscad/figs/fid_rp_forced_overview.png, _sequence.png, _collapse.png, _score.png
