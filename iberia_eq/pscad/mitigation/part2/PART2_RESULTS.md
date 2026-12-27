# Part II results, scored from the raw records

Generated 2026-12-27 23:19 by `results_table.py`; do not edit by hand. Outcome rule: `settled_check.py`.

- **Bases.** A: every relay acts on its own. B: Badajoz 4a trip forced at r 76.44. D: long chain, Granada and 4a forced; P1, GFM, P3, P4, P7, P8 and P10 are in the model from r 0, P2d, P2s and P6 act after 4a. Unforced: long chain, no trip forced.
- **r** = seconds after 12:32:00. The runs start from the snapshot at r 76, so only trips after r 76.4 are counted; Granada (r 57) comes before it.
- P5c 5 s, P4b 1,000 and the control case C1 were run without the frozen slow control; they collapse, and that control only matters in long runs without a collapse.
- P10 2,000 Mvar lowered the voltage by about 35 kV, 600 Mvar by 8 to 9 kV in the south (r 75-76). P2s 1,000 and the c130 runs continue a 100 s run from its snapshot.
- Runs with a fault in the test (HVDC first tests, first GFM and P1, P2s and P2d without damping) are left out; they are marked INVALID in results.csv and RUNLOG.

| Code | Measure | Size | Base | Outcome | Run to r | Trips from 4a on | Last trip r | Loses step r | France opens r | Margin kV | Frequency Hz, now -> projected | Record |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REF | No measure, own relays | 0  | A | collapsed | 85.4 | 10 | 79.03 | 80.14 | 81.72 | - | - | v68limA0K_0c |
| REF | No measure, 4a forced | 0  | B | collapsed | 85.4 | 10 | 79.12 | 80.29 | 81.88 | - | - | v68limB0K_0c |
| REF | No measure, long chain, 4a forced | 0  | D | collapsed | 85.6 | 10 | 79.12 | 80.29 | 81.88 | - | - | v68limD0K_0c |
| GFM | Grid-forming, western Andalusia only | 8 % of plants | D | not settled | 130.0 | 7 | 80.73 | - | - | -1.1 | 49.940 -> 49.942 | v78gkS08g2DLcr |
| P1 | Voltage control, share of plants | 15 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +1.8 | 49.963 -> 49.965 | v78pkS15g2DLcr |
| P1 | Voltage control, share of plants | 24 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +2.5 | 49.964 -> 49.964 | v78pkS24g2DLcr |
| P1 | Voltage control, share of plants | 52 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +3.7 | 49.964 -> 49.951 | v78pkS52g2Dc |
| P1 | Voltage control, share of plants | 100 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +4.2 | 49.968 -> 49.968 | v78pkg2DLcr |
| P1 | Voltage control, grid code: 2 % slope, 1 s response | 24 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +3.8 | 49.966 -> 49.966 | v78pcS24g2DLcr |
| P1 | Voltage control, P.O. 7.4 (June 2026): 3.3 % slope, 20 s response | 24 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +3.6 | 49.965 -> 49.966 | v78poS24g2DLcr |
| P1 | Voltage control, only outside the south | 34 % of plants | D | collapsed | 100.0 | 9 | 83.95 | 86.49 | 88.64 | - | - | v78pkN34g2Dc |
| P1 | Voltage control, nothing forced | 100 % of plants | unforced | prevented | 130.0 | 0 | - | - | - | +6.2 | 49.982 -> 49.981 | v78pkgUDLcr |
| GFM | Grid-forming, share of plants | 7 % of plants | D | prevented | 130.0 | 6 | 80.58 | - | - | +0.5 | 49.951 -> 49.950 | v78gkS07g2DLcr |
| GFM | Grid-forming, share of plants | 15 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +1.8 | 49.962 -> 49.963 | v78gkS15g2DLcr |
| GFM | Grid-forming, share of plants | 24 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +2.2 | 49.963 -> 49.963 | v78gkS24g2DLcr |
| GFM | Grid-forming, share of plants | 52 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +3.5 | 49.964 -> 49.950 | v78gkS52g2Dc |
| GFM | Grid-forming, share of plants | 100 % of plants | D | prevented | 130.0 | 1 | 76.44 | - | - | +3.9 | 49.967 -> 49.967 | v78gkg2DLcr |
| GFM | Grid-forming, only outside the south | 34 % of plants | D | collapsed | 100.0 | 9 | 94.01 | 95.85 | 97.97 | - | - | v78gkN34g2Dc |
| GFM | Grid-forming, nothing forced | 15 % of plants | unforced | prevented | 130.0 | 0 | - | - | - | +0.9 | 49.978 -> 49.978 | v78gkS15UDLcr |
| GFM | Grid-forming, nothing forced | 100 % of plants | unforced | prevented | 130.0 | 0 | - | - | - | +5.5 | 49.981 -> 49.980 | v78gkgUDLcr |
| P2 | Reactors following the voltage, own relays | 2000 Mvar | A | collapsed | 93.4 | 10 | 89.58 | 87.16 | 90.91 | - | - | v68limP2AK_2000c |
| P2 | Reactors following the voltage, own relays | 2500 Mvar | A | collapsed | 108.6 | 10 | 104.71 | 102.06 | 106.11 | - | - | v68limP2AKL_2500c |
| P2 | Reactors following the voltage, own relays | 3000 Mvar | A | prevented | 130.0 | 7 | 95.05 | - | - | +0.5 | 49.933 -> 49.927 | v68limP2AKL_3000c |
| P2 | Reactors following the voltage, 4a forced | 2500 Mvar | B | prevented | 130.0 | 7 | 95.14 | - | - | +0.0 | 49.935 -> 49.931 | v68limP2BL_2500c |
| P2 | Reactors following the voltage, 4a forced | 3000 Mvar | B | prevented | 130.0 | 7 | 95.41 | - | - | +0.2 | 49.937 -> 49.931 | v68limP2BL_3000c |
| P2 | Reactors following the voltage, 4a forced | 4000 Mvar | B | prevented | 130.0 | 7 | 96.56 | - | - | +0.5 | 49.939 -> 49.935 | v68limP2BL_4000c |
| P2r | One reactor at Granada from r 55.5, nothing forced | 150 Mvar | A | prevented | 130.0 | 0 | - | - | - | +2.4 | 49.977 -> 49.975 | v68limP2r_1Lcr |
| P2r | One reactor at Granada from r 60, after the Granada trip, nothing forced | 150 Mvar | A | not settled | 130.0 | 0 | - | - | - | -0.6 | 49.970 -> 49.968 | v68limP2rL_1Lcr |
| P2d | Reactors, all zones, after 0.05 s | 1000 Mvar | D | collapsed | 100.0 | 8 | 96.22 | 99.52 | - | - | - | v68limP2Bd005K_1000c |
| P2d | Reactors, all zones, after 0.05 s | 1250 Mvar | D | prevented | 130.0 | 6 | 79.2 | - | - | +2.4 | 49.952 -> 49.952 | v68limP2Bd005K_1250c |
| P2d | Reactors, all zones, after 0.05 s | 1500 Mvar | D | prevented | 130.0 | 5 | 78.62 | - | - | +0.6 | 49.954 -> 49.955 | c130P2Bd005K_1500cr |
| P2d | Reactors, all zones, after 0.05 s | 2000 Mvar | D | prevented | 100.0 | 5 | 78.97 | - | - | +1.2 | 49.955 -> 49.961 | v68limP2Bd005K_2000c |
| P2d | Reactors, all zones, after 0.05 s | 4000 Mvar | D | prevented | 100.0 | 1 | 76.44 | - | - | +2.9 | 49.966 -> 49.972 | v68limP2Bd005K_4000c |
| P2d | Reactors, all zones, after 1 s | 1000 Mvar | D | collapsed | 86.4 | 8 | 80.97 | 81.11 | 83.15 | - | - | v68limP2Bd1K_1000c |
| P2d | Reactors, all zones, after 1 s | 1750 Mvar | D | collapsed | 130.0 | 10 | 127.11 | 124.29 | 128.35 | - | - | c130P2Bd1K_1750cr |
| P2d | Reactors, all zones, after 1 s | 2125 Mvar | D | not settled | 130.0 | 8 | 84.88 | - | - | -1.2 | 49.841 -> 49.814 | v68limP2Bd1KL_2125c |
| P2d | Reactors, all zones, after 1 s | 2500 Mvar | D | prevented | 130.0 | 8 | 79.63 | - | - | +0.3 | 49.841 -> 49.817 | c130P2Bd1K_2500cr |
| P2d | Reactors, all zones, after 1 s | 2875 Mvar | D | not settled | 100.0 | 8 | 79.67 | - | - | -2.0 | 49.877 -> 49.848 | v68limP2Bd1K_2875c |
| P2d | Reactors, all zones, after 1 s | 3250 Mvar | D | prevented | 100.0 | 5 | 78.62 | - | - | +1.2 | 49.956 -> 49.956 | v68limP2Bd1K_3250c |
| P2d | Reactors, all zones, after 1 s | 4000 Mvar | D | prevented | 130.0 | 3 | 77.48 | - | - | +1.9 | 49.960 -> 49.960 | v68limP2Bd1KL_4000c |
| P2d | Reactors, all zones, after 2 s | 4000 Mvar | D | prevented | 130.0 | 8 | 78.62 | - | - | +0.9 | 49.820 -> 49.812 | v68limP2Bd2KL_4000c |
| P2d | Reactors, all zones, after 3 s | 4000 Mvar | D | collapsed | 88.5 | 10 | 79.12 | 81.83 | 86.45 | - | - | v68limP2Bd3K_4000c |
| P2s | Reactors, south incl. southern Portugal, after 1 s | 1000 Mvar | D | not settled | 130.0 | 8 | 79.62 | - | - | -0.3 | 49.844 -> 49.820 | c130P2sBd1K_1000cr |
| P2s | Reactors, south incl. southern Portugal, after 1 s | 1250 Mvar | D | prevented | 130.0 | 6 | 89.95 | - | - | +1.3 | 49.954 -> 49.953 | v68limP2sBd1K_1250c |
| P2s | Reactors, south incl. southern Portugal, after 1 s | 1500 Mvar | D | prevented | 130.0 | 3 | 77.48 | - | - | +1.1 | 49.960 -> 49.959 | v68limP2sBd1K_1500c |
| P2s | Reactors, south incl. southern Portugal, after 1 s | 2000 Mvar | D | prevented | 100.0 | 3 | 77.48 | - | - | +2.0 | 49.962 -> 49.964 | v68limP2sBd1K_2000c |
| P2s | Reactors, south incl. southern Portugal, after 1 s | 4000 Mvar | D | prevented | 100.0 | 4 | 82.49 | - | - | +11.6 | 49.964 -> 49.959 | v68limP2sBd1K_4000c |
| P3 | Synchronous units absorb more |   | D | collapsed | 100.0 | 10 | 80.74 | 81.39 | 82.99 | - | - | v76p3kgDc |
| P3F | Synchronous units hold voltage more tightly |   | D | collapsed | 100.0 | 9 | 81.91 | 83.13 | 84.8 | - | - | v76p3FkgDc |
| P4b | STATCOM | 1000 Mvar | B | collapsed | 87.6 | 9 | 79.9 | 82.31 | 84.17 | - | - | v68limP4bB_1000c |
| P4b | STATCOM | 2000 Mvar | B | collapsed | 110.5 | 10 | 102.76 | 104.17 | 106.03 | - | - | v68limP4bBL_2000c |
| P4b | STATCOM | 2500 Mvar | B | not settled | 130.0 | 10 | 101.7 | - | - | -0.1 | 49.735 -> 49.647 | v68limP4bBL_2500c |
| P4b | STATCOM | 3000 Mvar | B | prevented | 130.0 | 7 | 94.66 | - | - | +0.2 | 49.936 -> 49.932 | v68limP4bBL_3000c |
| P4b | STATCOM | 4000 Mvar | B | prevented | 130.0 | 7 | 95.48 | - | - | +0.3 | 49.938 -> 49.934 | v68limP4bBL_4000c |
| P4 | Synchronous condensers, six official sites | 1000 MVA | D | prevented | 130.0 | 5 | 81.04 | - | - | +1.5 | 49.954 -> 49.954 | v76p4hkgDLcr |
| P4 | Synchronous condensers, six official sites | 2000 MVA | D | prevented | 130.0 | 1 | 76.44 | - | - | +5.2 | 49.967 -> 49.968 | v76p4nkgDLcr |
| P4e | Planned e-STATCOMs, Granada and 4a forced | 600 Mvar | D | prevented | 130.0 | 3 | 80.5 | - | - | +2.9 | 49.960 -> 49.961 | v76p4ekgDLcr |
| P4e | Planned e-STATCOMs, nothing forced | 600 Mvar | unforced | prevented | 130.0 | 0 | - | - | - | +5.5 | 49.980 -> 49.983 | v76p4ekUDLcr |
| P5 | Higher trip thresholds, own relays | 1.08125 pu | A | collapsed | 96.4 | 9 | 90.92 | 92.05 | 93.62 | - | - | v68limP5ArKa_1p08125c |
| P5 | Higher trip thresholds, own relays | 1.085 pu | A | prevented | 100.0 | 0 | - | - | - | +1.5 | 49.969 -> 49.969 | v68limP5ArKa_1p085c |
| P5 | Higher trip thresholds, own relays | 1.08312 pu | A | not settled | 130.0 | 0 | - | - | - | -0.2 | 49.969 -> 49.969 | c130P5ArKa_1p08312c |
| P5 | Higher trip thresholds, 4a forced | 1.10125 pu | B | collapsed | 85.5 | 8 | 80.7 | 81.33 | 82.73 | - | - | v68limP5BK_1p10125c |
| P5 | Higher trip thresholds, 4a forced | 1.11312 pu | B | collapsed | 88.3 | 7 | 83.87 | 82.81 | 85.23 | - | - | v68limP5BK_1p11312c |
| P5 | Higher trip thresholds, 4a forced | 1.11906 pu | B | collapsed | 96.7 | 7 | 92.21 | 91.5 | 93.54 | - | - | v68limP5BK_1p11906c |
| P5 | Higher trip thresholds, 4a forced | 1.12203 pu | B | collapsed | 99.1 | 6 | 93.13 | 93.36 | 95.45 | - | - | v68limP5BK_1p12203c |
| P5 | Higher trip thresholds, 4a forced | 1.125 pu | B | prevented | 130.0 | 1 | 76.44 | - | - | +4.6 | 49.960 -> 49.961 | v68limP5BKL_1p125c |
| P5a | Higher threshold, Badajoz 4a only | 1.12 pu | A | prevented | 100.0 | 0 | - | - | - | +1.8 | 49.969 -> 49.969 | v68limP5aArK_1p12c |
| P5c | Longer trip delay | 2 s | B | collapsed | 86.2 | 9 | 80.15 | 81.37 | 82.96 | - | - | v68limP5cB_2c |
| P5c | Longer trip delay | 3 s | B | collapsed | 89.6 | 10 | 81.37 | 83.33 | 84.93 | - | - | v68limP5cB_3c |
| P5c | Longer trip delay | 5 s | B | collapsed | 96.8 | 8 | 86.85 | 87.93 | 90.17 | - | - | v68limP5cB_5c |
| P6a | HVDC links absorb reactive power | 1200 Mvar | D | collapsed | 85.4 | 10 | 79.39 | 80.39 | 81.96 | - | - | v68limP6aT_1200c |
| P6b | HVDC links reverse power | 1000 MW | D | collapsed | 85.8 | 10 | 79.12 | 80.6 | 82.54 | - | - | v68limP6bT_1000c |
| P7 | Inertia of the Iberian units | +20 %  | D | collapsed | 100.0 | 10 | 79.13 | 80.35 | 82.06 | - | - | v79hkgDc |
| P8 | Small PV rides through |   | D | collapsed | 100.0 | 10 | 79.12 | 80.33 | 81.94 | - | - | v76p8kgDc |
| P10 | Lower starting voltage | 600 Mvar | D | collapsed | 100.0 | 8 | 93.95 | 94.42 | 96.72 | - | - | v76p10s600kgDc |
| P10 | Lower starting voltage | 1200 Mvar | D | prevented | 130.0 | 1 | 76.44 | - | - | +6.2 | 49.969 -> 49.969 | v76p10s1200kgDLcr |
| P10 | Lower starting voltage | 2000 Mvar | D | prevented | 100.0 | 1 | 76.44 | - | - | +11.2 | 49.975 -> 49.980 | v76p10kgDc |
| C1 | No load shedding | 1  | B | collapsed | 85.6 | 10 | 79.12 | 80.29 | 81.82 | - | - | v68limC1B_1c |
| C2 | Load shedding exactly as planned | 1  | B | collapsed | 100.0 | 10 | 79.12 | 80.29 | 81.91 | - | - | v68limC2B_1c |

## First versions to r 100, repeated or continued later

| Code | Measure | Size | Base | Outcome | Run to r | Trips from 4a on | Last trip r | Loses step r | France opens r | Margin kV | Frequency Hz, now -> projected | Record |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GFM | western Andalusia only | 8 % of plants | D | not settled | 100.0 | 7 | 80.73 | - | - | -5.8 | 49.937 -> 49.957 | v78gkS08g2Dc |
| P1 | grid code: 2 % slope, 1 s response | 24 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +3.7 | 49.965 -> 49.951 | v78pcS24g2Dc |
| P1 | P.O. 7.4 (June 2026): 3.3 % slope, 20 s response | 24 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +3.6 | 49.964 -> 49.954 | v78poS24g2Dc |
| P4 | six official sites | 1000 MVA | D | prevented | 100.0 | 5 | 81.04 | - | - | +1.6 | 49.955 -> 49.970 | v76p4hkgDc |
| P4e | Granada and 4a forced | 600 Mvar | D | prevented | 100.0 | 3 | 80.5 | - | - | +2.9 | 49.960 -> 49.958 | v76p4ekgDc |
| P4e | nothing forced | 600 Mvar | unforced | prevented | 100.0 | 0 | - | - | - | +5.0 | 49.979 -> 49.976 | v76p4ekUDc |
| GFM | share of plants | 7 % of plants | D | not settled | 100.0 | 6 | 80.58 | - | - | -4.3 | 49.949 -> 49.981 | v78gkS07g2Dc |
| P2r | at Granada from r 60, nothing forced | 150 Mvar | A | prevented | 100.0 | 0 | - | - | - | +1.0 | 49.970 -> 49.970 | v68limP2rL_1c |
| GFM | nothing forced | 15 % of plants | unforced | prevented | 100.0 | 0 | - | - | - | +1.0 | 49.979 -> 49.980 | v78gkS15UDc |
| P10 | Lower starting voltage | 1200 Mvar | D | prevented | 100.0 | 1 | 76.44 | - | - | +6.2 | 49.968 -> 49.959 | v76p10s1200kgDc |
| P1 | share of plants | 15 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +2.0 | 49.962 -> 49.947 | v78pkS15g2Dc |
| P2r | at Granada, nothing forced | 150 Mvar | A | prevented | 100.0 | 0 | - | - | - | +2.2 | 49.977 -> 49.976 | v68limP2r_1c |
| GFM | share of plants | 15 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +1.8 | 49.962 -> 49.949 | v78gkS15g2Dc |
| P1 | share of plants | 24 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +2.7 | 49.963 -> 49.950 | v78pkS24g2Dc |
| P4 | six official sites | 2000 MVA | D | prevented | 100.0 | 1 | 76.44 | - | - | +5.2 | 49.965 -> 49.952 | v76p4nkgDc |
| P5 | Higher trip thresholds, own relays | 1.08312 pu | A | prevented | 100.0 | 0 | - | - | - | +0.7 | 49.969 -> 49.969 | v68limP5ArKa_1p08312c |
| GFM | share of plants | 24 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +2.4 | 49.962 -> 49.952 | v78gkS24g2Dc |
| P1 | nothing forced | 100 % of plants | unforced | prevented | 100.0 | 0 | - | - | - | +6.4 | 49.982 -> 49.981 | v78pkgUDc |
| GFM | nothing forced | 100 % of plants | unforced | prevented | 100.0 | 0 | - | - | - | +5.6 | 49.981 -> 49.980 | v78gkgUDc |
| P1 | all plants | 100 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +4.7 | 49.967 -> 49.954 | v78pkg2Dc |
| GFM | all plants | 100 % of plants | D | prevented | 100.0 | 1 | 76.44 | - | - | +4.1 | 49.966 -> 49.955 | v78gkg2Dc |
| P2 | own relays | 3000 Mvar | A | not settled | 100.0 | 7 | 95.05 | - | - | -4.5 | 49.942 -> 49.963 | v68limP2AK_3000c |
| P2 | own relays | 4500 Mvar | A | not settled | 100.0 | 7 | 96.1 | - | - | -4.7 | 49.948 -> 49.984 | v68limP2AK_4500c |
| P2 | 4a forced | 4000 Mvar | B | not settled | 100.0 | 7 | 96.56 | - | - | -4.6 | 49.949 -> 49.987 | v68limP2BK_4000c |
| P2d | all zones, after 0.05 s | 1500 Mvar | D | prevented | 100.0 | 5 | 78.62 | - | - | +0.8 | 49.955 -> 49.961 | v68limP2Bd005K_1500c |
| P2d | all zones, after 1 s | 1750 Mvar | D | not settled | 100.0 | 8 | 83.64 | - | - | +1.8 | 49.811 -> 49.688 | v68limP2Bd1K_1750c |
| P2d | all zones, after 1 s | 2500 Mvar | D | not settled | 100.0 | 8 | 79.63 | - | - | -2.6 | 49.872 -> 49.837 | v68limP2Bd1K_2500c |
| P2d | all zones, after 1 s | 4000 Mvar | D | prevented | 100.0 | 3 | 77.48 | - | - | +2.0 | 49.960 -> 49.959 | v68limP2Bd1K_4000c |
| P2d | all zones, after 2 s | 4000 Mvar | D | not settled | 100.0 | 8 | 78.62 | - | - | +2.7 | 49.834 -> 49.734 | v68limP2Bd2K_4000c |
| P2s | south, after 1 s | 1000 Mvar | D | not settled | 100.0 | 8 | 79.62 | - | - | -3.1 | 49.874 -> 49.840 | v68limP2sBd1K_1000c |
| P4b | STATCOM | 2000 Mvar | B | not settled | 100.0 | 9 | 99.46 | - | - | -5.4 | 49.930 -> 49.930 | v68limP4bB_2000c |
| P4b | STATCOM | 4000 Mvar | B | not settled | 100.0 | 7 | 95.48 | - | - | -4.4 | 49.947 -> 49.977 | v68limP4bB_4000c |
| P5 | 4a forced | 1.125 pu | B | prevented | 100.0 | 1 | 76.44 | - | - | +5.4 | 49.959 -> 49.949 | v68limP5BK_1p125c |

Count: 76 measure runs + 3 reference runs in the first table, 33 first versions in the second: 109 valid measure tests.
