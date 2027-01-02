# Analysis and run tools — how to use them (with or without PSCAD)

For agents joining the Iberian-blackout replication. Start with `AGENTS.md`, `PLAN.md`, then `iberia_eq/CATALONIA_OPTIONS.md`
(the open problem and the options). All tools live in `iberia_eq/pscad/`. Run them from the repository root with Python 3.11+
(numpy, scipy, pandapower, matplotlib). Every result you log needs the command line (AGENTS.md §3).

## 1. Data in the repository

| Path | What | Made by |
|---|---|---|
| `data/records/<run>.npz` | full PSCAD record of a run: `t` (s), `names`, `data` (float32, one row per channel; all 764 channels) | `export_records.py` |
| `data/pscad_work/<work>/v2.gf81_x86/` | build files of that run: `Main.f` (every unit's / plant's settings in CALL order), `v2.map` (instance order), `SyncUnit.f`, `PumpUnit.f`, `RES_Plant.f` (the module code) | `export_records.py --builds` |
| `data/pscad_work/v18g2/v2.pscx` | the current PSCAD case (v18g2: Catalonia split, cascade base) | `--pscx` |
| `data/pscad_work/v6j12cs/v2.pscx` | the cold-chain source case for `build_rt.py` | `--pscx` |
| `data/pscad_work/v2_runs/v18g2b/v18g2b.snp` | snapshot at r 76 (t 88 s): restart point of every stage-C run | `--snap` |
| `iberia_eq/pscad/build_<run>.out / .log` | build logs: RES plant buses and Sbase, aggregate pre-event voltages ("aggregate Sbase .. pre ..") | build / stage scripts |
| `data/targets_fig*.csv` | digitised report curves (Fig 1-8, 1-10, 3-7a/b, 4-89 ... 4-91) | stage 0 |

**Exported runs** (all stage C, r 76 → 84.5, from `v18g2b.snp`; the prefix `v18g2b` holds r 55 → 76):

| Run | Settings (RUNLOG) | Catalonia | Why it is here |
|---|---|---|---|
| v18g2c_r1ac | best timing fit (§117) | slips (847°) | reference |
| v18g2c_npc | r1a + G3 PSS off (§120) | slips (458°) | the sourced fix |
| v18g2c_npt4c | np + G2/G3 turbine power off at r 80.4 | in step | margin test |
| v18g2c_tv803c / tv805c | r1a + turbine off at r 80.3 / 80.5 | in step / one slip | fullnet validation |
| v18g2c_n16_24c, r2dc, e3cc | other stage values (§116–117) | slips | cascade sensitivity |
| v18g2c_rc1c, rc6c | report-timed relays (§122) | slips, 1.7 s early | cascade budget |
| v18g2b | r 55–76 prefix | — | `--prefix v18g2b` for cascade_events / report_overlay |

Builds exported: v18g2, and the work folders of the runs above (run name without the trailing `c`). More runs can be exported on
the owner's machine: `python iberia_eq\pscad\export_records.py --runs <run> --builds <work>` (~18 MB per stage-C run; keep each
file < 50 MB).

## 2. Paths: how the tools find the data
- `legacy_out.WORK` is the PSCAD work root: env `PSCAD_WORK`, else `C:\PSCAD_work` if it exists, else `data/pscad_work`.
  Tools read build files from `WORK/<work>/v2.gf81_x86`. `--work` defaults to `WORK/<run without c|c1|c2>`.
- `legacy_out.load(<folder>, "v2")` reads the PSCAD record. If the folder has no record, it reads
  `data/records/<folder name>.npz`. `PSCAD_RECORDS_ONLY=1` forces the exported records.
- On a machine without PSCAD nothing needs setting: `C:\PSCAD_work` is absent, so both fall back to the repository.
- Check (must print the same as RUNLOG §120 / §124):
  ```
  python iberia_eq\pscad\slip_check.py v18g2c_npc v18g2c_tv803c
  # v18g2c_npc ... G2/G3 vs G1 max 458/375 deg -> Catalonia slips
  # v18g2c_tv803c ... 92/114 deg -> CATALONIA IN STEP
  ```

## 3. Tools by task

### Judge a run against the report
| Tool | Command | Output |
|---|---|---|
| `slip_check.py` | `slip_check.py <run> [<run>..] [--from 79.6 --to 81.4]` | f < 49.5 / 49 / 48 Hz times, CE slip time, G2 / G3 rotor angle vs G1. **The Catalonia criterion** (> 180° = slip); use it, not night_summary's dcatmax |
| `cascade_events.py` | `cascade_events.py <run> --tw 1 --prefix v18g2b` | trip times (named relays, aggregates, breakers), f crossings vs report, 400 kV max, AC import |
| `report_overlay.py` | `report_overlay.py <run> --tw 1 --xlim 76 84.5 --prefix v18g2b` | figs/overlay_<run>.png: 400 kV, frequency, RES lost, France exchange vs the report |
| `res_budget.py` | `res_budget.py <run> [<run>..]` | RES generation lost since r 76.2 vs Fig 3-7a accumulated imbalance |
| `tie_flows.py` | `tie_flows.py <run>` | per-tie flows (Vic, Hernani+Arkale) vs Fig 3-15 |
| `speed_split.py` | `speed_split.py <run> --times 80.5 81 82 --units` | every unit's speed; f(CAT) − f(MAD) |
| `agg_stages.py` | `agg_stages.py <run>` | per RES_Plant: VDF rise, stage steps (STGSH) |
| `cat_split_fig.py`, `cat_slip_timeline.py` | `<tool> <run>` | Catalonia figure; G2/G3 P, Q, speed, bus angles around the slip |
| `night_summary.py` | `night_summary.py <run>c --name <variant> --spec <spec> --prefix v18g2b --csv <csv>` | one scored CSV row (batch use) |

### Offline models (no PSCAD; seconds to minutes)
- **`slip_centre_op.py <run> --at 79.6 --lf2 [--var "name:key=val,.."]`**: static network at a recorded instant (pandapower Ybus
  + France as built, EMFs from recorded P/Q, RES currents, the built load law); then CE rotation 0–180°, showing where the
  voltage collapses. Always pass `--lf2`; without it you get the pre-§118 errors. Keys: catfr, ccs, aracs, csval, arac, nfr,
  cew (line X scale), qcat, frsplit/frl, vic.
- **`fullnet_swing.py <run> [--from 79.6 --to 81.4] [--quiet] [--fig f.png] --var "name:k=v,.."`**: whole-network swing replay.
  Every machine swings, everything else replays the record. Validated on 4 PSCAD lever runs (§120); re-validated with new defaults in S34 sec 2 (9 / 9). Use it to screen any change
  to network, machines, HVDC, loads, protection, or the *timing* of recorded events, before PSCAD. Criterion line:
  `G2 / G3 rotor angle vs G1 max .. -> IN STEP / POLE SLIP; CE vs Iberia +180 deg at r ..`. **Both must hold:** Catalonia in
  step and a CE slip (a lever that stops the CE slip is not the report). Keys are in the docstring (`--help` / file header).
  Main ones: tvc (turbine off at r), g3e (G3 EMF as G2), eavr, pa / lcat (load law), bfrz / bfrac / bshift / bspread (move or
  shrink the r 80.09 burst), rshift (named relays at report times), aracs / csval / ccs / catfr / cew (lines), frsplit / vic
  (topology), hvdc / hvq, plu / opc (turbine valves), uvt (RES under-voltage trip).
  Example (np record, turbine off at r 80.3 → in step):
  ```
  python iberia_eq\pscad\fullnet_swing.py v18g2c_npc --quiet --var t803:tvc=80.3
  ```
  **S34 sec 4 (2026-12-09): defaults xd 0.25, RES as P / Q control (resp 1, rescap 2), tripped pumps out (poff 0.02), recorded
  Morocco terminal voltage (vtx 1), damper torque D 3; `legacy=1` restores the old model.** Bus-voltage error vs the record
  2-4 kV (r 79.6-80.5) and 5-17 kV (80.5-81.4) on all six validation records, 9 / 9 verdicts (logs_s34/fns_validate_scores_n3.txt).
  New CE keys hw / he / xew / cegov / cedl / cetg (start the window at r 76.5 for CE levers). Diagnostics: pine3 / pinma / pince /
  pinpump, net_check.py (static, every bus and machine), fns_diag.py, pump_state.py.
  (S34 sec 2 history: xd 0.25 and resp were the first fix.)
  **S34 sec 7: `cl=1` closes the protection loops** (pump UF stages, LFDD ES / PT, Morocco tie, France ties by the DRS two-beat counter)
  on the replay's own bus-frequency meters and prints model / record event times. Use a window from r 76.5 (then loss 3, record-mean
  start offsets, is the default): on c4t it reproduces PSCAD's events to ~0.1 s (Morocco 80.55 / 80.65, DRS 80.55-82.00 / 80.63-82.13,
  f < 49 81.14 / 81.25). New event keys: ptdg / ccl (report losses not in the model), emuv / emof (embedded interface trips).
  Figure: fns_fig.py dumps/<tag>_<variant>.npz.
  The old model (xd 0.6, RES constant current) predicted a pole slip on every PSCAD record where Catalonia stays in step
  (v18g2c_tv803c, v26c4tc, v26c4sc, v26r6c). The new defaults give 9 / 9 correct verdicts (`bash iberia_eq/pscad/fns_validate.sh
  "" new`) and bus-voltage errors of 10-20 kV to r 81.4. Several variants go after ONE `--var` (`--var "a:k=v" "b:k=v"`; a second
  `--var` replaces the first). Limits: after r 80.3 the replayed Iberian frequency runs 0.25-0.45 s ahead of PSCAD on c4t, so
  read timing effects as variant - base deltas. Scores: `FULLNET_DUMP=dumps/<tag> python ... ; python fns_score.py dumps/<tag>`
  (vs the record) and `python fns_report.py dumps/<tag>` (vs the report: f crossings, CE f, export crossing / peak).
  New keys: hce (CE inertia scale), cerep (CE speed pulled to the report's Fig 1-10 f_CE, diagnostic).
- Slip-phase analysis (S34 sec 2): `slip_profile.py <run>` (bus voltages vs Fig 4-90 / 1-10), `load_drop.py <run>` (load change per
  bus by the built law), `ce_freq.py <run>` (CE frequency vs Fig 1-10, slip rate), `ce_fit.py --run <run>` (CE stiffness implied by
  the report vs the model), `slip_budget_fig.py <run>` (figure).
- **`fullnet_dyn.py <run> [--spec <spec> --name <variant> --cmp <PSCAD run>] [--events] [--vtrace]`**: delta-mode model with
  governors, UFLS / pumps / Morocco, and RES stage relays modelled. It reproduces its own record exactly, but it **cannot predict
  a changed RES cascade** (§121): stage timers reset on millisecond swings at each trip. Use PSCAD for cascade changes.
- **`relay_report_thr.py <run>`**: named-relay thresholds that make each relay trip at its Table 3-3 time. Prints
  `rvt=Sbase:pu,..` for make_stagec.

### PSCAD runs (needs PSCAD 5.1 + licence + `mhi.pscad`; owner's machine or a local install)
- Layout expected: `C:\PSCAD_work\<case>\v2.pscx` and `C:\PSCAD_work\v2_runs\<tag>\` (records, snapshots). Build and run only
  under a path without non-ASCII characters (AGENTS.md §2).
- **Set up from this repository:** copy `data/pscad_work/v18g2/v2.pscx` to `C:\PSCAD_work\v18g2\` and
  `data/pscad_work/v2_runs/v18g2b/v18g2b.snp` to `C:\PSCAD_work\v2_runs\v18g2b\`.
  `make_stagec.py --base v18g2` copies the case per variant, sets values, restarts from the snapshot and runs r 76 → 84.5
  (`stage_variant.py` → `run_v2.py`).
- **Stage-C variant batch:** a spec file, one line per variant: `name | key=value ...`. Keys are in the make_stagec header:
  agg1/agg2/agg3 (aggregate stages), t2z (per-zone stage-2 delay), kiq/kdrp/kgov/pss (unit gains on P0 lists), trip (turbine
  trip), rvt (named-relay thresholds), gra, nuc, krt.
  ```
  python iberia_eq\pscad\make_stagec.py --base v18g2 --pre-from v18 --cpus 0,1 --spec iberia_eq\pscad\stagec_v18g2_tv.txt --dry
  python iberia_eq\pscad\queue_runner.py iberia_eq\pscad\jobs_s118.txt --slots 2 --cpus 0,1
  ```
  `--dry` runs `snap_gate.py`. It refuses any value the r 76 snapshot freezes (pi-section R/L, machine data, exciter KA, *Begin
  parameters*). Those need a new cold chain (`build_rt.py`, ~5 h; see RUNLOG §104 and §116 for full command lines).
- **Hard rules:** at most 7 concurrent PSCAD runs on the owner's machine (the 8th fails with "t = None"); ≥ 15 GB free disk;
  pre-flight before every run (RUNLOG §113): snap_gate pass, the lever on the active path, the hypothesis and a predicted
  result written in RUNLOG first (offline with fullnet_swing where possible).
- Export new runs for others: `export_records.py --runs <run> --builds <work>`, then commit `data/records`,
  `data/pscad_work` and the `build_<run>.*` logs.

## 4. Known traps (each cost hours)
- A stage-C variant only changes LIVE values. Network branch data and machine data are frozen in the snapshot (§112–113).
- Unit identity: PSCAD renumbers instances per build. Map them by `v2.map` order = `Main.f` CALL order (slip_centre_op
  `map_calls`, `RESMAP_CALLS`), never by index or by voltage matching (§118: VD matching swapped plants).
- RES reactive power: plants *absorb* (Kpf −0.15). Q = −(VQ·ID − VD·IQ) on Sbase (§118).
- PMU phasors (`pmu.py`) are stamped at the window end (30 ms lag); `slip_centre_op.centre_phasors()` recentres them.
- Bus PMU frequency is meaningless at a bus near the slip centre. Judge Catalonia by machine speeds / rotor angles
  (`slip_check.py`).
- The RMS twin (`iberia_eq/rms`) is not valid after the loss of synchronism (r > 79.6) (§102, §116).

## Changing a relay delay at a restart

A timer that is already running in a snapshot keeps its old delay (RUNLOG sec 476). Change a delay only in a snapshot taken before that timer starts.
