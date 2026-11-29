# v5 dynamics design: RMS twin and PSCAD model (draft for the owner's approval)

*Version 0.1, 2026-11-28, agent: claude-main. Evidence: RUNLOG S30 §28–§42. Status: **proposed, nothing implemented**.*

This document is the single design for the dynamic behaviour of the v2 Iberian model from version v5 on. Every
change to the dynamics is designed here first, then implemented in both the RMS twin and PSCAD, then verified. Changes
that are not in this document are test options only and are never part of a calibrated model.

## 1. Purpose and principles

**Goal:** a PSCAD model whose pre-event state and event dynamics match the 28 April 2025 event ([FR] is the authority;
[CA] supplementary), so that prevention measures P1–P7 can be studied on a faithful model (PLAN §1d: fidelity first).

**The RMS twin** (`iberia_eq/rms/`) is a fast phasor version of the PSCAD case: 20 s takes 15–25 s against ≈ 1.6 h
in PSCAD. It is used for:
- tuning and calibration sweeps;
- small-signal (eigenvalue) analysis;
- root-cause analysis (participation, sensitivities, structural tests; S30 §42);
- pre-checking every PSCAD run.

PSCAD confirms the result of each tuning step with one short run.

**Principles:**
1. **One source of truth for data.** The RMS reads the built PSCAD case (`.pscx` instances, build log) and the same
   pandapower state and `--cal` JSON. No parameter is typed twice.
2. **One-to-one mirror.** Each PSCAD block that matters at fundamental frequency has the same equation in the RMS.
   RMS-only features are allowed only as analysis tools (linearisation, participation, sensitivities). They are never
   behaviour that PSCAD lacks.
3. **Design before change.** A behaviour change enters through this document (section 3), with its physical
   justification and a source. AGENTS.md rule: a number needs a SOURCES.md entry before it is used. A value fitted to a
   report target is marked [fit] with the target it meets.
4. **Root cause before fix.** A mismatch is explained (RMS analysis) before anything is changed. No compensating
   elements without a physical counterpart. If an equivalent parameter is unavoidable, it is named as such and
   documented (e.g. an equivalent damping coefficient).
5. **Twin equivalence is checked, not assumed.** Section 5 lists the gates; a quantity is tuned in RMS only once its
   gate has passed. Known non-mirrored phenomena are listed (section 5.3).

## 2. Baseline (v4, as built in PSCAD case v4b–v4e) and what is wrong with it

| area | v4 behaviour | problem found | evidence |
|---|---|---|---|
| RES plants | grid-following; controlled current = POI current (filter inside the loop); IDREF0 = PSET / ONE, i.e. **constant current** (P ∝ V); IQ = Kpf·ID; plus the S22 POD term ID += 0.4·(P − lag₀.₅(P)) | P ∝ V: +3.6 % RES P error (§28); supplies ≈ 20 points of artificial damping that hides the exciters' negative damping (§42). The POD term is a leftover of the IEEE-39 stage with no source | §31, §41, §42 |
| synchronous units | 6th-order machine, step-up lumped; AC1C exciter KA 80, TA 0.02, KF 0.03, TF 1, XC 0.03 / 0.05; outer Q loop (Kdrp 4, Kiq 0.005, sample at 5 s); governor Kgov 5.73, Tgov 2, GovLim 0.054; **no PSS** | fast high-gain excitation on under-excited units gives strong negative damping of the electromechanical modes (σ +0.40 / +0.46 with power-controlled RES); no PSS, although the report's CCGTs have one | §40, §42 |
| loads | exponential, α 0.8 / β 4.1 on the 20 ms filtered meter voltage; R–L elements (so in PSCAD Q ∝ 1/f, P independent of f) | RMS lacks the R–L frequency dependence of Q (mirror gap, not a design question) | §42 |
| France / CE | ideal 50 Hz source behind 20 Ω (no source), fr-dang −6.0 for the tie flow | inter-area mode 0.32–0.34 Hz with 2–5 % damping vs [FR] 0.20 Hz / 0.28 %; import limit 3,955 MW vs 4,609 | §27, §32, §37 |
| start-up | units as sources to 2 s, machines at 2 s, locked to 5 s, release at 5 s (PMH, QH, VH held) | none (mirrored exactly) | §31 |
| pre-event voltage | 400 kV south +2…+4 kV above the load flow | arises at the 2 s hand-over in PSCAD only; not ripple-driven; cause open | §28, §32 |

## 3. v5 component design

Each item: intended behaviour, justification and source, parameters (initial → how they are set), calibration target.

### 3.1 RES plants (grid-following, 21 plants)
- **Active power: power control.** IDREF = min(PSET / VDF, Imax), with VDF the 8 ms filtered d-axis voltage already in
  the module. Real grid-following plants control P to the set-point within ≈ 0.1 s; the report gives no P–V coupling
  of plant output.
  - PSCAD: one block input, the divider `div (34,4)` IN2: ONE → VDF.
  - RMS: `RES_PL` (state IDs, current lag TC = 20 ms [inf], the module's current-loop closed-loop time).
- **Reactive power:** unchanged, IQ = Kpf·IDREF (fixed power factor, Kpf from calibration §28). The filter stays inside
  the loop.
- **POD term: removed** (module gain (26,336) G 0.4 → 0). No source; leftover of S22. Removing it changes the dispatch
  at the hand-over by ≈ +95 MW tie (§32), which the dispatch calibration absorbs.
- **Pref calibration factors (`res_pref`): reset.** They were fitted to the P ∝ V law; recalibrate (target: plant P =
  load-flow P at the settled state).
- OV relays, trip logic, the 10–15 Hz ripple decision (§17): unchanged.

### 3.2 Synchronous units (17 units: G1–G8, E1–E3, Morocco; pumps M1–M7)
- **Machine model: round rotor, two q-axis damper windings (PSCAD sync_machine `Nqaxw = 2`), 6th order in the twin.**
  Correction of S31 sec 19: every v2–v5 PSCAD case had `Nqaxw = 1` (one q damper, Xq' / Tq0' silently unused), while
  the machine data (Xq' 0.228, Tq0' 0.85 s) and the twin are round-rotor. The nuclear, CCGT and coal units that carry
  the modes here are round-rotor machines. From v5 on, PSCAD uses `Nqaxw = 2` in SyncUnit and PumpUnit
  (`make_def_variant.py ... SyncUnit:master:sync_machine@23,21:Nqaxw=1:2`, same for PumpUnit).
- Step-up lumping, start-up sequence, outer Q loop, governor: unchanged (mirrored; their parameters have
  sources or calibrations).
- **Exciter:** AC1C stays the structure. **Gains to be checked against the real unit types before v5 is frozen.** KA 80
  was chosen in §18 against the southern-bus jitter, not from unit data. Action: SOURCES entry for typical exciter types
  of Spanish CCGT / nuclear / hydro units ([FR] chapter 4 model descriptions, ENTSO-E / REE dynamic model data if
  available). If no source exists: keep KA 80 [inf] and say so.
- **PSS (new):** PSS1A (speed input, washout Tw 10 s, two lead–lags, gain Kpss, output ±0.1 pu added to VREF after the
  5 s release).
  - On the CCGT aggregates (G6 SW CCGT, G7 E CCGT): [FR] Table 4-12, CCGT PSSs in service; taking them all out costs
    1.12 points of inter-area damping.
  - Not on the nuclear units (G1–G3): [FR] p.270, NPPs have no PSS.
  - Other aggregates (G4 thermal, G5 hydro, G8 PT conventional, embedded E1–E3): PSS presence unknown. They start
    without one [inf]; added only if the damping targets cannot be met otherwise, and then documented as [fit].
  - **Tuning by phase compensation, not by trial:** lead–lag set from the GEP phase of each unit (`rms_gep.py`, §40)
    over 0.2–1 Hz, so that the damping torque is positive for both the 0.2 Hz inter-area and the 0.5–0.6 Hz modes. The
    gain is fitted to the damping targets.
  - PSCAD: a PSS block chain added to the SyncUnit definition by a patch script (pattern of `add_qloop.py`), Kpss
    published with default 0 = old behaviour.

### 3.3 Loads
- Exponential voltage dependence unchanged (α 0.8, β 4.1, sources in SOURCES / build_v2).
- **Frequency dependence: mirror PSCAD exactly** (R–L: P independent of f, Q ∝ f⁻¹ for the inductive part). This is a
  mirror correction of the RMS, not a new behaviour. Load frequency damping beyond the R–L physics (kpf > 0) is not
  added unless a source gives it.

### 3.4 Continental Europe equivalent (replaces the France infinite bus)
- Structure (§33–§38): bus FR —X_IW— CE-West (SyncUnit, heavy, western primary control) —X_EW— CE-East (SyncUnit).
- Initial fit [fit]: X_IW 14 Ω, X_EW 120 Ω, S 50 GVA each, H_W 2.03 s, H_E 4.82 s, Kgov_W 15 (≈ 15 GW/Hz), Tgov 8 s,
  GovLim 0.06, Kgov_E 3.
  - Meets f 0.202 / 0.180 / 0.168 Hz (target 0.20 / 0.18 / 0.17, [FR] Tables 4-12…4-15).
  - Meets the import limit 4,611 MW (target 4,609, [CA] p.54/105).
  - Refit after the RES and PSS changes, since they change the Iberian side.
- **Damping:**
  - First from the physical sources (Iberian PSSs, the RES power control).
  - Only a remaining gap may be closed by an **equivalent damping coefficient D on CE-East**, named and documented
    as a modal-fit parameter; never on CE-West, and never called a governor.
  - The negative CE governor gain of §36 is retired.
- Pre-event tie flow: P_t ≈ 500 MW at 12:32:00 ([CA] p.104) through the CE-West dispatch (replaces fr-dang).
- PSCAD: build_v2 option `--ce <json>`: two SyncUnit instances, two lines, no source3. Check NODES ≤ 200 and pages ≤ 64.

### 3.5 Unchanged
Network, transformers, Morocco, pumps and their tripping, HVDC load, rooftop PV block (PVr tracking), replay drivers,
defence-plan logic, breakers, start-up sequence.

## 4. Calibration targets (v5)

| # | quantity | target | source |
|---|---|---|---|
| T1 | inter-area mode, base | 0.20 Hz, 0.28 % | [FR] Tables 4-11…4-16 |
| T2 | Spanish SG inertia ×2 / ×3 | 0.18 Hz 1.21 % / 0.17 Hz 3.03 % | [FR] Table 4-15 |
| T3 | AC flow −394 / −192 / +210 / +446 MW | damping 1.18 / 0.75 / −0.14 / −0.52 % | [FR] Table 4-16 |
| T4 | all CCGT PSS off | −0.84 % | [FR] Table 4-12 |
| T5 | tie import at the 90° slip | 4,609 MW | [CA] p.54/105, SOURCES §12.5 |
| T6 | tie export swing peak | 5,587 MW | same |
| T7 | pre-event tie flow 12:32:00 | ≈ +500 MW AC | [CA] p.104 |
| T8 | RES / unit dispatch | load flow (cal_pre) | `base_vk3` state |
| T9 | 400 kV voltages pre-event | load flow ± 2 kV | load flow; [FR] Fig 2-4 checks |
| T10 | local mode | ≈ 0.6–0.67 Hz, poorly damped | [FR] p.11, [CVH] p.3 |
| T11 | frequency before separation | [FR] Fig 1-10 (Iberia, CE) | [FR] |
| T12 | defence-plan timing | [CA] p.49–57 | [CA] |

Order of fitting:
1. RES and PSS (physical);
2. the CE refit (T1, T2, T5);
3. the damping check (T1–T4);
4. dispatch (T7, T8);
5. voltage (T9);
6. event items (T6, T10–T12).

## 5. RMS–PSCAD equivalence

### 5.0 Twin validity rules (S31 sec 19, after the v5 failure in PSCAD)
The v5 design passed every RMS gate and lost synchronism in PSCAD at 8.5 s (1.02 Hz nuclear mode, sigma +0.9/s).
Cause: a structural mismatch (one q damper in PSCAD, two in the twin) that the system-level checks could not see,
because they were made with constant-current RES, whose damping hid the missing machine damping. Rules from now on:
1. **Structure audit before every use** (`iberia_eq/rms/audit_twin.py`, run by `case_v2.load_case`): every block
   setting the twin hard-codes (machine order and constants, AC1C structure and limits) is compared with the case's
   definitions. A mismatch is printed as `TWIN AUDIT`; the twin follows `Nqaxw` automatically (5th / 6th order).
   New hard-coded twin constants must be added to the audit.
2. **Component checks, not only system checks:** each element whose model differs between the tools (machine +
   exciter + PSS, RES plant, CE machines) is checked in a mode that its damping actually matters for. A system check
   with another element dominating the damping (constant-current RES, §42) does not count for the element.
3. **Prediction before the PSCAD run:** the twin's eigenvalues of a case are written to `sweep/modes_<case>.txt` before
   its PSCAD run; the comparison (frequency within 10 %, growth / decay sign and sigma within ±0.3/s or ±1 damping
   point) is logged. A twin result is used for PSCAD design decisions only in the configurations it has passed.
4. Recorded tests of the root cause (S31 sec 18–19): v5a2 (PSCAD 1.02 Hz, sigma +0.85…+1.00; twin 5th order 0.99 Hz,
   +1.44), h3cc and h2nuc (5th order), v5a_q2 and v5c_q2 (6th order).

### 5.1 Gates already passed (v4 behaviour)
- Settle: source stage per-bus V rms 0.22–0.26 kV; dispatch, RES P/Q, machine Q within 1–10 %; swing frequency within
  6 % (§31).
- Tie step tests: peaks within 1–7 %, the same slip outcomes (§32).
- POD-off dispatch shift: +97 vs +93 MW (§32).

### 5.2 Gates for v5 (each after the matching PSCAD run)
1. v5 cold settle (20 s): the §31 quantities.
2. One tie step test and one import ramp (T5).
3. One small-disturbance ring-down (e.g. a 500 MW load step) for the mode frequency and damping: the PSCAD damping
   must match the RMS eigenvalue within ±0.5 points before RMS damping results are trusted. The v4 gap (RMS 1–2 % vs
   PSCAD 4.5–5 %, §31) must be explained by this test.

### 5.3 Known non-mirrored phenomena (PSCAD only)
- The 10–15 Hz RES–machine ripple on the southern buses (§17, §31).
- The 2 s southern voltage step (+2…+4 kV, §32): cause open, under investigation in PSCAD (load and pump currents).
- Switching-level behaviour, relay measurement details, exact cascade timing.

## 6. Retired test options (RMS code keeps them for analysis, never in a calibrated model)
- negative CE governor gain (§36);
- `RES_CP` (algebraic constant power, §40) and `RES_QI` (§41);
- `--xc-sign`, `--init lf`, `--vref lf`, `--src xd2`, `--cf` (§31–§32);
- untuned PSS sweeps (§37, §39);
- `inf_at_W` (§37).

## 7. Work order from here

**A. v5 dynamics (this document)**
1. Owner approves this design (or changes it).
2. SOURCES: exciter data for the unit types; PSS presence per unit type. Until then [inf] as stated.
3. RMS:
   - mirror the R–L load frequency dependence;
   - RES power control without POD;
   - PSS1A with GEP-based tuning on the CCGTs;
   - recalibrate the Pref factors;
   - refit the CE (T1, T2, T5), then the damping check (T1–T4).
4. PSCAD (owner's go for runs):
   - RES divider → VDF and POD gain 0 (definition patch);
   - PSS chain in the SyncUnit (patch, Kpss published);
   - build_v2 `--ce`;
   - gates of 5.2: settle, tie step, ramp, ring-down.

**B. Pre-event state**
5. Dispatch and tie with v5 (cal_pre / RMS balancing, `--cal` JSON; T7, T8). Note: the v4 pass-2 case v4e was built but
   never run (stopped by the owner, §28); it is superseded by v5.
6. The 2 s southern voltage step (open, §32): a short PSCAD run with the load and pump currents recorded (rebuild);
   per-bus Q balance. It decides the voltage calibration (T9).

**C. Event mechanisms (before the replay)**
7. Export swing peak (T6) and an out-of-step relay ([FR] p.182: DRS trips after two beats; BRKFR is time-scheduled
   today).
8. Defence plan in RMS (pump shedding 49.5 / 49.3 Hz, LFDD 49.0…48.0 Hz, Morocco relay, HVDC block) against [CA]
   p.49–57 (T12); then the same in a PSCAD short test (the logic is already built and tested, §26).
9. Frequency response before separation (T11), with the CE equivalent.
10. Local 0.6 Hz mode (T10): check whether v5 reproduces a lightly damped south-west mode.
11. RES OV relays (Table 3-3): threshold offsets from the model's pre-event voltage (§19); verify trips in the replay.

**D. Replay and fidelity gate**
12. Pre-event minute (compressed 5×, rooftop PV, drivers; [FR] voltage rise ≈ +12 kV, France export 1,500 → 450 MW).
13. Snapshot at report 75 s, 1:1 cascade variants, fidelity scoring by tiers (§22). Gate: primary score ≤ 0.5.

**E. Prevention (blocked until D passes):** P1–P7 (PLAN §3a / WP11).

**F. Housekeeping (any time):**
- recheck the instance attributions made before the infx fix (§20 E3 CAT, §24 emb_mode);
- replay_fig inverse time map;
- live test hooks (snapshot-frozen blocks, §27);
- delete the proven outputs (rp_*, v4b/v4d once v5 replaces them).
