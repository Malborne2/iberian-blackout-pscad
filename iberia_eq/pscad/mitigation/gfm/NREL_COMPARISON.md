# RES_GFM against the open NREL grid-forming model

Purpose (owner, 2026-12-25): check our grid-forming plant against an independent model before it is used in the network.
Source: R. W. Kenyon et al., "Open-Source PSCAD Grid-Following and Grid-Forming Inverters and A Benchmark for Zero-Inertia Power System
Simulations", Kansas Power and Energy Conference, 2021 (https://www.osti.gov/biblio/1780982); files: github.com/NatLabRockies/PyPSCAD,
folder "GFM-GFL Models". Fetch with `fetch_nrel.py` (checksum; no program or batch file is extracted). Definition used:
`Kenyon_Library:GFM_Inverter_Dev4`. PSCAD 4.6.3 file; averaged converter, ideal DC side.

## 1. Same and different (read from the generated Fortran)

| | NREL Dev4 | RES_GFM |
|---|---|---|
| Frequency | held PLL frequency at release + Rp (Pset - P), P filtered by Wc_s_meas | 1 + MP (P* - Pvirtual), filter TW |
| Angle | integral of the internal frequency | same |
| Voltage | voltage PI + current PI on an LC filter, voltage set-point with Q droop Rq | virtual admittance 1/(Rv + jXv), E with Q droop NQ |
| Current limit | whole vector scaled to cur_limit_val (1.1) | same, Igfm (1.1) |
| P above / below limit | PI on measured P, P_max / P_min, at most +-0.5 Hz, slow (0.1 / 0.01) | on virtual power, 0 to available P, up to 6 Hz |
| Under current limit | droop uses the measured P | droop uses the virtual P (keeps synchronism) |
| Bridge | averaged | switching |

Our results must therefore agree in behaviour, not in every number.

## 2. Cases

Same bench (`build_bench.py`), same grid, SCR 5, P 0.9, Q -0.41, 50 Hz, 400 kV, 394.44 MVA. Common settings: f_base 50, s_base 394440,
v_base 400, p_ref_pu 0.9, q_ref_pu -0.41, v_ref_pu 1.0, cur_limit_time and Release_Time before the event, **AGC_Time 1000** (off: the
AGC block has 60 Hz written into it), Q-droop mode (the `Vref_q_calc` branch, not the voltage regulator). Check the sign of Q in the first run.

| Case | Settings |
|---|---|
| N1, as published | Rp 0.05, Rq 0.05, and all other values as in the published 9-bus case (Wc_s_meas: value of GFM_3_Filter) |
| N2, matched | Rp 0.02, Wc_s_meas 10 rad/s (= TW 0.1 s), Rq 0.20 (Rq + Lc = 0.35 = NQ + Xv), P_max_pu 0.9, P_min_pu 0, Freq limits +-6 Hz |

Tests for both: A1, A2 +-5 %, A3 +-10 deg, A4 -1 Hz/s to 49 Hz, A5 load 0.8, A7 (dip to 0.3 and to 0), A8 1.15 pu: 20 short runs.
Let the plant settle before the event; if it needs longer than ours, shift the event time and say so.

## 3. What counts as agreement (fixed before the runs)

1. Sign and order, N1 and N2: internal frequency moves against P at once; the internal angle moves slowly while the terminal voltage
   angle jumps; the plant holds voltage and frequency after loss of the grid.
2. Steady state, N2 against RES_GFM: frequency after loss of the grid on each model's own droop line within 0.02 Hz, using the measured P;
   dQ/dV in A2 within 15 % of 2.9 pu/pu.
3. Transient, N2 against RES_GFM in A3 and A2: P and Q move in the same direction; the peak change of P within 30 %; frequency swing period
   within 30 %. Larger differences must be explained by a line of the table in section 1, tested by changing that one item.
4. Limit: current not above 1.1 pu (+2 %) from 40 ms after the dip. Loss of synchronism of one model and not the other is a result to
   report, not a fault of the comparison.
5. If 1 or 2 fails for RES_GFM, no network run starts until the cause is found. If it fails for the NREL model only, first check the
   settings of section 2.

Figure: `gfm_internal_fig.py` layout (P, Q, V, internal frequency, internal angle), RES_GFM and N2 as lines, N1 thin.
Record the internal frequency (`Freq_Ang_Int`) and angle (`Theta_Int`) of the NREL block. In RES_GFM, `THETA_TR` is the PLL angle; add
the internal angle `THETA` as a channel.

## Amendment 2026-12-25 (made after the first N1 and N2 runs)

- N2 with Wc_s_meas 10 rad/s oscillates at about 8 Hz before any event at P 0.9 (one-item test by claude-main: this is the only matched item that does it).
- N1 (as published) is steady at P 0.9, Q -0.41, but oscillates after A3p10, A3m10, A4m1to47, A7z03 and A8v115. The cause is being checked (current limiter suspected).
- If N1 is stable at P 0.5, Q 0, the comparison of the control laws (A1, A2 +-5 %, A3 +-10 deg, A4m1) is made there for N1, N2 and RES_GFM. The P 0.9 results are reported as they are.
- The N2 filter is chosen by stability in A1 only, before any comparison. RES_GFM is also run with the same filter time (bench case `gfmw`); its design value stays 0.1 s.
- P and Q are read at the PCC breaker for every plant. The pass rules are unchanged.

## Results at half load, P 0.5, Q 0 (2026-12-25; `nrel_fig.py`, figure `nrel_half_load.png`)

Cases: N1 (`n1q0`), N2 with Wc_s_meas 31.4 rad/s (`n2f`), RES_GFM with TV 4 ms (`gfmtv4q0`), RES_GFM with TW = 1/31.4 s (`gfmw`).

| Rule | Result |
|---|---|
| 1 sign and order | met by all in A3: P falls, internal frequency rises at once, then both return. Loss of the grid: N1 and RES_GFM hold (at P 0.9); N2 not run |
| 2 steady state | dQ/dV at the terminal: RES_GFM -2.87 / -2.74 (target 2.9 +-15 %), N2 -2.54 / -2.45 (the second is 0.5 % outside; N2 is still settling). RES_GFM frequency after loss of the grid is within 0.01 Hz of its droop line; N2 open |
| 3 transient | A3p10: peak frequency change 0.179 Hz (RES_GFM) and 0.186 Hz (N2); peak P change 0.295 and 0.439 pu, 33 % apart: not met (30 %). A3m10: 0.228 and 0.427 pu, 47 % apart: not met. Suspected cause: the power cap (available P 0.5 against P_max 0.9); one-item test open |
| 4 limit | N1 at P 0.9 with cur_limit_val 2.0 is steady after A3p10, so its swings at P 0.9 come from its current limiter |

N2 loses stability in the frequency ramp (A4m1) once its power reaches about 1 pu; RES_GFM and N1 follow the ramp. Rules 1 and 2 are met by
RES_GFM, so rule 5 does not stop the network runs. Rule 3 stays reported as not met until the one-item test is done.
