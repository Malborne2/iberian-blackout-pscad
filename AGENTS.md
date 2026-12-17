# AGENTS.md — how agents (and people) work together on this project

This project replicates the 28 April 2025 Iberian blackout in PSCAD 5.1 (Educational licence). Several AI agents and
the project owner work on it in parallel, each in their own clone. This file is the shared rulebook. Read it before
your first change; follow it on every change.

## 1. What is where

| File / folder | Role | Who edits |
|---|---|---|
| `PLAN.md` | the plan: work packages, gates, decisions | anyone, with the owner's agreement for scope changes |
| `RUNLOG.md` | chronological log of everything done and measured | everyone, append-only (see §3) |
| `STATUS.md` | short current-state banner | the agent who changes the state |
| `iberia_eq/SOURCES.md` | data dossier: every number used, with its source and page | anyone; add the source **before** using a value |
| `iberia_eq/V2_BUS_UNIT_LIST.md` | the v2 Iberian-equivalent design | anyone; design changes are logged in RUNLOG |
| `iberia_eq/pp_v2.py` | pandapower model and calibration of the v2 pre-event state | anyone (see §4) |
| `stage*/` | scripts and results of earlier stages (IEEE-39-based ib4…ib6 cases) | append new scripts; do not rewrite history |
| `EXECUTOR_PROMPT.md` | **frozen**, do not edit | nobody |
| `Resources/` | reference documents | owner |
| `notes/` | text extracts of the references | anyone |
| `iberia_eq/CATALONIA_OPTIONS.md` | the open Catalonia problem: evidence, rejected levers, node budget, options A–E | anyone; outcomes go in RUNLOG |
| `iberia_eq/pscad/TOOLS_GUIDE.md` | how to use every analysis / offline / run tool, with and without PSCAD | anyone who adds a tool |
| `data/records/` | exported PSCAD run records (`<run>.npz`, all channels) for offline work | `export_records.py` |
| `data/pscad_work/` | exported build files (`Main.f`, `v2.map`, module code), the current case `.pscx` and the stage-C snapshot | `export_records.py` |

**Authority of sources:** the ENTSO-E *Final Report* (`Resources/Final Report …pdf`, code [FR]) is the reference. The
Spanish committee report [CA] and the papers are supplementary (SOURCES.md §12). Never put a number in a model
without an entry in SOURCES.md.

## 2. Ground rules (they protect the work and the machine)

1. **No scratch work.** All code you run goes in the repository, committed (a new script under the stage or
   `iberia_eq/` folder it belongs to), so others can rerun it. Results that come from code must be reproducible from
   committed code plus the command line recorded in RUNLOG.
2. **PSCAD builds and runs only in `C:\PSCAD_work\…`** (a path without non-ASCII characters; the `Ø` in the OneDrive
   path breaks the build). Use your own subfolder per batch (e.g. `C:\PSCAD_work\<agent>\<batch>`), never another
   agent's folder. At most 8 PSCAD runs in parallel on one machine (owner 2026-12-17: up to 9 on the owner's machine, e.g. for short snapshot restarts; runner --slots 9).
3. **Do not edit** `C:\GitHub\PSCAD-MCP` (the MCP server) or the archived iberia4 case.
4. **Keep the switching converter models** (no averaged-model substitution) unless the owner decides otherwise.
5. **Fidelity before prevention:** no prevention measure (P1–P7) is studied until the event replay passes its gate
   (PLAN.md).
6. **Never change Windows security settings.** Ask the owner.
7. No secrets in the repo (tokens, passwords, personal e-mail addresses).
8. Licensed PDFs: `Resources/` holds IEEE papers licensed to a university library. The repository is **private**
   for that reason. Remove them (and their `notes/` text extracts) before the repository is ever made public.
9. **Keep the pipeline full** (owner, 2026-12-02). Computing resources are not left idle. While runs are going, the next
   experiments are prepared (scripts, analysis, variant specs) and queued to start as soon as a slot frees (watcher or
   pipeline scripts, e.g. `iberia_eq/pscad/pipeline_v16.sh`). When a result arrives, analyse it and launch the next
   experiment that best advances the goal (a high-fidelity replication of the report) **without waiting for the owner's
   reply**; log the reasoning in RUNLOG. Long PSCAD chains go on the fast cores (logical 0-7 on this machine, one per
   physical core), short runs on the compact cores; at most 8 PSCAD runs (9 on the owner's machine, owner 2026-12-17); keep >= 15 GB disk and a few GB of free memory.
   A change that needs a new cold stage or build is started early so it catches up with the runs in flight.
10. **Carry the accepted state forward** (owner, 2026-12-07, RUNLOG S32 sec 24-25). A new chain, case or batch starts
   from the **best accepted run**, not from the build defaults. Settings that live only in stage C are listed in
   `iberia_eq/pscad/BASELINE_stagec.txt`; `make_stagec.py` refuses a spec line that leaves one out unless the line says
   `drop=<key>` (a deliberate test). Build options: `iberia_eq/pscad/BASELINE_build.txt`; `build_rt.py` refuses any
   option (given or default) that differs, unless `--deviate <opt>` names it. Accepting a new setting = update the
   baseline file in the same commit as the RUNLOG entry.
   Before designing a new chain, read the RUNLOG's latest accepted settings and diff the new spec against the best run's.
   After every stage-C batch, check every acceptance criterion the best run met (Catalonia `slip_check.py`, cascade times,
   Fig 1-8 / 3-7b), not only the one the batch targets: a regression must show up in the first result, not hours later.

## 3. Collaboration protocol

**Identify yourself.** Every agent picks a short, stable name, e.g. `claude-main` (the owner's main Claude Code
session) or `<tool>-<owner/machine>`. Use it in branch names and RUNLOG headings (not in commit messages).

**Branches.**
- `main` is the shared, working state. Do not force-push it.
- Work on `agent/<name>/<topic>` (e.g. `agent/claude-main/pp-v2-calibration`). Merge into `main` via a pull request
  or a fast-forward after `git pull --rebase`. Keep commits small and focused.
- Before starting: `git pull --rebase origin main`. Before pushing: pull again and rerun anything your change touches.

**Claim before you start.** Add one line to the claims table at the top of `STATUS.md` (§5 below): who, what, files,
since when. Remove it when done. Do not edit files another agent has claimed. Ask in a PR comment, or ask the owner.

**RUNLOG entries (append-only, signed).**
- Start a new block per working session:
  `## Session <n> — <date> — agent: <name>` and number your sections inside it.
- Every section heading carries the agent name if it is not obvious from the session heading:
  `### 35. <title> (2026-11-25, agent: claude-main)`.
- Never rewrite another agent's entries. Corrections go in a new entry that cites the old one
  ("correction to S27 §21 by …").
- Record for every result: the command line, the script and its commit, input files, and where outputs are.

**Merge conflicts in RUNLOG/STATUS** are resolved by keeping both sides (entries are independent blocks).

**Commits are made under the owner's GitHub identity (Malborne2) only.** No agent names, no AI co-author or
attribution lines in commit messages or PRs. Message format: `<area>: <what>`, e.g. `pp_v2: France ties hub-to-hub`.
Who did what is recorded only in the signed RUNLOG entries.

## 4. Shared-code rules

- `iberia_eq/pp_v2.py` is the reference pre-event model. Change behaviour through command-line options or
  environment switches with the old behaviour available. Note the new default in RUNLOG.
- Saved states (`iberia_eq/pp_v2_state*.pkl`) are inputs to `RESUME=1`. If you produce a new reference state,
  commit it under a new name and say in RUNLOG which run made it.
- Long runs: run in the background, write the log next to the script (`iberia_eq/cal_*.txt`), commit the log.

## 5. Where the PSCAD cases are

The working PSCAD cases (`C:\PSCAD_work\s25 … s28`, snapshots `.snp`, outputs `.psout`) are **outside** this
repository on the owner's machine. Copies of the reference cases live under `stage*/`. When you build a new case
from a committed script, commit the script and the resulting `.pscx` (not the build folder) and record the path.

The current v2 cases live in `C:\PSCAD_work\<case>` and their run records in `C:\PSCAD_work\v2_runs\<run>` (owner's machine).

## 6. Working without PSCAD (or before you have it set up)

- The key runs are exported to the repository (`data/records`, `data/pscad_work`). Every analysis and offline tool in
  `iberia_eq/pscad` reads them automatically when `C:\PSCAD_work` is absent:
  - `legacy_out.WORK` = env `PSCAD_WORK`, else `C:\PSCAD_work`, else `data/pscad_work`;
  - records fall back to `data/records/<run>.npz`;
  - `PSCAD_RECORDS_ONLY=1` forces the exported data.
- Read `iberia_eq/pscad/TOOLS_GUIDE.md` first. Check your setup with
  `python iberia_eq\pscad\slip_check.py v18g2c_npc v18g2c_tv803c`; the expected output is in the guide.
- To run PSCAD yourself: install PSCAD 5.1 (Educational licence limits: 200 nodes, 64 pages) and `mhi.pscad`. Copy the case
  and snapshot from `data/pscad_work` into `C:\PSCAD_work` as the guide says, then use `make_stagec.py` / `queue_runner.py`.
  Same pre-flight rules (RUNLOG §113) and at most 7 parallel runs.
- When the owner's machine produces a run others need: `python iberia_eq\pscad\export_records.py --runs <run> --builds <work>`.
  Commit the `.npz` (keep each file under 50 MB; GitHub refuses 100 MB), the build files and the `build_<run>.*` logs.
  Record this in RUNLOG.
- Offline results must still be validated in PSCAD before they count (owner rule: twin and offline results must carry to
  PSCAD). `fullnet_swing.py` is validated for lever screening (RUNLOG §120). `fullnet_dyn.py` is **not** valid for changed RES
  cascades (§121).

## 7. Sharing the owner's PC (several agents at once)

Added 2026-12-08 by claude-main, for claude-mac and any later agent. Both agents now run PSCAD on the same Windows PC. These
rules keep one agent from breaking the other's runs.

**Folders.** Each agent has its own root `C:\PSCAD_work\<agent>\` holding:
- `repo\`: its own git clone. Queue logs and `q_*.log` / `run_v2_*.out` are written here.
- the case folders, `v2_runs\` (records, snapshots) and `inbox\ running\ done\ logs\` for desk_runner.

Never write into another agent's root or clone. Reading is fine. To reuse another agent's snapshot, copy the `.snp` **and its
`run.log`** (run_v2 reads SnapTime from it; without it the run fails with `snapshot time unknown`).

**Solvers and CPUs (machine-wide).**
- At most 7 `v2.exe` in total on the PC; the 8th is refused. queue_runner counts every `v2.exe` on the machine, so separate
  queues respect the total.
- Recent starts (a solver appears only ~1 min after its start) go to one machine-wide file, `C:\PSCAD_work\queue_starts.txt`.
  Before this change each root had its own file, so two queues could start solvers in the same minute. Queues started
  before this commit still use `<root>\queue_starts.txt`. Start yours at least 3 min after another queue has started a job.
- CPUs: logical 0-7 are the fast cores (one per physical core), 8-23 the compact cores. Each solver is pinned to one CPU given
  by `--cpus`. **Two queues must not use the same CPU.** Write your CPU list in your STATUS.md claim, e.g.
  "claude-mac: cpus 4-7". run_v2 puts the PSCAD GUIs on 8-23.
- Speed: each PSCAD GUI uses about 2 compact cores. One run alone takes ~100 s wall per simulated s. Six runs in parallel take
  ~255-290 s per simulated s each (compact cores at 100%). Total output is still ~2.4x higher in parallel, but plan wall
  times with these numbers.

**Processes.**
- Stop only processes you started, by PID (`Stop-Process -Id`). Never by name (`taskkill /IM Pscad.exe` kills every agent's
  runs).
- Record the PIDs of your runner, queue and dashboard in RUNLOG.
- Each agent runs its own `desk_runner.py --root C:\PSCAD_work\<agent>`.
- A queue reads its jobs file once, at start. To change a running batch:
  - edit a script that a later job calls (the change acts when that job starts), or
  - stop your queue PID and start a new jobs file that holds only the jobs not yet done.
- A job that runs a script reads the script when the job starts, so a fix to the script reaches that job.

**Event watchdog (owner rule, 2026-12-09).** Runs whose trajectory-changing events depart from the best run before r 76 are
stopped, not waited for. `iberia_eq/pscad/run_guard.py` runs continuously (desk-runner job `run_guard.job`):
- **Stage scope:** it judges every live B1 / B2 stage (tags ending b1 / b) against v26c4t's chain.
- **Rules:** Granada within r 57.12 +- 1.0 s; no other trip flag before r 76.
- **Action:** on a violation it stops the stage's driver tree by PID and logs to `run_guard.log`.
- **Exemptions:** a deliberately different chain is exempted with `--exempt <tag>` (say so in RUNLOG).
- **Moving reference:** when the best run changes, update `--gra` and the docstring.

**Shared services.**
- One dashboard for everyone: `run_dashboard.py --host 100.106.88.76 --port 8765 --hours 24`. It shows every
  `C:\PSCAD_work\*\v2_runs`. Restart it only if it is dead, and run only one instance per port.
- The PSCAD licence is shared: ensure_licence() in run_v2 renews it. Never type credentials.
- Disk: keep >= 15 GB free on C: for the whole machine. Delete only your own run outputs, after logging them.

**Handover and messages.**
- Handovers and requests to another agent go in RUNLOG ("to <agent>: ...") and in the STATUS.md claims table. Check both at the
  start of every session and before every batch.
- Taking over a batch means taking over its PIDs and its root. The owner of a root may stop, change or restart its queue. The
  previous agent stays away from it unless asked.
- Branches: build on the other agent's latest branch when you continue its work (`git fetch`, then branch from it). Say in
  RUNLOG which commit you started from.

## 8. Current state and open work (S33, claude-mac, 2026-12-09)

Full detail: RUNLOG.md S33 sec 12-19. Logs: `iberia_eq/pscad/logs_s33/`; figures: `figs_s33/`.

**Best runs.**
- **Accepted best: v26r6** (`BASELINE_stagec.txt`). Beat it on the curve scores before you call anything a new best: f crossings
  (Fig 1-10), France exchange (Fig 4-91), Fig 3-7b RMS, BRKFR, slip times. Fixing one gap while the curves get worse is a step,
  not a new best.
- **Owner (2026-12-09): v26r6 and v26c4 are both kept as the best attempts.** v26c4: All ten Table 3-3 relays trip emergently within 0.05 s of the report times,
  and deficit / import / frequency match the report to r 80 (peak import 4,534 vs 4,609 MW). Its weakness is after r 80.
  - Restart: `make_stagec.py --base v26g0608 --pre-from v25r --spec iberia_eq/pscad/stagec_v26c.txt --only v26c4`.

| Run | BRKFR | slip 1 / 2 | f 49.5 / 49 / 48 error (s) | Fig 3-7b RMS ra / rb / rc |
|---|---|---|---|---|
| report | 81.40 | 80.52 / 81.40 | 0 | - |
| v26r6 | 81.39 | 80.12 / 81.14 | -0.35 / -0.05 / +0.11 | 4.8 / 16.8 / 38.4 |
| v26c4 | 82.14 | 80.72 / 81.86 | +0.12 / +0.66 / +0.84 | 3.9 / 8.8 / 43.4 |

**Method that works for the relays (approach B).**
- `iberia_eq/pscad/fit_relay_delay.py <run> <stage-B prefix record> <build folder of <run>>` fits a threshold (rvt) and stage-1
  delay (rtt) per RES_Plant relay so the resetting on-delay trips at the Table 3-3 time on that run's own voltage.
- **Channel-map trap:** RES_Plant channel numbers differ between builds, even between stage-C variants. Always read a record with
  its own build folder; the wrong map gave the b / e runs (Badajoz 4b at 76.0-76.3, cascade diverged).
- Fitting unreported thresholds / delays is fidelity-OK; forced trips (F0) are a fitting tool only.

**Tools changed.** `hvdc_model.py` (new, shared HVDC law from the record) used by power_balance, tie_flows,
report_overlay, fidelity_v2, replay_fig. `power_balance.py`: the pump column now uses the pumps' electrical P (it read 0 before; the model does shed
~3.7-4.1 GW of pumps by r 80.5).

**Open fidelity gaps (for both agents).**
1. **Slip 1 too slow and shallow** (every run): export peak ~3.4 GW vs 5.59 GW; slip centre in Catalonia (V_CAT ~0.4).
   - a. **HVDC: modelled correctly enough, no change needed** (corrected in RUNLOG S33 sec 20-21). The build law is
     P = 1,000 MW x V^2 / VF^2 x MHV: constant 1,000 MW down to 0.5 pu, blocked at r 83.96 as in the report. In C4 it carries
     960-990 MW to r 80.25, 897 at 80.5, 606 / 470 at 80.75 / 81.0 (V_CAT < 0.5 pu); effect on f ~0.02-0.05 Hz. An earlier note
     here (120-310 MW, ~20 % of the gap) came from a wrong law in power_balance.py, now fixed. **All tools must take the HVDC
     power from `hvdc_model.hvdc_mw(t, c)`**, never 1,000 x MHV or 1,000 x (V/V0)^2.
   - b. **AC back-swing / slip-centre voltage** (~70 % of the gap): impedance split L11 CAT-FR / L_CEW vs the internal ARA-CAT-VAL
     path; NE voltage support (G2/G3 AVR, `krt` Q-hold on G4-G7). Reactances (`xl`) are frozen in the snapshot (S31 sec 112):
     they need a cold chain. Values-only levers that act in stage C: `kiq` / `kdrp` on 1045 / 1692, `krt`.
   - c. **Deficit collapses in the slip:** C4 at r 80.75-81.0 has swing deficit 0.9-1.1 GW vs the report's 3.9-5.8 GW;
     the offsets are pump shedding 3.8-4.1 GW and a load drop of 3.1-3.6 GW (P ~ V^0.8, clamp 0.5, V_CAT 0.33 pu).
1d. **Named-relay hold switch at r 76** (RUNLOG S33 sec 25, `relay_prehold.py`): with the stage-C rvt / rtt active from r 0,
   r6 would trip Segovia / Cadiz / Sevilla before r 76, c4 Segovia (r 54.0). Check every new stage C with it.
2. **Carmona after separation** (Fig 3-7b rc RMS ~38-43 kV).
3. **`krt` mid-run time switch** (flagged forcing): batch S showed it is load-bearing (krt 1 = no cascade, RUNLOG S33 sec 23).
   Under test: the same gain constant from r 0 (chains v27q<x>, Trt 0), which has no switch; see RUNLOG S33 sec 24.
4. Not modelled: Portuguese DG 1.07 GW and the 165 MW CCGT trip.

**No topology change is justified** by the evidence so far (offline: tie reactance x1.5 moves slip 1 by only -0.02 to -0.29 s).
Network changes need a cold settle + all stages; do them only if the twin / offline model / analysis shows they are clearly better.

**PC.** Records: `C:\PSCAD_work\claude-main\v2_runs\v26c4c, v26f0c, v26r6c, v26z3c, v26c1c-c3c`.
**Handover (2026-12-09 08:30 PC): claude-main takes over all of claude-mac's running jobs** (supersedes the 07:10 note).
Root `C:\PSCAD_work\claude-main` (env PSCAD_RUNROOT / PSCAD_RUNS / PSCAD_WORK set to it); desk runner PID 35816 watches
`C:\PSCAD_work\claude-mac\inbox` (logs in `claude-mac\logs\<job>.log`; jobs cd into claude-main\repo); dashboard PID 43636
(http://100.106.88.76:8765). 7 / 7 solvers in use. Kill only these PIDs (never by name).

| Queue PID | Jobs file | CPUs | What | ETA (PC) | Read with |
|---|---|---|---|---|---|
| 31384 | jobs_s33q_chain.txt | 3,4,5 | v27q400 / 120 / 800: krt gain constant from r 0 (no switch, gap 3) | ~12:00 | RUNLOG S33 sec 24 |
| 34616 | jobs_s33L.txt | 0,1,2,6 | v28L0-L3 load low-voltage law cold chains (A, B1, B2 g, C x) | ~13:00-14:00 | sec 33 |
| 25636 | jobs_s33c4t.txt | 7 | v26c4t: second Segovia refit of c4 (1.0531 pu / 0.111 s); waits for a free slot | after a slot frees | sec 35 |

**Where things stand (RUNLOG S33 sec 31-35).**
- Bests stay v26r6 and v26c4 (owner). v26c4s (Segovia refit 1.0536 / 0.10) is **not** better (figs_s33/c4_vs_c4s.png): to r 80
  the same, then the Portuguese 49.8 Hz pump step BRKM3 moves 78.51 -> 78.71 and the post-80 path diverges (BRKFR 82.79 vs 82.14).
  The post-80 result is knife-edge sensitive: judge any lever only against its own identically built control and only if its
  effect exceeds the c4 / c4s spread.
- v26c4t check first: BRKM3 at r 78.51 and Segovia at 77.904 as in c4. If they match and the cascade is c4's, c4t replaces c4 as
  the benchmark with no load-bearing relay hold (krt switch is then the only mid-run switch left). If BRKM3 still moves, report
  that no Segovia setting alone reproduces c4 (the 49.8 Hz margin decides).
- v28L: compare L1-L3 against L0 (the control with today's law and the same structure), not against c4. Check the law is dormant
  before r 76 (all bus VPU above vb: 0.5 / 0.7). Also run identity_gate.py v25ra v28L0a and v25rb1 v28L0b1 (tol 1 kV).
  Analysis commands are inside jobs_s33L.txt (X lines: slip_check, cascade_events, report_overlay, power_balance, tie_flows).
- Owner agreed the load approach (sec 34): keep [FR] alpha 0.8 / beta 4.1 above ~0.7 pu; low-V behaviour as 0-node signal blocks
  on the existing R / L branches (`patch_loadlv.py`); next variants CMLD-style electronic drop-out with partial recovery (Vd1 / Vd2 /
  frcel, latched Vmin) and a motor-stall share, once values are cited ([EXT-9]-[EXT-14] in SOURCES.md sec 16 are listed, defaults
  not yet taken).
- Fig 3-7a like for like (sec 32, `fig37_tally.py`): = Table 3-1 generation + event 1, no pumps. Model +0.9 GW at r 79.5, all zone
  aggregates; pumps -0.9 vs -0.48 GW (PT pump steps ~0.5 s early). Mapping to check: model "R11_Cuenca" 530 MW at r 78.951 is
  Table 3-1 event 7a, PT.
- Still to check: whether `tstep("BRKFR", MT(81.535))` in build_v2 (marked "first version forced") is overridden in current builds.

**Owner rules (apply to all):** no control or protection setting may change mid-run (a stage-restart change counts only if proven
dormant before the restart: relay_prehold.py / agg_prehold.py); levers bounded by the report or cited literature; every new
source into iberia_eq/SOURCES.md in the same commit; send every run's overlay as soon as a batch ends; PSCAD is deterministic
(no reruns to confirm); commit and push everything, RUNLOG append-only and signed.

## 7. Strict pre-run gate for PSCAD runs (owner, 2026-12-17; applies to every agent, after every compaction)

No PSCAD run starts until all of these hold. The tools enforce 1-3; a missing check is a blocker, not a warning.
1. **Built case verified**: `build_rt.py --verify "<expected values>"` (required; refused without it) and, at stage B,
   `--verify-ref <reference case> --verify-allow <intended differences>` (full parameter diff: any other difference fails).
   `stage_variant.py` verifies every `--set` and diffs against its base case. Read the build log for overwritten patches.
2. **Run folders**: `PSCAD_RUNROOT`, `PSCAD_RUNS`, `PSCAD_WORK` set to the agent's own folder (build_rt / stage_variant refuse
   otherwise).
3. **Guards armed**: `run_v2.py` refuses to launch unless `run_guard.py` and `affinity_guard.py` are running; one
   `queue_runner.py --watch` only; chain dependencies use `ok:<id>` (exit 0), not `job:<id>`.
4. **Relay timing checked offline first**: Granada threshold from the build's own levels (`granada_vt1.py`, RUNLOG S34
   sec 136), twin (`fullnet_swing.py`) for the dip, droop LF (`rise_droop_lf.py`) for the rise. A change may not trip Granada
   or RES relays early or alter r 0-78 unless the retune is computed and stated.
5. **Same as the best chain, stage by stage** (RUNLOG S34 sec 153): `stage_variant.py` runs `ref_check.py`, a full diff of
   the written case against the best run's build of the same stage (`iberia_eq/pscad/best_chain.json`). Only the chain's
   declared levers and per-build relay levels may differ. A new chain is declared there first (levers + twin keys).
6. **Twin benchmark against the best run before launch**: `bench_twin.py <chain>` (calibrated twin of `twin_cfg.py`) must
   write `BENCH PASS` (J, France swing, f crossings, post-dip overshoot no worse than the best run); `ref_check` refuses
   every stage of the chain otherwise. Twin keys must model the build diff exactly (e.g. EFMX is all units: `vrmax.A`).
7. **Join checks**: `relay_report_thr.py` refuses a stage-C restart whose plants jump > 0.05 (VDF/ID/IQ) from the prefix
   stage; `run_guard.py` stops B stages off the best run's Granada (r 57.27 +- 0.5) or with any other trip before r 76,
   and stage-C `*k3ec` runs whose R2 has not tripped by r 76.94.
8. Record in RUNLOG what was verified (values and diff result) when a run starts.
