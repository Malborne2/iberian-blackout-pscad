#!/usr/bin/env bash
# Event stream for an agent's watcher (RUNLOG S34 sec 15, agent claude-main; owner: "you should be notified by your programs when
# something fails or stops"). Prints one line per event that needs action, from the run_guard log and the given queue logs:
#   guard stop (DEVIATES), job end with exit != 0, job end with exit 0 (a stage finished: analyse / launch next), retry, skip,
#   and RUN FAILED lines of run_v2 stage outputs.
# usage: bash iberia_eq/pscad/run_notify.sh iberia_eq/pscad/jobs_s34s14.log iberia_eq/pscad/jobs_s34s14b.log
# Run it under the agent's monitor tool (each stdout line = one notification). New lines only (tail -n0).
cd "$(dirname "$0")"
logs=(run_guard.log)
for q in "$@"; do q="${q#iberia_eq/pscad/}"; logs+=("$q"); done   # S36 sec 27: keep sub-folders (logs_s34/..); basename silenced the watcher
tail -n0 -F "${logs[@]}" run_v2_*.out 2>/dev/null | grep --line-buffered -E \
  "DEVIATES|end +[^ ]+ exit [0-9]+|retry |skip |queue finished|RUN FAILED|stopped unexpectedly|Traceback"
