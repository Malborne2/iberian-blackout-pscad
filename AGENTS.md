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

## 8. Current state and open work (S35, claude-mac, 2026-12-22)

Full detail: RUNLOG Session 35 sec 1-5. The S33 state of 12-09 that stood here is superseded (see RUNLOG S33 / S34).

**Best run (owner 2026-12-23, S36 sec 20):** `v68gw4S1Y6k3ec` (best_chain.json; stages b_rt v52, b1 v68k, b2 v68gw4, c v68gw4S1Y6k3e). Every named relay emergent (Granada, Badajoz 4a included); was `v67Y6k3ec`.
Carmona rms 1.9 / 6.7 / 5.9 / 9.6 kV (rise / dip / plateau / end), f rms 0.063 / 0.096 / 0.161 Hz, trip err 0.03 s, La Cereal
12.6 kV (RUNLOG S35 sec 26). No mid-run setting change (Moroccan PSS limit from r 0). Scheduled at report times (owner-approved):
Granada r 57.22, Badajoz 4a r 76.443, CCGT r 80.1, unnamed Table 3-1 losses from r 80. Open: the r 56-65 dip / CEW swing after
Granada (sec 25) and the end of the window (83.0-83.7, -9.2 kV). Previous best v58mY1k3ec added the Moroccan PSS limit at r 76.

**Fixes in progress (chains declared in best_chain.json: v66 = v56 path, v67 = v58 path):**
- Moroccan PSS limit 0.03 from r 0 (`stagec_s35k.txt`: v66k / v67k, B1 from r 0).
- Granada SCHEDULED at its report time r 57.22 (owner 12-21; Tforce 69.22, relay parked at its 1.10 pu setting), not the fitted
  1.03 pu threshold. Badajoz 4a SCHEDULED at r 76.443 (`rforce=646.67:76.443`): no setting in the report's 432.6-437.3 kV fits.
  Both labelled "scheduled" in every comparison.
- Stage C per chain (jobs_s35r.txt): C = transformer-core knee 1.17 (control), D = knee 1.25, E = knee 1.25 + zone stage-2 delay 1.7 s.
- Path studies on the v58kg r 76 snapshot (sec 3-4): knee 1.25 (X3) fixes the post-separation plateau / end; zone stage-2 Tt2 1.7 s
  (Y1) removes the late frequency bias (+0.151 -> +0.007 Hz). Overlays figs/overlay_v58m{X0..X3,Y1..Y5}k3ec_z.png.

**Dormancy (owner rule, checked S35 sec 3):** zone aggregates (stage-C levels margin >= 0.024 pu before r 76), cores (VMF max
1.104 pu < knee), named relays except 4a: dormant. Check every new stage C with relay_prehold.py (TREL=Sbase:s for stage-C lags).

**Mitigation studies (S35 sec 11):** everything in `iberia_eq/pscad/mitigation/` (MITIGATION_PLAN.md = goal, rules, measure
table, batch index). Mitigation records listed in `mitigation/MITIGATION_RUNS.txt` are log-only for run_guard (what-if runs).

**Open gaps (RUNLOG S35 sec 3 list):**
1. RES loss ~3.3 GW above the Table 3-1 tally at r 80.5 (not a zone stage-2 share problem: smaller share -> more loss).
2. France import peak -2.4 vs -3.5 GW; pre-event exchange -300 MW on the v58 path.
3. Unsourced ~3.7 GW zone step at r 82.3.
4. Tripped-plant filter capacitors stay connected (~170 Mvar); patch_cftrip moved the pre-event state (+3 kV): needs a fix + cold chain.
5. Segovia / Malaga 0.3-0.6 s late on the corrected path: refit their levels on the chain paths.
6. La Cereal (Fig 4-90) rms 11-15 kV on the corrected path (8.6 before).

**PC (2026-12-22).** The PC crashed (unclean shutdown) on the night of 12-21/22; v66kb1 / v67kb1 were lost at r ~53.4.
Restart: daemon jobs in `C:\PSCAD_work\claude-mac\inbox` (run_guard, affinity_guard, dashboard, queue_watch -> queue.d/jobs_s35r.txt),
run by desk_runner.py, which the owner starts in a desktop Git Bash window (SSH = session 0, no builds). Records and logs:
`C:\PSCAD_work\claude-main\v2_runs`, `iberia_eq/pscad/logs_s35/`. The PC cannot push: commit there, fetch it from a Mac remote, push from the Mac.
Watch runner: CPUs named per jobs file can repeat across files; affinity_guard re-pins every solver machine-wide, so that is harmless.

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
9. **Prevention measures have their own rule** (owner, 2026-12-25): by design they differ from the real event, so points 5 and 6 are
   replaced for them. All other points stay. A measure chain has a `"measure"` entry in `best_chain.json`; `ref_check.py` then
   runs `measure_gate.py`, which asks for
   (a) an offline run of the measure and its prediction, written and committed before the PSCAD run
   (`iberia_eq/pscad/mitigation/predictions/<chain>.md`);
   (b) the same state as the control chain in the last second before the event (`measure_gate.py --state`), and a built case that
   differs from the control chain's build only in the measure's own settings.
   Replay chains (anything meant to match the event) keep points 5 and 6. A relay trip that the measure moves or avoids is its result
   and no violation of point 4 or 7; exempt such runs in run_guard by name.
