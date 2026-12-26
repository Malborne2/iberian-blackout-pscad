# Part II limit campaign

Finds, for each measure, the smallest size that prevents the collapse. It runs without an agent; an agent is needed only for the
events marked WAKE.

| File | Role |
|---|---|
| `part2_runs.json` | what to run, in priority order; read again every 20 s, so edits apply without a restart |
| `part2_campaign.py` | the driver: chooses runs, scores them, frees disk, handles failures |
| `part2_start.sh` | starts the driver and restarts it after a crash |
| `part2_wait.sh` | one-shot waiter for the agent: silent until a WAKE event, then prints it and the status table |
| `part2_test.py` | test with a fake machine (no PSCAD), about 30 s |
| `STATUS.md`, `results.csv`, `events.log`, `state.json` | written by the driver (not in git; commit `results.csv` with `git add -f` when a batch is recorded) |

## Start (once)
1. `python iberia_eq/pscad/mitigation/part2/part2_test.py` and `bash iberia_eq/pscad/mitigation/part2/part2_start.sh --dry`.
2. `nohup bash iberia_eq/pscad/mitigation/part2/part2_start.sh > /dev/null 2>&1 &`
3. Run `bash iberia_eq/pscad/mitigation/part2/part2_wait.sh` in the background. When it returns, act on its lines and start it again.

Stop: create a file `STOP` in this folder. Runs in progress finish; remove `STOP` and start again to go on where it stopped.

## Slots
At most 7 solvers run on this machine. The campaign uses 5 and never starts a run when 7 are busy. The other 2 are for the readable
model (SLD) and the voltage-dip tests together. It uses the one persistent queue runner; it never starts a second one.

## What the driver does alone
- Collapsed run (median frequency below 47 Hz at two checks after r 84.5): stopped, slot refilled.
- Finished run: scored, full record (every channel, 1 ms, about 50 MB) written to `<PSCAD_RUNS>/<run>/v2.npz` and read back, then the
  raw .out files are deleted. `legacy_out.load` reads the record, so the figure scripts work on these runs as on any other.
  `run.log`, the case and the generated Fortran files that they need also stay. The two runs without a measure (A0, B0) keep their raw output.
- Failed run: tried up to 3 times. Case that does not build or verify: the measure is parked, the others go on.
- Disk or memory low, licence lapsed: starts pause and go on by themselves; WAKE after 30 min of idle slots.
- Queue runner or guard gone: started again through `start_queue_watch.sh`.

All pre-run checks (snap_gate, verify_case, ref_check) still run in `make_stagec.py` / `stage_variant.py` for every case.

## Adding a measure
1. Write the patch script (or, for a change from r 0, a command) and check that it is dormant before r 76.
2. Add the parameters it changes to chain `v68lim` in `best_chain.json`.
3. In `part2_runs.json`: correct `keys` (or `cmd`; `{name}`, `{s}`, `{cpu}` are filled in) and set `"ready": true`.
   A `cmd` job must end with a stage-C run named `<name>c`, to t = 112 s.
4. A parked measure: fix it, remove its entry from `parked` in `state.json` while the driver is stopped.

Measures that start from another chain: add a base with its own start case, for example
`"D": {"best": {"base": "<chain build>", "pre_from": "<build with the aggregate levels>"}, "keys": {...}}`, a search `D0` with `"baseline": true` and size 0,
and set `"base": "D"` in the searches. They are then judged against `D0`.

A new best run: change `best` in `part2_runs.json` and use a new `prefix` (with its chain in `best_chain.json`), so old and new runs do not mix.

## Check before use
`python -X utf8 iberia_eq/pscad/mitigation/part2/part2_check.py` (10 s) checks every finished run: only the measure's own parameters changed and have the
right size, plants trip only above their own thresholds, the measure had an effect, the record is complete. Do not use a result that fails.

## Results

`PART2_RESULTS.md` lists every valid run, scored from the raw records by `results_table.py`. Run the script again after each batch; do not edit the table by hand.
