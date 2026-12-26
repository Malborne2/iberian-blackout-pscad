#!/bin/bash
# Start the PSCAD run daemons, each at most once (S34 sec 119 runner; sec 132 run_guard; sec 142 strict: real "already running"
# check via the process command lines, guards before the runner). Env roots: sec 124 (without them jobs use C:\PSCAD_work\v2_runs).
cd /c/PSCAD_work/claude-main/repo
export PSCAD_RUNROOT="C:\PSCAD_work\claude-main" PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main"
UP=$(powershell -NoProfile -c "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \$_.CommandLine }")
if echo "$UP" | grep -q "run_guard.py"; then echo "run_guard already running"; else
  nohup python -u iberia_eq/pscad/run_guard.py --every 60 >> iberia_eq/pscad/logs_s34/run_guard_stdout.log 2>&1 & echo "run_guard started"; fi
if echo "$UP" | grep -q "affinity_guard.py"; then echo "affinity_guard already running"; else
  nohup python -u iberia_eq/pscad/affinity_guard.py --every 30 --cap-existing >> iberia_eq/pscad/logs_s34/affinity_guard_stdout.log 2>&1 & echo "affinity_guard started"; fi
if echo "$UP" | grep -q "queue_runner.py --watch"; then echo "queue runner already running: not started"; else
  nohup python -u iberia_eq/pscad/queue_runner.py --watch iberia_eq/pscad/queue.d --cpus 2,4,6,0,8,10,12,14,16 --slots 9 --stagger 15 >> iberia_eq/pscad/logs_s34/queue_watch.log 2>&1 &
  echo "queue runner started"; fi
