#!/bin/bash
# Start the one persistent queue runner (S34 sec 119) with the claude-main run roots (sec 124: without them the
# jobs look for snapshots in C:\PSCAD_work\v2_runs and fail).
cd /c/PSCAD_work/claude-main/repo
export PSCAD_RUNROOT="C:\PSCAD_work\claude-main" PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main"
nohup python -u iberia_eq/pscad/queue_runner.py --watch iberia_eq/pscad/queue.d >> iberia_eq/pscad/logs_s34/queue_watch.log 2>&1 &
echo "queue runner pid $!"
