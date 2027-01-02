# Independent model audit (2026-12-27, agent: claude-paper)

Object: best-run build `v68gw4S1Y6k3e` (records `v68kb1`, `v68gw4b`, `v68gw4S1Y6k3ec`), read from the built `.pscx`, the compiled solver input
(`Main.f`, `Main.dta`) and the raw records, not from the build notes. Compared with the Final Report [FR] and `SOURCES.md`. Nothing in the model was
changed. r = t - 12 s. Status: **measured** (seen in a record or the solver input), **calculated**, **judged** (engineering judgement, not tested).

## 1. Findings that need a correction, by expected effect on the France swing

| No | Finding | Evidence | Effect | Status |
|---|---|---|---|---|
| 1 | **The path to France is 34 % too long.** L_CEW went from 16 to 34.9 ohm in chain v49 "at constant total", but the two ties are in parallel: 31.9 -> 42.8 ohm (RUNLOG sec 26 / 27). The dossier still says 16 ohm. | `line_diff.py`; reactance N to the Continental machines 48 ohm (v71: 37) | Peak import 3,426 MW against 4.6-4.8 GW measured. v71 and its variants, with the path back at 31.9 ohm, reach 4.45-4.56 GW | measured |
| 2 | **The start dispatch does not match the network.** Units start at the angles of an older load flow and keep the power those angles give. Sum +869 MW against design; unit N 760 MW runs at 1,323 MW on 844 MVA (1.57 pu) in the best run and all eight long Part II runs read; Catalan 535 MW unit at 310 MW; the two Catalan nuclear units -60 and -103 MW | `state_scan.py`, `run_extremes.py` | Shifts flows towards France and the timing of the slip. Every line change shifts it again | measured |
| 3 | **Converter plants are ordered 3.5 % too little** (19,870 MW ordered, 19,873 delivered, 20,590 design). The converters follow their order exactly. Corrected 2026-12-27: the first version of this row blamed the current control | `res_order_check.py` | About 720 MW of renewable output missing; the units of no 2 make it up | measured; cause known (sec 7) |
| 4 | **Part of the generation loss follows the clock.** 15 steps cut southern renewable output by 15.7 % of its base at r 80.02-81.50; Portuguese load +18.3 % at r 81.0; HVDC off at r 83.96. The report's model has three timed trips only (one gas unit, one 220 kV line, the Morocco ties), [FR] p.299 | `timers.py` | About 0.5 GW is cut on the clock before the reversal at r 80.3 (calculated). The swing timing is partly imposed. No such step in the seven mitigation cases checked | measured |
| 5 | **Tripped renewable plants stay connected with their filter capacitors** and feed about +300 Mvar (r 79.3-81.6). Real plants open a breaker | `state_scan.py` | Raises voltage at the tripped sites; at Badajoz about 108 Mvar on 6.6 GVA, some 6 kV | measured; kV calculated |

## 2. Unstated assumptions and unusual values

| No | Finding | Comment |
|---|---|---|
| 6 | Load Q follows V^6; the report's load model gives 4.13 ([FR] Table 4-23, load model 2). At 1.1 pu this is about 1.8 Gvar more absorption (load Q 6.1 Gvar at 1 pu) | A fitted value that holds the overvoltage back; it may hide other errors. Calculated |
| 7 | Loads do not depend on frequency | Typical 1-2 % per % would give relief of hundreds of MW below 49.5 Hz. Judged |
| 8 | 4,047 MW of renewable output (Madrid 1,237, NW 461, N 48, Catalonia 513, northern Portugal 1,788) is subtracted from the load: no converter, no relay, wrong voltage behaviour. Load shedding acts on the net load | Should be stated in Part I |
| 9 | Model "East" contains La Mancha and Almeria, which the report counts as South-West: area totals cannot be compared directly with Fig 2-41 | The Ebro pumps also sit in the model's North and in the report's East |
| 10 | Zone hubs are 2.5 to 3.7 times stronger than the reported substations (`fault_levels.py`: NW 36.0 against 9.7 GVA, CAT 26.5 against 10.0, MAD 34.9 against 10.6; WAN_TS and BAD_TS +44 / +41 %) | Partly inherent: a hub lumps a whole zone, and converter current is added without angle. Not like for like, but too large to ignore. Calculated |
| 11 | A "tripped" synchronous unit only loses mechanical power; it keeps giving inertia and voltage support | Favourable to the voltage after r 80 |
| 12 | No over-excitation limiter; field ceiling 6.03. Under-excitation limit -0.45 pu is close to its limit in several Part II runs (unit 660 MW at -0.44 to -0.46) | Part II margins of the small sizes depend on this limit. The report has no unit capability data |
| 13 | One data set for hydro, thermal and nuclear machines; no machine saturation; AVR controls the 400 kV bus directly | Acceptable for an equivalent, to be stated |
| 14 | Converter current limit 1.1 pu applies to active current only; peaks up to 1.17 pu total | Small effect |
| 15 | Fixed plant reactive ratio -0.11 to -0.47. The report's model uses cos phi 0.985 inductive (Q/P -0.175) for all; Fig 4-2 gives -0.135 | Individual values are fitted |
| 16 | Relay settings differ from the published ones: Badajoz 4b 1.0957 pu / 0.2 s (published 1.089 / 1.5 s), Malaga 1.0916 / 1.11 s (1.0989 / 1.0), Segovia 1.0365 / 1.42 s (delay 0.5), Cuenca threshold 1.0845 (1.11). Fitted without a source: Granada 1.0277 / 0.02 s, Badajoz 4a 1.0775 / 6.77 s | Known for three of them (SOURCES sec 21); the reasons must be in Part I |
| 17 | 20 % of every area plant has a threshold near 1.5 pu, so it never trips | Caps the possible loss |
| 18 | HVDC is a constant 1,000 MW load without reactive power or voltage response; the report's model has a dynamic HVDC | |
| 19 | Morocco inertia 4 s and load 5,000 MW without source; Morocco falls out of step after its tie opens | No effect before r 80.5 |
| 20 | One ideal 800 kV DC source feeds all plants; large snubbers; filter resistor equal for all sizes | Modelling artefact; no effect found on the AC side |
| 21 | Under-frequency timers never reset, so short dips add up | Judged small: frequency falls steadily |
| 22 | Dossier error: Fig 2-41 pumped storage in the North is labelled "generating". The area total only adds up if it pumps. The model is right | Corrected in SOURCES |

## 3. Checked and in order
Load-shedding steps and thresholds (Spain and Portugal), pump trips and Portuguese generation loss equal Tables 3-4 and 3-9 to 3-13; start voltages
within 1.5 kV of Fig 2-4 except CAT +5.5, WAN -3.0, PT_N +2.5 and Carmona -3.7 kV (r 0.5); France AC exchange at r 0.5 311 MW (Fig 2-41: 360);
published settings used for Sevilla (delay 1.08 for 1.0 s) and Caceres.

## 4. Corrections to our own earlier statements
- "The overloaded N unit loses synchronism in the slip" is **wrong for the best run**: the angles between Iberian units change by less than
  70 degrees from r 76.5 to r 84, while Iberia turns through many cycles against the Continent (`unit_angles.py`). Its overload is a dispatch error, not the cause of the voltage collapse.

## 5. Consequence for the next design
The errors compensate each other, so correcting one alone makes other results worse. The trials v71 to v85 showed this pattern. Proposed as one version:
1. France path back to about 32 ohm, with the real tie lengths.
2. New load flow on the network as built, new start angles, no hand-made power corrections; plant output corrected for no 3 first.
3. Tripped plants keep their gates on at zero order, so their own current loop cancels the filter (`patch_gateon.py`, no nodes). A breaker per plant would cost 63 nodes.
4. Refit of the fitted relays, then replacement of the clock-driven southern steps by relays.
5. Load exponent 4.1 and load frequency dependence as separate tests afterwards; they affect the voltage rise and the dip.

## 6. Limits of this audit
No simulation was run. Effects marked calculated or judged need a test. The cause of no 3 is open. Part II: `run_extremes.py` read 8 long runs and `timers.py` 7 mitigation cases, not all.
The ranking of the measures was not re-tested on a corrected model.

Commands: see the first lines of each script in `iberia_eq/audit/`.

## 7. Origin of findings 1 to 5 (RUNLOG review, added 2026-12-27 on the owner's question)

| No | Origin | Known before the audit? |
|---|---|---|
| 1 | S34 sec 197 (2026-12-19), chain v49: ties halved to cure the Catalonia collapse, L_CEW x2.18 to keep the total constant; the formula treated one tie, not two in parallel | Yes, S36 sec 26 (2026-12-24). v68 stayed the best run because the shorter path brought the deep dip back |
| 2 | Two parts. The total surplus (+900 MW) was already in the first v2 builds. Its concentration on the N unit came with the halved ties of v49: that unit gave about 891 MW in v18g2b and 1,323 MW in v68 | Yes: total in the S30/S31 notes ("need reconciling"); overload in S34 sec 207 ("overload of an embedded unit, open"). Never closed |
| 3 | Calibration of 28 November (`cal_v4a`, RUNLOG S30 sec 28) cut every order by 1.5-5 %, because the plants then gave constant current and 3.6 % too much power. The control was changed to constant power soon after, but the cut stayed | Yes: RUNLOG line "RES P 19,875 MW ... as expected: the cal_v4a Pref factors"; never undone |
| 4 | S34 sec 10 (Portugal, 1,073 MW) and S34b sec 42 (2,198 MW from r 80, 2026-12-10): added because the frequency fell too late. The report gives time and MW only, no place or setting. Owner decision 2026-12-24 (S36 sec 21): keep scheduled for now | Yes, documented |
| 5 | S30 sec 25: plants trip by gate blocking. A breaker per plant costs 63 nodes. Variable branch without nodes (patch_cftrip) built, but it moved the pre-event voltage by about +3 kV (S34c sec 108); bench test proposed in S35 sec 8, not done | Yes, noted as ~170 Mvar; now measured about 300 Mvar at r 79.5 |

- Run M0 (S35 sec 14) had no scheduled trip after r 76 and still collapsed like the report (6.3 GW renewable loss by r 80, separation r 81.48 against 81.50):
  the clock steps are not needed for the collapse.
- Node budget: 192 of 200 in use. Corrections 1 to 4 change values or signals (no node). For no 5 the breaker (63 nodes) is excluded; section 5 item 3
  is therefore replaced by a filter branch that switches itself off (no new node), after a small bench test.

## 8. Repeat of the audit on the best run v102ge2Cc (2026-12-30, agent: claude-paper)

Same scripts, builds v102k / v102ge2 / v102ge2C, records v102kb1 / v102ge2b / v102ge2Cc; compared with v68 (sec 1).

| No | v68 | v102 | State |
|---|---|---|---|
| 1 France path | L_CEW 34.9 ohm | 24.0 ohm | corrected |
| 2 Start dispatch | units +761 MW above design; N unit 1,313 MW on 844 MVA | units +722 MW; N unit 656 MW. The 623 MW taken from it were given to G4: 1,192 MW against 570 (0.74 pu of its rating) | moved, not corrected |
| 3 RES orders | 19,870 MW (design 20,590) | 19,870 MW | open; corrected in v93 only |
| 4 Loss on the clock | 15 steps, 0.157 of RF_S | 31 steps, 0.415 of RF_S (ramp r 77.94-79.44 and early losses x1.5) | larger; 3,125 MW of loss by r 79.5. RES power really lost at r 79.5: 5,508 MW, report 3,821 |
| 4, decision | | | settled by the owner on 2026-12-30: the report's list is incomplete, so the size is tuned within a realistic range; no longer an open audit item |
| 5 Filters of tripped plants | about +300 Mvar | 0-2 Mvar | corrected |
| 6 Load Q exponent | 6 (report 4.13) | 6 | open |
| 7 Load against frequency | none | none | open |
| 8 RES netted in the load | 4,047 MW | 4,047 MW | open, state in Part I |
| 10 Fault levels | 2.5-3.7 times the report at hubs | the same | inherent |
| 12 Over-excitation limiter | none | none | open |
| 16 Relay settings | several differ from the published ones | Sevilla, Caceres and Malaga delay as published (thresholds of Sevilla and Malaga 1.0915, 1.0916); 4b 1.1084 / 0.2 s (1.089 / 1.5); Cuenca 1.1004 / 1.2 s (1.11 / 1.2); Segovia delay 1.42 s (0.5) | partly |
| 19 Morocco inertia | 4 s, no source | 16 s, no source | open |

New in v102:
- **N unit reactive power.** 663 Mvar delivered at 656 MW (933 MVA on 844, 1.11 pu) while G4 absorbs 445 Mvar; N bus +7.6 kV against Fig 2-4 (v68 -0.5). In v68 the unit gave -140 Mvar. Probable cause: its power was cut by 623 MW, its field was not (Efd 3.05 -> 2.90). v97 758 Mvar.
- **Load P exponent 1.5, 2.0 in six areas** (v68 0.8; report's load model 2: 0.79 on average, 1.2 for its residential part, [FR] Table 4-23). It is the main reason for the import: AC import at r 53 1,321 MW (v97 with 0.8: 645).
- **AC import before the cascade 2,234 MW, report 1,108 MW.**
- Droop XCc 0.10 on 16 units, knee 1.21: fitted.
- Settings do not change between the stages, relays are dormant before r 76 (RUNLOG sec 190). Iberian units stay together until r 83 (within 45 degrees of the NW unit); the pole slip is between Iberia and the Continent.

## 9. Repeat on run A, v112fa2 (2027-01-02, agent: claude-paper)

Same scripts, records v112fa2b1 (r 0-55), v112fa2b (55-76), collapse stage v112fa2c. One case file (v2.pscx, last changed before the first stage) serves all stages.

| No | v102 | Run A | State |
|---|---|---|---|
| 1 France path | 24.0 ohm | 24.0 ohm | corrected |
| 2 Start dispatch | units +722 MW above design; G4 1,192 MW against 570 | units +761 MW (r 0.5); G4 1,213 MW against 570 | open |
| 3 RES orders | 19,870 MW (design 20,590) | 19,869 MW | open |
| 4 Loss on the clock | 31 steps, 0.415 of RF_S | 15 steps, 0.214 of RF_S (2,773 MW) after r 80; the clock-timed ramp is replaced by relays on six plant groups | improved; the rest settled by the owner |
| 5 Filters of tripped plants | 0-2 Mvar | 0-9 Mvar per fully tripped plant | corrected |
| 6 Load Q exponent | 6 (report 4.13) | not changed | open |
| 7 Load against frequency | none | none | open |
| 8 RES netted in the load | 4,047 MW | the same | state in Part I |
| 10 Fault levels | 2.5-3.7 times the report at hubs | 2.5-3.7 | inherent |
| 12 Over-excitation limiter | none | none | open |
| 16 Relay settings | several differ | Sevilla, Caceres as published within 0.6 kV; Malaga 1.0916 / 1.0 s (1.0989 / 1.0); Cuenca 1.0951 / 1.2 (1.11 / 1.2); Segovia 1.0437 / 1.42 (1.1 / 0.5); 4b 1.1004 / 0.2 (1.089 / 1.5) | partly |
| 17 20 % of each area plant never trips | all ten groups | four groups (Sbase 998.89, 2015.56, 2978.89, 1784.44) | improved |
| 19 Morocco inertia | 16 s, no source | the same | open |
| N unit | 656 MW, 663 Mvar, 1.11 pu | 658-662 MW, 657-663 Mvar, 1.11 pu; 1.20 pu at r 79.5 | open |
| AC import r 76 | 2,234 MW (report 1,108) | 2,003 MW | slightly better, open |
| Settings changed between stages | some (Kiq, relays) | none | corrected |
| Granada and 4a on a timer | no | no | corrected |

New checks on run A:
- Only Granada trips before r 76 (r 57.267). All eleven named plants and the six group stages trip by their own relays. No unit speed differs from the Iberian group before the separation (angles within 45 degrees to r 83).
- Units above their rating at r 76: 414 MW unit 1.12 pu, N unit 1.11, 1,035 MW unit 1.07, 535 MW unit 1.04, 621 MW unit 1.04. Converter plants 0.76-0.89 pu, below the 1.1 pu limit.
- **New fitted relays.** Three of the six group limits are below 1.10 pu (WAN 1.0995, GRA 1.0940, SE 1.0915) and Granada's delay is 0.86 s, while the report calls its trip instantaneous. No source: [fit].
- **Lost renewable power** r 76.15-79.5: 5,748 MW (v105 5,719; report 3,821 in Fig 3-7). Owner accepted a larger loss because the report's list is incomplete; the size must be stated.
- **Clock events left:** 15 listed losses, one gas unit that loses 165 MW of its output at r 80.10 (earlier notes call it "the 330 MW unit": 330 MW is its design output), HVDC block r 83.96.
- **Tool error found:** the order of units in v2.map differs from the record when one case folder is rebuilt per stage. The audit scripts now take the order from the record (`rec_order.py`). Sections 1-8 are not affected: map and record agree for v68, v102, v105 and the Part II 2.0 cases checked.
- **Differences from v105ge2C in units, plants and pumps** (all fields compared): reactive control gain Kiq halved on 16 units from r 0; relay limits and delays of the plants. Nothing else. No field differs from the preview v112r4q. Findings of section 1 not listed in the table above (9, 11, 13-15, 18, 20-22) were not re-measured; no unit, plant or pump field behind them has changed.
- **Same settings in all stages:** v2.pscx was last written at 08:51:18, run v112fa2b1 started at 08:51:20; the later stages (12:52, 14:25) used the same file.
- **Run against its preview:** v112fa2c equals v112r4qc exactly (84 voltage and exchange signals, r 76-87.66, largest difference 0.0). Exchange rms 740 MW, best shift -0.02 s; Carmona rms 3.4 kV (v105ge2Cc 787 MW, -0.02 s, 3.3 kV).
- **Relay trip times:** 4a 76.47, 4b 76.84, 5b1 77.57, Sevilla 77.89, Segovia 77.94, Caceres 78.37, TS3 78.42, Cadiz 78.72, Malaga 78.92, Cuenca 79.13; six groups 78.08-79.11.
- **Curve faults still visible:** Carmona dip near r 58 (418 kV against 424), 2-4 kV low at r 62-65, exchange about 900 MW too much import before r 76, swing peaks 900 and 1,900 MW too low, frequency below the report after r 81.5.

### 9.1 Impact of the open findings (2027-01-02, agent: claude-paper; owner's questions, existing records only)

- **Listed losses:** 15 rows of Table 3-1, r 80.02-81.50, 2,033 MW in the report (SOURCES sec 15, without the gas unit). Scaled x1.5 in the model, but applied to groups that have partly tripped: about 1,140 MW really lost in run A by order change (share and power per plant, r 79.95-81.6), plus at most about 160 MW at two groups that trip meanwhile. The six relay groups (1,986 MW) replaced the fitted *unlisted* loss r 78-79.5, not these rows.
- **Dispatch:** the fleet is not overloaded: 12,450 MW on 17,600 MVA. 760 MW is the excess over the load flow (11,690 MW).
- **AC import:** exchange with France +352 MW (r 0.5) to -2,003 MW (r 76), change 2,355 MW: renewables -1,047, units +55, so load and network losses take about 1,360 MW more. Report: +360 to -1,108, change about 1,470. Main cause of the excess: load P exponent 1.5 / 2.0 with the rising voltage (v97 with 0.8: 645 MW at r 53 against 1,321). v107 with 1.2 / 1.6: 674 MW, but Carmona 4 kV low.
- **Load exponents against [FR] Table 4-23:** Q 6.0 is the industrial value, the top of the table. P 1.5 is the highest value in the table; P 2.0 (six areas) is above it.
- **Load against frequency:** offline at 1.5 %/Hz no change of the second dip. About 25 GW of load: some 560 MW less at 48.5 Hz (calculated). It would act only after r 80.5, where the model's frequency is below the report.
- **Over-excitation:** field voltage at rated load about 2.4 pu (calculated from Xd 1.79, Xq 1.71, power factor 0.9). Before r 76 only the N unit is above it (2.87, 120 %). In the swing and the collapse (r 80-83.5) about ten units pass it at their peaks (up to 3.4, N unit 3.63); how long was not measured. A limiter needs no electrical node.
- **Owner's decision:** Morocco's inertia is a fitted value; no longer an open finding. State it as fitted in the paper.
- **Addition on dispatch and import:** the start dispatch and the RES orders were corrected in v93 and v111, not in the line v97-v102-v105-v112. v111 keeps the load exponents of v102, has the corrected load flow and load x0.9873: import 519 MW at r 53 (report about 550, v102 1,306), but Carmona 4.6 kV low at r 45-54.5, so it was stopped (RUNLOG, v111kb1). The exponents are therefore not the only cause of the high import: it grows with the voltage rise, and dispatch, load level and voltage act together.
- **Listed losses by relay (idea, not built):** plant voltages in run A fall at r 80.0-80.5 and rise again after 80.6. Rows at r 80.02-80.48 could only follow overvoltage relays that pick up at about r 78.3-78.5 with a delay near 1.5-2 s; later rows could follow higher limits. Both are dormant before r 76.
