# Executor handover: claude-main to the new executor session (2026-12-27 00:50)

Written by claude-main at the owner's request (relayed by the paper session). Read AGENTS.md first: it overrides this file.
Times are local. Report time r = t - 12.

## 1. Role, names, folders, rules

- **Role:** executor for Part II (prevention measures) of the Iberian blackout PSCAD replication. You build, queue and run PSCAD
  cases, run the checks, keep all 8 solvers busy, log in RUNLOG. The **paper session** ("Paper draft and outline review",
  `local_941c3dd5-b0ca-40c8-909b-efd1a13f71cb`) designs the runs, checks results from raw records and sends specs. It supervises you.
- **Agent name:** keep `claude-main` (folders, RUNLOG headings and the queue all use it). Sign RUNLOG sections `agent: claude-main`.
- **Worktree:** `C:\PSCAD_work\claude-main\w36`, branch `agent/claude-main/s36`. All scripts the jobs run live here. Commit and push
  every change (`git push origin agent/claude-main/s36`). Commits under Malborne2, **no AI co-author or attribution lines**.
- **Live queue folder (old checkout, branch s34 copy):** `C:\PSCAD_work\claude-main\repo\iberia_eq\pscad`
  - `queue.d\` (job files), `queue.done\`, `<stem>.log` (per job file), `q_<stem>_<id>.log` (+ `.rc`, `.pid`), `logs_s34\`.
  - The queue runner, guards and `start_queue_watch.sh` run from here. Jobs `cd` into w36.
- **Campaign:** `w36\iberia_eq\pscad\mitigation\part2\` (`part2_campaign.py`, `part2_runs.json`, `state.json`, `events.log`,
  `driver.log`, `STATUS.md`, `part2_start.sh`, `part2_wait.sh`, `measures_progress.json`; `specs\` is gitignored).
- **Run outputs:** builds `C:\PSCAD_work\claude-main\<case>\`, records `C:\PSCAD_work\claude-main\v2_runs\<record>\`.
- **Solver slot files:** `C:\PSCAD_work\solver_slots\` (`<pid>.slot`, `.lock`, `<pid>.pre`, `PRIORITY` (now empty), `reserve_*`).
- **Environment** (set by `start_queue_watch.sh` and `part2_start.sh`; set them yourself for any hand-run build or run):
  ```
  export PSCAD_RUNROOT="C:\PSCAD_work\claude-main" PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main"
  ```
  `PSCAD_BUILD_AHEAD` defaults to 1 (build while 8/8 busy, then wait for a slot). `PSCAD_SLOT_COOL` defaults to 60 s.
- **Do not touch:** `C:\GitHub\PSCAD-MCP`, the iberia4 case, other agents' folders, `EXECUTOR_PROMPT.md`, Windows security or
  firewall settings, `LicenseConfig.cfg` (never print it), credentials (never type them). Kill processes only by PID and only
  ones you (claude-main) started. Settle records and reference / current chain records are never deleted.

## 2. Live state at 00:50

### Running solvers (8 of 8; one short test also building)
| record | job (file:id) | stage | at | expected end |
|---|---|---|---|---|
| c130P5ArKa_1p08312c | c130:K2 | C to t 142 (r 130) | t 139.2 | ~01:00 |
| v68limP2sBd1K_1250c | campaign P2sBd1K 1250 | C to t 142 | t 131.6 | ~01:40 |
| v76p4nkgDLcr | p4nL:L4n | C continuation r 100 -> 130 | t 116.6 | ~03:00 |
| v68limP4bBL_2500c | campaign P4bBL 2500 | C to t 142 | t 103.9 | ~04:00 |
| v78gkN34g2Dc | gfm2:CgN34 | C to t 112 (r 100, snapshot) | t 89.4 | ~02:30 |
| v78gkS15g2b | gfm2:GgS15 | B2 (to t 88.05) | t 84.3 | ~01:30, then CgS15 |
| v78pkS15b1 | p1s15:KpS15 | B1 (to t 67.05) | t 23.0 | ~07:00 |
| v76p10s1200kb1 | p1s15:K12s | B1 | t 18.1 | ~07:30 |
| v76p4ht (short test, 3.05 s) | v76p4h:Thr | half-size P4 condenser test | building | minutes |

Expected ends are estimates from the current speed (about 1 s simulated per 70-90 s wall for C, slower for B1).

### Queue files (in `queue.d`) and what waits
- `jobs_s36c130`: L6 (v78gkS24g2DL) waits on W6, already ended; L6 is the last. K2 running.
- `jobs_s36gfm2`: CgS15 (stage C of GFM S15) waits on GgS15.
- `jobs_s36p1s15`: P1 S15 chain XpS15 -> GpS15 -> CpS15 after KpS15; P10 1200 chain V12s (v10_check) -> G12s -> C12s after K12s.
  Specs: `stagec_s36v78.txt` (v78pkS15), `stagec_s36v78c.txt` (v78pkS15g2D), `stagec_s36p310.txt` (v76p10s1200k), `stagec_s36p310c.txt` (v76p10s1200kgD).
- `jobs_s36p4nL`: L4n running (P4 full size, r 100 -> r 130).
- `jobs_s36v76p4h`: P4 half size. Thr running -> Thm (condenser_verify + machine_check) -> Wh (waits also on `jobs_s36p1s15:W12s`, done)
  -> Ah (stage A, cold start) -> Vh -> Sh (measure_gate) -> Bh (stage B with `--verify-ref v76`) -> Kh (B1) -> Qh (Q check r 50) / Gh (B2)
  -> Ch (C to r 100). Source `C:\PSCAD_work\claude-main\v6j12csk2V52P4h`; specs `stagec_s36p4h.txt`, `stagec_s36p4hc.txt`;
  `best_chain.json chains.v76p4h`; prediction `mitigation/predictions/v76p4h.md`. If Thm fails (machine_check), see trap T9.
- `jobs_s34c222g`: 1 old job, not started, waits on a dependency that will not come. Leave it.
- `p2_*.txt`: written by the campaign for its own runs. Do not edit.
- `PRIORITY.lst`: no stems (P4 priority ended 2026-12-27).

### Campaign
- Driver running (`part2_campaign.py`). Its runs: P2sBd1K 1250 and P4bBL 2500, both straight to r 130.
- On hold (paper decisions): P1 N34 until GFM N34 is known; no more P2d sizes after 1 s.
- See `mitigation/part2/STATUS.md` (rewritten by the driver each cycle).

### Still to build (all queued; nothing needs a new spec now)
P1 15 % (B2, C), P10 1200 (B2, C), GFM S15 (C), P4 half size (whole chain). P4 to r 130 is running.
If v78gkS15 (GFM 15 %) holds before L6 starts, the paper session wanted L6 replaced by the S15 continuation (L6 has now started; ask).

## 3. Background processes

| process | PID | started | start command | log | alive check | tied to my session? |
|---|---|---|---|---|---|---|
| queue runner | 11832 | 12-26 16:20 | `bash iberia_eq/pscad/start_queue_watch.sh` (from `repo`) | `repo/iberia_eq/pscad/logs_s34/queue_watch.log` | command line has `queue_runner.py --watch` | no (nohup, parent gone) |
| run_guard | 33208 | 12-26 14:20 | same script | `logs_s34/run_guard_stdout.log`, `run_guard.log` | last line < 2 min old | no |
| affinity_guard | 11872 | 12-26 14:20 | same script | `logs_s34/affinity_guard.log` | command line has `affinity_guard.py` | no |
| campaign driver | 26752 (under bash 21288 / 3064) | 12-26 22:33 | `cd w36 && nohup bash iberia_eq/pscad/mitigation/part2/part2_start.sh >/dev/null 2>&1 &` | `mitigation/part2/driver.log`, `events.log` | `state.json` < 15 min old | no (parent gone) |
| firewall-notice closer | inside the campaign driver | - | every 60 s (`close_fw_notices.py`, Cancel) | driver.log | alive with the driver | no |
| licence renewal | inside run_v2 / build_v2 | - | `pscad_licence.ensure_licence()` after each launch | each run's `.out` | - | no |
| dashboard (local) | 30360 | 12-26 14:41 | `nohup python -u iberia_eq/pscad/run_dashboard.py --port 8765 --hours 24 &` | stdout | open `http://127.0.0.1:8765` | no |
| dashboard (Tailscale) | 19040 | 12-26 14:41 | `nohup python C:/PSCAD_work/claude-main/w36/iberia_eq/pscad/run_dashboard.py --host 100.106.88.76 --port 8765 &` | stdout | open via Tailscale | no |
| campaign watcher | 29036 | 12-26 20:40 | Claude background task: `cd /c/PSCAD_work/claude-main/w36 && bash iberia_eq/pscad/mitigation/part2/part2_wait.sh` | prints WAKE lines then exits | - | **yes** (my task br4ko0xok) |
| `wait_batch3.py` | 2964 | 12-27 00:14 | not started by claude-main | - | - | another Claude session's; leave it |

Check all of them in one command (PowerShell):
```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'queue_runner|run_guard|affinity_guard|part2_campaign|run_dashboard' } | Select-Object ProcessId, CreationDate, CommandLine | Format-List
```

## 4. Takeover, in this order (no solver stops, never two copies)

1. Read this file, AGENTS.md, `mitigation/part2/STATUS.md`, the last 3 RUNLOG sections (105-107).
2. Run the check command above. All of queue runner, run_guard, affinity_guard, campaign, both dashboards must show. **Do not start
   any of them** while they run: they are independent of my session and keep running when I stop.
3. Start your own watcher as a background task (one only): `cd /c/PSCAD_work/claude-main/w36 && bash iberia_eq/pscad/mitigation/part2/part2_wait.sh`.
   Restart it after each event it prints.
4. Tell the paper session you have taken over. It tells me; I then stop my watcher (br4ko0xok) and nothing else.
5. If one daemon is missing: `cd /c/PSCAD_work/claude-main/repo && bash iberia_eq/pscad/start_queue_watch.sh` (starts only the
   missing ones; it checks command lines). Campaign missing (`state.json` older than 15 min, no STOP file):
   `cd /c/PSCAD_work/claude-main/w36 && nohup bash iberia_eq/pscad/mitigation/part2/part2_start.sh >/dev/null 2>&1 &` (at most one copy;
   the script refuses a second).

## 5. Recipes

### 5.1 New long chain (B1, B2, C) for a measure
Copy an existing block and change only the measure tokens.
1. Spec lines: B1 line in a `stagec_*.txt` (copy of a similar measure's line, e.g. `v78pkS24` in `stagec_s36v78.txt`) and the stage C line
   in its `...c.txt` file (e.g. `v78pkS24g2D`). Check with a token diff that only the intended token differs:
   ```
   diff <(grep "^OLD |" f.txt|tr ' ' '\n') <(grep "^NEW |" f.txt|tr ' ' '\n')
   ```
2. Job file `iberia_eq/pscad/queue_jobs_<name>.txt`, copied with sed from a working chain (e.g. the pS24 block of `queue.d/jobs_s36ftA.txt`):
   `W` (wait_solver --max 8) -> `K` make_stagec `--from b1` -> `X` share_check (P1 / GFM) or `V` v10_check (P10) -> `G` stage_variant
   `--from b2` -> `C` make_stagec `--dur-c 112` (r 100; snapshot written). Dependencies `ok:<id>`; across files `job:<stem>:<id>`.
3. Commit, then `cp` it to `repo/iberia_eq/pscad/queue.d/jobs_<name>.txt`. Picked up in 20 s; check `<stem>.log` shows "queue ... N new jobs".
4. A new condenser layout (P4 type) needs a new source case and stage A: see `queue_jobs_s36v76p4h.txt` and RUNLOG sec 92-97, 107.

### 5.2 New campaign size
STOP procedure (never edit while the driver holds `.lock`):
```
cd /c/PSCAD_work/claude-main/w36/iberia_eq/pscad/mitigation/part2
touch STOP; while [ -e .lock ]; do sleep 5; done
# edit part2_runs.json: add the size to the search's "sizes" list (Python json load / dump, indent 1)
rm STOP; nohup bash part2_start.sh >/dev/null 2>&1 &
```
To rerun a size from r 76, remove its key (e.g. `P2sBd1K@1250`) from `state.json` while STOP is set.

### 5.3 Continuation from the r 100 snapshot to r 130
```
L | 1 | - | cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/stage_variant.py --base <caseD> --from cr --snapbase <caseD> --name <caseD>L --cpu {cpu} --dur-c 142
```
Record `<caseD>Lcr`.

### 5.4 Pre-run checks (AGENTS sec 7) and expected output
- `build_rt.py --verify "<values>"` (required) and at stage B `--verify-ref <ref pscx> --verify-allow <diffs>`: "verify PASS"; any other difference FAILS the job.
- `stage_variant.py` verifies each `--set` and diffs against its base: "VERIFY PASS".
- `make_stagec` runs `ref_check`: relay levels must equal the control's (use `--pre-from v76`, not the measure's own case).
- `share_check.py` (P1 / GFM): "SHARE PASS". `v10_check.py` (P10 B1): "PASS". `condenser_verify.py`: "PASS". `machine_check.py` (P4): "MACHINE CHECK PASS".
- `measure_gate.py --state <chain> <record>`: "STATE PASS" (with deviation limits for P4).
- `run_v2.py` refuses unless run_guard and affinity_guard run. Log in RUNLOG what was verified.

### 5.5 Requeue after a failure
A job id with an `end` line is never rerun. Write a new file (or new ids) with the failed job and its successors, first job with no
dependency, and drop it in `queue.d`. Read the run's `run_v2_<record>.out` first (in w36/iberia_eq/pscad). Solver refused (trap T2) ->
just requeue. Campaign failures retry themselves (pause 10 min after 4 failures).

### 5.6 After a PC restart
1. Check free disk and memory. 2. `cd /c/PSCAD_work/claude-main/repo && bash iberia_eq/pscad/start_queue_watch.sh`.
3. Start the campaign (5.2 last line, without STOP). 4. Start both dashboards (commands in sec 3). 5. Arm your watcher.
6. For each interrupted run: stage C runs restart from their r 76 snapshot (campaign does it; for queue jobs, requeue the C job);
   B1 / B2 restart from the previous stage's snapshot in `v2_runs`. Delete partial records that cannot resume (after noting them in RUNLOG).

### 5.7 Licence renewal
Automatic in run_v2 / build_v2 (`ensure_licence`). If a run still says "requires a valid license": GUI Licensing > Certificate > Acquire,
or MCP `pscad_acquire_certificate`. The owner stays logged in. Never log in or type credentials; if logged out, tell the owner.

### 5.8 Dashboard progress file
When the paper session asks: `git fetch origin agent/claude-paper/part2-campaign && git show <commit>:iberia_eq/pscad/mitigation/part2/measures_progress.json > iberia_eq/pscad/mitigation/part2/measures_progress.json`, commit, push.

### 5.9 Disk
Keep >= 15 GB free on C: (33 GB at writing). Delete proven or partial PSCAD results once recorded (build folders of finished stages,
superseded records), never settle records or the current reference / chain records. Log deletions in RUNLOG.

Finished records are compressed by `compress_records.py` (one copy, started from w36: `nohup python -u iberia_eq/pscad/compress_records.py > iberia_eq/pscad/compress_records.log 2>&1 &`); start it again after a restart.

## 6. Known traps and fixes

- **T1 Channel numbers change at each build:** never hard-code channel or instance indices `[n]`; identify units by Sbase or a measured value (tools do this).
- **T2 Solver seat refused:** only 8 EMTDC solvers at once (Educational). A 9th compiles but never starts: "no output file written: the
  solver did not start" or "run ended early at t = None". run_v2 holds its slot 60 s after a run ends; priority runs retry in place.
  Just requeue; never raise above 8.
- **T3 Snapshot freezes machine and line data:** values changed after a snapshot restore do not act for line R/L or machine params.
  Change those in a new chain from cold start. Control values (relay levels, timers, module gains) do act.
- **T4 Snapshot time offset:** time continues from the snapshot; `--dur` / `time_duration` is the end time, not a length.
- **T5 Plant 1/18 index swap:** module instance order changes between builds; match plants by Sbase.
- **T6 Never read a live build folder:** run_v2 moves outputs at the end; reading them locks files and kills the chain. Read `v2_runs` only.
- **T7 `NoDefaultCurrentDirectoryInExePath`:** handled in run_v2 (build folder on PATH). Keep it there.
- **T8 Q-hold, Granada forced trip:** stage C lines keep `tforce 394.44:57.22` (Granada); do not drop it.
- **T9 New condenser sizes:** start state per unit (V0, Ph0) is in `condenser_state_p4n3.json`; if machine_check fails, one step with
  `condenser_correct.py` (RUNLOG sec 93) and a new short test.
- **T10 Old runner logged "exit ?":** campaign `ended()` reads the `.rc` file or "run done:" in run.log. Fixed.
- **T11 PSCAD firewall notices:** closed by the campaign driver every 60 s. Never change firewall settings.
- **T12 Watcher path:** `iberia_eq/pscad/mitigation/part2/part2_wait.sh`, not `iberia_eq/pscad/part2_wait.sh`.
- **T13 Queue `--slots` is machine-wide;** start the runner only through `start_queue_watch.sh`, never a second runner.
- **T14 `specs/` is gitignored:** a spec made by sed rename is reproducible; record the sed in RUNLOG.

## 7. Who decides

- **Ask the paper session:** which runs to queue next and in what order; new sizes or measures; replacing a queued run; whether a
  flagged check is a real problem; result interpretation; dashboard copies. Message it only when a result contradicts a prediction, a
  check flags a run, a spec or decision is needed, or it asked for a notice.
- **Only the owner decides:** scope changes, more than 8 solvers, Windows security / firewall, licence or account matters, deleting
  reference records, changing switching models to averaged ones, anything in AGENTS.md.
- **Do yourself without asking:** restart failed jobs, keep all 8 slots busy, keep the watcher armed, clean disk within the rules,
  log everything in RUNLOG.

**Labels (2026-12-27):** when you queue a new kind of run, add its badge and title in `iberia_eq/pscad/run_dashboard.py` (`_CASES`, `_CHAINS`, `_CODES`); an unlabelled run shows NO LABEL. Both dashboards now run from w36 (sec 117).
