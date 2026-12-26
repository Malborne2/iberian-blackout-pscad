#!/bin/bash
# S36 sec 96: since the PC restart the 8th live solver does not start (licence seat). The solver cap is 7 (C:\PSCAD_work\solver_slots\MAX).
# Every 10 min, while 7 solvers run, try a 0.5 s run of the bt96 case as the 8th (cap 8 for this run only). When it starts, set MAX 8 and stop.
# Counts only a start as the 8th (slot 8/8), so a probe that took a freed 7th place does not raise the cap (sec 97).
# usage: probe_8th_solver.sh <cpu> [hours, default 24]
R=C:/PSCAD_work/claude-main; cd "$(dirname "$0")"; end=$((SECONDS + ${2:-24} * 3600)); n=0
while [ $SECONDS -lt $end ]; do
  live=$(tasklist | grep -c "^v2.exe")
  if [ "$live" -ge 7 ]; then
    n=$((n + 1)); rm -rf $R/v2_runs/bt96
    PSCAD_SLOTS_MAX=8 python run_v2.py bt96 --work $R/bt96 --dur 0.5 --no-health --affinity "$1" --priority High --gui-affinity 8-23 > /dev/null 2>&1
    if grep -q "run done" $R/v2_runs/bt96/run.log 2>/dev/null && grep -q "solver slot taken (8/8" $R/v2_runs/bt96/run.log; then echo 8 > /c/PSCAD_work/solver_slots/MAX; echo "$(date +%T) probe $n: 8th solver started: MAX set to 8"; exit 0; fi
    echo "$(date +%T) probe $n: 8th solver refused ($live live)"
  else echo "$(date +%T) only $live live: no probe"; fi
  sleep 600
done
echo "probe ended after ${2:-24} h without an 8th solver"; exit 1
