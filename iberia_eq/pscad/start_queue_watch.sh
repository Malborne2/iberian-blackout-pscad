#!/bin/bash
# Start the one persistent queue runner (S34 sec 119) with the claude-main run roots (sec 124: without them the
# jobs look for snapshots in C:\PSCAD_work\v2_runs and fail).
cd /c/PSCAD_work/claude-main/repo
export PSCAD_RUNROOT="C:\PSCAD_work\claude-main" PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main"
nohup python -u iberia_eq/pscad/queue_runner.py --watch iberia_eq/pscad/queue.d --cpus 2,4,6,0,8,10,12 >> iberia_eq/pscad/logs_s34/queue_watch.log 2>&1 &
echo "queue runner pid $!"
# run_guard (RUNLOG S34 sec 132): stops B1/B2 stages whose Granada trip departs from the best run; start with the runner, once.
pgrep -f run_guard.py >/dev/null 2>&1 || powershell -NoProfile -c "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { \$_.CommandLine -match 'run_guard' }" | grep -q run_guard || \
  nohup python -u iberia_eq/pscad/run_guard.py --every 60 >> iberia_eq/pscad/logs_s34/run_guard_stdout.log 2>&1 &
