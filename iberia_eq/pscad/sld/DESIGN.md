# Readable modular PSCAD case: design (claude-mac, 2026-12-23)

Source case: the provisional best `v58mY1k3e/v2.pscx` (stage-C settings baked in). Owner (2026-12-23): breaking the r 76 snapshot
is acceptable. Do one cold settle, designed properly so that no repeated runs are needed.

## 1. Limits that shape the design (PSCAD 5.1 Educational, v58mY1k3e build map)

| quantity | used | limit | note |
|---|---|---|---|
| module pages (NPAGES) | 49 | 64 | one page per module instance: 19 SyncUnit + 7 PumpUnit + 21 RES_Plant + Main + DS |
| nodes | 192 | 200 | control-only modules add no electrical node |
| subsystems | 1 | 1 | |

So at most 15 new module instances. One module per relay is impossible, and also not needed: the per-unit protection already
lives inside the unit models as instance parameters:
- RES_Plant: overvoltage stages Vt1..Vt3 / Tt1..Tt3, Trel, Tforce;
- SyncUnit: under- and over-frequency protection Wuf / Tuf / Wof / Tof, trip;
- PumpUnit: Ttrip / Ptrip.

## 2. Structure

Main page = the single-line diagram only (PowerFactory style, as in `sld_build.py`): busbars, lines, transformers, breakers, unit
modules, loads, bus meters. Next to each unit sits a short link stub that shows where its driving signals come from (for
example `Pref <- SCENARIO`).

Main also carries a row of 8 functional subsystems (single instance each, so 49 + 8 = 57 pages), with the shared DC rail and the
recorder panel beside them:

| module | content (from the trace of the current case) |
|---|---|
| SCENARIO | clock t0 = 20 s (12:32:00), RES driver shapes and group factors RF_*, Table 3-1 unnamed losses UN*, ramps, plant references PR*; every parked step (t 1000 / 99999) is labelled as parked |
| DEFENCE | LFDD under-frequency load shedding (stages per country, factors M_ES / M_PT / M_MA), pump shedding BRKM* |
| LOADS_NORTH | per-bus load voltage dependence (PV*), DSO shedding (DSQ*, DSK, DSL), capacitor OV trips: NW, N, CAT, CYL, ARA |
| LOADS_CENTRE | same: MAD, CAC, VAL |
| LOADS_SOUTH | same: BAD, SCE, SE, GRA, WAN |
| LOADS_PORTUGAL | same: PT-N, PT-S |
| FRANCE_TIE | HVDC law and block (HVB, MHV), AC tie breaker BRKFR, out-of-step AMC / OOS, PFR / QFR |
| MOROCCO_TIE | Morocco tie relay, Strait cable, Moroccan load factors |
| (stays on Main) | the shared DC rail (source1) and all recorders (pgb), so channel names (`V_CAR`, `SyncUnit(0):QOUT`) and every analysis tool stay valid |

Inside each module page: incoming signals as a column of radio-link receivers on the left, outgoing signals as transmitters on
the right, the logic in titled rows in signal-flow order. Each row is one function (for example "LFDD stage ES-3: 48.7 Hz, 0.15 s,
6 %"), and its settings are shown as visible constants.

## 3. How signals cross modules

`master:radiolink` (port at (0, 0), like a data label). There is one transmitter per signal, in the module that drives it. A
receiver gives `Source = <transmitter's definition>`, and a transmitter must sit in a single-instance module or on Main. Per
module, each crossing signal gets one stub: receiver -> short wire -> data label of the same name. All existing local labels stay
as they are, so the logic inside a module is unchanged. Signals into the shared unit models keep entering through their module
ports (Pref, Force, Trip) from a receiver on Main.

## 4. Verification before any run (so that one run is enough)

1. Signal-graph equivalence: flatten the new case (radio links and module ports resolved) and compare it with the source case:
   every block input must be driven by the same block output, and every electrical port must have the same net (the
   `sig()` check of `sld_build.py`). The generator exits on any difference.
2. Build only (no run): 0 errors, no floating input, no position or contention warnings; NPAGES <= 64, NODES unchanged (192),
   storage unchanged except module-call overhead.
3. Static settings check: every RES_Plant / SyncUnit / PumpUnit instance parameter and every constant equals the source case
   (`verify_case.py`-style dump diff).

## 5. The one run

Cold settle from r 0 (STANDARD start) straight through to t 96.5 s (r 84.5) with the stage-C settings. Before launch, check every lever that differs between the chain stages
(v58kg stage A/B vs k3e stage C) against the RUNLOG dormancy proofs. A lever that could act before r 76 is listed here, and the
comparison window is read with it in mind. The result is then compared directly with the accepted chain
(v58kga -> v58kgb -> v58mY1k3ec): Carmona, La Cereal, frequency, lost generation, France exchange, relay trip times. Radio links
may shift a cross-module signal by one 20 us step; any visible difference is traced before acceptance. The settle snapshot at
t 88 s is written in the same run, so mitigation runs can restart from it later.
