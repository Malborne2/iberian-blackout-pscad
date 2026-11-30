# Replay timing ledger — every parameter that depends on the time map or the 5× compression

Kept current by whoever changes a timing-related value (owner's request, 2026-11-30, RUNLOG S31 §49). Purpose: to be
able to rebuild the replay for **real time (tw = 1)** later (PLAN.md §7, item L1) without re-deriving anything.
Each row says what the value is now, where it is set, and what it becomes at tw = 1.

## 1. The time map

Report time r is seconds after 12:32:00. Model time:

    t = t0 + r / tw          for r < TC
    t = t0 + TC / tw + (r - TC)   for r >= TC   (real time after 12:33:16)

| Symbol | Now | Set in | At tw = 1 |
|---|---|---|---|
| t0 (12:32:00) | **12 s** (owner, S31 §41; was 20, earlier 30) | `build_v2.py --t0`, `make_replay.py --t0`, `patch_drivers.py --t0`, `retime_replay.py --old/--new`, twin `rms_replay.py --t0` | unchanged (12 s) |
| tw (compression of r 0–76 s) | **5** | `build_v2.py --tw`, `make_replay.py --tw`, `patch_drivers.py --tw`, `rms_replay.py --tw`, analysis `cascade_events.py --tw`, `report_overlay.py --tw`, `replay_fig.py --tw` | 1 |
| TC (end of compression) | **76 s** (12:33:16, before event 4a 76.46) | hard-coded `TC = 76.0` in `build_v2.py`, `make_replay.py`; `76` in the RT() of the analysis scripts | irrelevant at tw = 1 (map becomes t = t0 + r) |
| run end | 36.5 s (r 84.5) | batch scripts `--dur` | t0 + 84.5 = **96.5 s** |
| snapshot before the cascade | 23.0 s (r 55, before event 3 at 57.22) | batch_s31f `--snap 23.0` | t0 + 55 = **67 s** |

Model time of each event: `MT(r)` in `build_v2.py` / `make_replay.py`. **Every time below is written into the case as
an absolute model time**, so a new tw needs a rebuild (build_v2 --tw 1) or `retime_replay.py`-style shifting, not a
snapshot restart.

## 2. Event and driver times (absolute model times, t0 12, tw 5)

| Item | Report r | Model t now | Set in | Block / parameter |
|---|---|---|---|---|
| RES ramp 500 MW (FR p.13) | 0 → 48 | 12 → 21.6 | `patch_drivers.py --ramp --ramp-end --t0 --tw` | upramp RRAMP X1/X2, Y2 = ramp/psum |
| 317 MW net load step (FR Fig 1-8) | 0 | 12 | `patch_drivers.py --dg` | upramp DGR X1 = t0, X2 = t0 + 0.001 |
| events 2a/2b MW steps (Table 3-1) | 5…53 | 13…22.6 | `build_v2.py` E2 dict, `tstep(MT(ts))` | step blocks E<g><j> |
| rooftop PV enable / reference hold | 0 | 12 | `build_v2.py` PVEN / PVNOT compares (X = MT(0)) | compare X "12.000" after retime |
| PV reference tracking constant | — | T = 1 s | `build_v2.py` integral T | real seconds; check at tw 1 |
| event 3 Granada forced | 57.22 | 23.444 | batch_s31f `Tforce` (RES_Plant Sbase 394.44) | RES_Plant Tforce |
| France AC separation forced (31b) | 81.535 | 32.735 | `build_v2.py tstep("BRKFR", MT(81.535))`; batch_s31g disables via `set_live --cmp 32.735=1000` | compare BRKFR |
| HVDC France block (event 51) | 83.960 | 35.160 | `build_v2.py tstep("HVB")`; batch_s31f `set_live --cmp 12.0=35.160` | compare HVB |
| nuclear trips 41a / 41c / 46 | 82.702 / 83.515 / 83.590 | 33.902 / 34.715 / 34.790 | `make_replay.py --nuclear` (MT) | SyncUnit Ttrip / Ptrip |
| under-frequency logic enable | — | 10 s (fixed) | `build_v2.py` compare UFEN X = 10 | must stay < t0 and after start-up |
| machine release (start-up) | — | Tstart per SyncUnit | build_v2 / gate scripts | must end well before t0 |

## 3. Delays and time constants in real seconds (not compressed)

These act in model seconds. Before r = 76 s one model second is **5 report seconds**, so a delay of d s acts like 5·d s
of report time. After 76 s they are 1:1. At tw = 1 they need no change; at tw 5 they are the reason pre-76 s
behaviour differs.

| Item | Value | Set in |
|---|---|---|
| RES OV relay trip delay Tt1 (named plants, Table 3-3) | 0.1 s; Granada 0.02 s | `make_replay.py --relays` |
| relay measurement filter Trel | 0.05 s | `make_replay.py` |
| aggregate stages Tt2 / Tt3 | 0.1 s | `make_replay.py --agg` |
| Moroccan UF relay | 49.4 Hz, 0.05 s | `build_v2.py ufstage("BRKMA")` |
| PV trip integrator | T 0.05 s | `build_v2.py` |
| SyncUnit governor Tgov, AVR TA/TB/TC, PSS T1–T4/Tw | design file values | `apply_design_pscad.py` from the design files in `rms/` (e.g. `v6j_params.json`) |

## 4. Gains and thresholds tuned under the compression ([fit] values that change at tw = 1)

| Item | Now (tw 5) | Real-time estimate | Evidence | Set in |
|---|---|---|---|---|
| Q-hold integral gain Kiq on G1–G7 (PO 7.4 behaviour) | **0.013** (twin), ~0.011 PSCAD-equivalent | twin tw 1: **0.0022–0.0025** (0.002 → Granada at r 54.65 no cascade; 0.003 → Granada 38, 4a 60.3; 0.005 → 32.4 / 34.6) | RUNLOG S31 §42–43 | design v6j / batch_s31f `--kiq` |
| Q droop Kdrp on G1–G7 | **1** best timing (d1: 4a 77.49 vs 76.46); d2 = 4a 78.87 | re-fit at tw 1 (droop is static, so it should carry; the Kiq drift does not) | RUNLOG S31 §47–48 | batch_s31f/h `--kdrp` |
| aggregate stage thresholds dV2 / dV3, shares | +20 / +30 kV, 2 % / 12 % (a20) | re-fit (the voltage reached before the cascade depends on the Kiq drift) | S31 §45–46 | `make_replay.py --agg`, batch_s31h `--dv --sh` |
| RES relay thresholds | own pre-event bus V + report ΔV | pre-event V is read from the settle run over `--pre` (10–11.4 s at t0 12): window stays before t0 | S30 §17, S31 §39 | `make_replay.py --pre` |
| rooftop PV band | +7 … +19 kV above the held reference | unchanged | S31 §33 | `patch_drivers.py --pv-dv0 --pv-width` |

**Cascade start is quantised by the 0.6 Hz inter-area mode (S31 §50).** The Badajoz voltage reaches the 4a threshold
only on a peak of the 0.6 Hz swing. Before r = 76 s the compression stretches its period to about 8–9 report seconds
(peaks near r 60, 64, 69, 76–77), after 76 s it is 1.7 s. So Kiq does not move 4a smoothly: twin 4a = 78.0 / 76.8 / 64 s
for Kiq 0.014 / 0.0145 / 0.015 (Kdrp 1). At tw = 1 the peaks are 1.7 s apart everywhere and the cascade timing becomes a
far finer function of Kiq; this is a reason to do L1.

Why Kiq changes: the Q-hold integrator drifts the conventional units' Q in model seconds; the pre-event minute lasts
76/5 = 15.2 model seconds at tw 5 but 76 s at tw 1, so the same voltage rise needs about 1/5 of the gain.

## 4a. Real-time build in use (tw = 1, S31 §75): `pscad/build_rt.py`, case v11

| Item | tw 5 (v10) | tw 1 (v11) | Set in |
|---|---|---|---|
| RES ramp RRAMP | 12 → 21.6 s | 12 → 60 s | `patch_drivers.py --tw 1` |
| DGR 525 MW ramp | 12 → 23 s | 12 → 67 s | `patch_v8.py --tw 1` |
| Table 3-1 losses (36 steps on RF_S) | MT(r) | 12 + r (89.55 … 93.50 s) | `patch_v8.py --tw 1` |
| Granada Tforce | 23.444 | **69.22** | `build_rt.py` |
| HVDC block | 35.160 | **95.960** | `build_rt.py` (`set_live --cmp 12.0=95.960`) |
| nuclear Ttrip 41a / 41c / 46 | 33.902 / 34.715 / 34.790 | 94.702 / 95.515 / 95.590 | `make_replay.py --tw 1 --nuclear` |
| Q-hold release + QH / VH hold (L2Q) | 11.5 s | 11.5 s | `patch_qhold.py` |
| stages | 0 → 23.05 → 27.25 → 36.5 | 0 → 12.05 → 88.05 → 96.5 (snapshots 12.0, 88.0) | `build_rt.py` |
| run end | 36.5 s | 96.5 s | `build_rt.py` |

**Q-hold Kiq in real time.** The estimate in §4 (1/5 of the tw-5 gain) is wrong: in real time the loop has 5× more
model seconds to reach its target, so 1/5 starts the cascade at r 55–57 (twin rt1). Twin fit: **5x value × 0.3 / 5**
(rt1f sweep), chosen rt2_0.0032: G1 0.0032, G6 = G7 0.0216, others 0.00216 (kiq-rt factor 333 for the post-76 values);
4a 76.46 s. PSCAD = twin / 1.8 (calibration factor, S31 §73): G1 0.00178, G6 / G7 0.012, others 0.0012; after r 76
(t 88): G4 / G5 0.4, G6 / G7 4.0 (same absolute values as v10).

## 5. Where the map lives in the analysis

`cascade_events.py`, `report_overlay.py`, `replay_fig.py`, `rms/replay_cmp.py` convert model time to report time with
the same `RT()` and take `--t0 --tw`. Report target files `data/targets_fig*.csv` are in report time (s after
12:32:00) and never change.

## 6. Rule

Change any value in this file → update the row (value, script, RUNLOG section) in the same commit.
