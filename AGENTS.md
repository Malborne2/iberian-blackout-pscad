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
   agent's folder. At most 8 PSCAD runs in parallel on one machine.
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
   physical core), short runs on the compact cores; at most 8 PSCAD runs; keep >= 15 GB disk and a few GB of free memory.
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
