# Mitigation (prevention) studies — plan and run index

Started S35 sec 11 (2026-12-22, claude-mac, owner request). Everything for these what-if runs lives in this folder:
`MITIGATION_PLAN.md` (this file), `stagec_mit*.txt` (stage-C specs), `jobs_mit*.txt` (queue files, copied into `../queue.d`),
`MITIGATION_RUNS.txt` (record tags under the mitigation guard rule), `logs/` (scores), `figs/` (overlays, comparisons).
PSCAD cases and records stay where the tools expect them (`C:\PSCAD_work\claude-main\<case>`, `...\v2_runs\<case>c`).
RUNLOG points here from S35 sec 11 on; every batch also gets a short RUNLOG entry.

## 1. Goal (PLAN.md WP11, unchanged)
Test the report's prevention measures on the replicated event: which of them, alone, would have kept the Iberian system from
the overvoltage cascade and collapse of 28 April 2025, with the operating point unchanged. The claim needs:
- the **control** measure P7 (inertia +20 %) to behave like the report (does NOT prevent, [FR] p.302), and
- at least one of P1-P6 to prevent, with the pre-event check (C7) passed.

## 2. Rules (PLAN.md C6 / C7 + owner rules)
1. **Emergent only (C6).** A forced trip cannot be prevented, so a mitigation run has no scheduled trip after the measure starts.
   Base M0 = the provisional best's set-up (v58mY1k3e) with Badajoz 4a by its relay (no rforce), the CCGT r 80.1 trip off
   (`trip ...@99999`) and the unnamed Table 3-1 losses x0 (`unlate=0@80`). M0 must still collapse; if it does not, the
   emergent base is not ready and no prevention claim is made.
   Granada (r 57.22) stays scheduled: it is the event's documented trigger, recorded on a 5 ms transient that no setting
   reproduces. Measures that start at r 76 cannot reach it anyway; r 0 measures are judged on the cascade after it.
   The pre-r 76 documented loss drivers stay as in every run (same reason).
2. **Operating point kept (C7).** A measure must not move the pre-event state out of the report's band (400 kV 400-430 kV,
   f 50 Hz, same dispatch and exchanges). r 76 measures that are dormant before r 76 keep it by construction (same snapshot).
3. **No mid-run switch (owner).** A measure is either in place from the stage it starts in (r 0 chain), or it starts at the r 76
   restart and is shown to be dormant before r 76 (it would not have acted on the B1 / B2 records).
4. **What-if guard rule (owner, 12-22).** Relays are expected NOT to trip as in the event. run_guard judges the records listed in
   `MITIGATION_RUNS.txt` and logs every departure, but never stops them. Calibration runs keep the strict rules.
5. **Solvers.** 7 PSCAD solvers at once: an 8th fails at solver start (RUNLOG S35 sec 17, S34 sec 71; the queue allows 9). Mitigation jobs wait on dependencies so the total
   never exceeds 7; a failed launch from a queue-level retry leaves a half-patched case, which must be deleted first.
6. Every measure value is sourced (report page) or labelled [fit] / [inf] with its reasoning; new sources go to SOURCES.md.

## 3. Outcome per run (what every batch reports)
Named-relay and zone trips (time, MW), RES MW lost by r 80 / 83, France separation (BRKFR) yes / time, Iberian f minimum,
Carmona / Madrid maximum, collapse yes / no, pre-event check (C7). Tools: trip_times, zone_loss, dip_min, curve_score,
power_balance, report_overlay, fig_runs_cmp.

## 4. Measures (PLAN.md WP11) and status
| # | Measure (report source) | How in the model | Start | Status |
|---|---|---|---|---|
| M0 | Emergent control (no scheduled trip after r 76) | v58mY1k3e - rforce, CCGT off, unlate x0 | r 76 | **done: collapses like the report** (emergent base valid) |
| P5 | OV protection compliant with 1.10 pu / 60 min (p.141-142) | every named relay and zone stage >= 1.10 pu (CAC stage 2 +0.56 kV, PT_S stage 2 +4.88 kV / stage 3 440 kV; Segovia, Malaga, Sevilla, Cuenca, Cadiz, 4a, 4b raised); delays unchanged. Dormant: higher levels than M0 | r 76 | **P5 done: prevents** (no trip, no separation, f 49.96 Hz); 1b P5a / P5b and 2 Q1 / Q2 (4a / 4a+4b only) running |
| P2 | Automatic shunt-reactor connection on the voltage rise (sec 4.4.3.4) | signal-switched reactors at the 400 kV reactor buses (zero-node: lower the zone shunt C on a latched V > trigger for T); trigger above the pre-r 76 maximum (~1.09 pu) so it is dormant before r 76 | r 76 | needs a new patch (patch_shrx), next |
| P6 | HVDC reactive support (-600 Mvar, p.102) / power reversal (sec 4.4.2.4) | HVDC Q at its absorption limit during the rise; P 1 GW export -> 1 GW import at maximum import; triggered on the rise (dormant before r 76) | r 76 | needs a new patch (HVDC model is P-only today) |
| P1 | RES in voltage control instead of fixed PF (p.298, sec 4.4.3.4) | `Qmode 1` Q(V) droop on the 21 RES_Plant, Vset = each plant's pre-event voltage so the operating point stays (C7) | r 0 chain | after the calibration chains (needs a chain declaration + bench) |
| P3 | More reactive absorption by the synchronous units (sec 4.4.3.4) | AVR / Q-limit settings so the units absorb more; C7 check | r 0 chain | after P1 |
| P4 | 8 x 250 MVA synchronous condensers on the 400 kV grid (p.310) | condensers on 400 kV buses, Pmec 0, AVR at the bus pre-event voltage (node budget to check) | r 0 chain | after P1; node budget first |
| P7 | Inertia +20 % (control: does not prevent, p.302) | H x 1.2 on the Iberian units | r 0 chain | after the calibration chains |

## 5. Batches
| batch | runs | base | started (PC) | result |
|---|---|---|---|---|
| mit1 | M0, P5 | v58kg r 76 snapshot (provisional best set-up) | 2026-12-22 21:22 | M0 collapses (trips within 0.13 s of Table 3-3, BRKFR 81.48, f to 47 Hz by r 83.4); P5 prevents: no relay or zone trip, RES loss ~0, BRKFR closed, f 49.96-50.0 Hz, Carmona / Madrid 420-435 kV to r 84.5 |
| mit1b | P5a, P5b | same | 22:05 | running |
| mit2 | M1 (M0 + Y6 Segovia / Malaga refit), Q1 (M1 + 4a 1.10 pu), Q2 (M1 + 4a, 4b 1.10 pu) | same | 22:12 | see RUNLOG S35 sec 18 |
| mit2b | Q3 / Q4 (M1 + Badajoz 4a pickup 1.085 / 1.090 pu) | same | 22:56 | prevented: 4a holds, no trip until r 84.2 (4b, Segovia, Cuenca at the run end while the scheduled events still act), f 49.96-50.0 Hz, BRKFR closed; identical to Q1 (1.10 pu) |
| mit3 | M2 (every scheduled event after r 76 off), Q1s / Q3s / Q4s (M2 + 4a 1.100 / 1.085 / 1.090 pu) | same | 23:24 | M2 still collapses (trips identical to M1 within 0.02 s, BRKFR 81.46, f below 47 Hz by r 83.4): the cascade is emergent; Q*s: no relay or zone trip at all to r 84.5, f 50.0 Hz, Carmona 427-429 kV; the three pickups give identical results |

The provisional best carries the Moroccan PSS limit added at r 76 (RUNLOG S35 sec 9). Results here are preliminary until the
same runs are repeated on the clean chain v67 (stage E, PSS limit from r 0).
